"""Bulk FF launcher — each match stays alive (pinging + ACKing) for
MATCH_LIFETIME (600s) in the background, while the account starts more
matches in parallel.

Structure:
    GlobalState    — atomic 600-match cap
    phase1_build_match_start — build once, share across accounts
    phase2_send_and_wait     — login → TCP handshake → MATCH-START → UDP server
                               (closes TCP before returning; only UDP info kept)
    MatchSession             — owns a UDP socket, joins, then pings + ACKs
                               for MATCH_LIFETIME before self-terminating
    run_account              — drives the loop, tracks live sessions
"""

import asyncio
import json
import os
import random
import secrets
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from constants import (
    MATCH_OPCODE, PRELOAD_HEX,
    CONNECT_TIMEOUT, PRELOAD_WAIT, MATCH_WAIT, TCP_HEARTBEAT,
    ENTITY_WAIT, PING_INTERVAL, IDLE_INTERVAL, ACK_FORCE_AFTER,
    DEFAULT_MASK, PING_TICK_BASE, PING_FIRST_DELAY, MATCH_LIFETIME,
    TCP_AUTH_WAIT, TCP_PRELOAD_DELAY, AUTH447_DELAY, CLIENT_VERSION,
)

from protocol import (
    hdr, ok, info, warn, err, _ts,
    aes_enc,
    udp_dec, decode_header, strip_tea_pad, parse_player_sync,
    find_udp_server, _resolve_mask,
    login, tcp_frame, tcp_heartbeat, tcp_auth_header, tcp_auth_header_online,
    FrameReader, region_byte,
    resolve_host,
    parse_proto, _first, to_int, to_str,
    _fv, _fb, _fs,
    pkt_hello, pkt_ack, pkt_auth3043, pkt_auth447, pkt_auth448,
    pkt_ping,
    build_match_start, parse_map_code, client_build_id,
    br_search_payload, br_search_frame,
)

# Packet-level hex dumps OFF by default (clean terminal). Enable with
# CRAFTLAND_PKT=1 (ya --packets) jab wire-level debug chahiye ho.
PKT_DEBUG = os.environ.get("CRAFTLAND_PKT", "") == "1"


# ═══════════════════════════════════════════════════════════════════════
#  Global 600-match cap
# ═══════════════════════════════════════════════════════════════════════

class _LoginSlot:
    """Semaphore-like login gate. n<=0 = no limit (all accounts parallel)."""

    def __init__(self, n):
        self._sem = asyncio.Semaphore(n) if n > 0 else None

    async def __aenter__(self):
        if self._sem is not None:
            await self._sem.acquire()
        return self

    async def __aexit__(self, *exc):
        if self._sem is not None:
            self._sem.release()
        return False


class GlobalState:
    def __init__(self, max_matches: int):
        self.max = max_matches
        self.joined = 0
        self.pending = 0
        self.attempts = 0
        self.lock = asyncio.Lock()
        self.stop = asyncio.Event()
        # Ek time pe login/phase-2 ki limit — 1000+ IDs ek saath login
        # karne par mass "login failed" aata tha, isse queue smooth chalti hai.
        # Default: every account logs in at once (full parallel). Set
        # CRAFTLAND_PARALLEL_LOGINS=5 to bring back the old antiban throttle.
        # POWERFULL: default 0 = unlimited (saare accounts ek saath login).
        # Throttle karna ho to CRAFTLAND_PARALLEL_LOGINS=50 set karo.
        try:
            _pl = int(os.environ.get("CRAFTLAND_PARALLEL_LOGINS", "0"))
        except ValueError:
            _pl = 0
        self.login_sem = _LoginSlot(_pl)
        # 2x MajorLogin failed par controller is ID ko delete mark karta
        # hai — run_account loop is set me UID dekh ke ruk jata hai.
        self.dead_uids = set()

    async def reserve(self) -> bool:
        async with self.lock:
            # max = ek time par game me kitne bots (concurrent slots).
            # Cumulative cap nahi hai — slot session end par free hota hai.
            if self.joined + self.pending >= self.max:
                return False
            self.pending += 1
            self.attempts += 1
            return True

    async def commit_join(self) -> bool:
        async with self.lock:
            self.pending -= 1
            if self.joined >= self.max:
                return False
            self.joined += 1
            return True

    async def release_join(self):
        async with self.lock:
            if self.joined > 0:
                self.joined -= 1

    async def release_attempt(self):
        async with self.lock:
            if self.pending > 0:
                self.pending -= 1

    def summary(self) -> str:
        return f"{self.joined}/{self.max} joined · {self.attempts} attempts"


# ═══════════════════════════════════════════════════════════════════════
#  Accounts loader
# ═══════════════════════════════════════════════════════════════════════

def load_accounts(path: str) -> list[dict]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict):
        data = data.get("accounts", [])
    if not isinstance(data, list):
        raise ValueError("accounts JSON must be a list or {'accounts': [...]}")
    # Ban/blacklist par delete hue accounts dobara load nahi honge.
    banned_set = set()
    try:
        _bp = os.path.join(os.path.dirname(os.path.abspath(path)), "banned_uids.json")
        if os.path.exists(_bp):
            with open(_bp, encoding="utf-8") as _bf:
                _bd = json.load(_bf)
            if isinstance(_bd, dict):
                _bd = _bd.get("banned_guest_uids", [])
            banned_set = set(str(x) for x in _bd)
    except Exception:
        banned_set = set()
    out = []
    seen_uids = set()
    for i, entry in enumerate(data):
        if not isinstance(entry, dict):
            warn(f"entry {i} not an object, skipping")
            continue
        
        # --- FIXED: Added login_uid and game_uid as fallbacks ---
        uid = str(entry.get("uid") or entry.get("user") or entry.get("login_uid") or entry.get("game_uid") or "").strip()
        pwd = str(entry.get("password") or entry.get("pass") or "").strip()
        
        if not uid or not pwd:
            warn(f"entry {i} missing uid/password, skipping")
            continue
        if uid in seen_uids:
            warn(f"duplicate UID {uid} skipped (same UID already added)")
            continue
        if uid in banned_set:
            warn(f"SKIP BAN ACCOUNT {uid} (banned/blacklist pehle se delete hai)")
            continue
        seen_uids.add(uid)
        acc = {"uid": uid, "password": pwd}
        # Optional display metadata — login only uses uid/password.
        for _k in ("ingame_name", "ingame_uid", "region", "game_uid", "account_id", "nickname"):
            if entry.get(_k):
                acc[_k] = str(entry[_k]).strip()
        if not acc.get("ingame_uid") and acc.get("game_uid"):
            acc["ingame_uid"] = acc["game_uid"]
        elif not acc.get("ingame_uid") and acc.get("account_id"):
            acc["ingame_uid"] = acc["account_id"]
        if not acc.get("ingame_name") and acc.get("nickname"):
            acc["ingame_name"] = acc["nickname"]
        if entry.get("honour_score") is not None:
            try:
                acc["honour_score"] = int(entry["honour_score"])
            except Exception:
                pass
        out.append(acc)
    return out


# ═══════════════════════════════════════════════════════════════════════
#  PHASE ① — MATCH-START plaintext (built once)
# ═══════════════════════════════════════════════════════════════════════

def phase1_build_match_start(map_code: str) -> bytes:
    hdr("PHASE ① — Build MATCH-START with your map code")
    try:
        map_id, is_craftland = parse_map_code(map_code)
    except ValueError as e:
        err(f"cannot parse map code: {e}")
        raise

    if map_id is None:
        info("no map code → default BR template (Q07D64)")
    else:
        kind = "CRAFTLAND" if is_craftland else "STANDARD BR"
        ok(f"map code: {map_id!r}  ({kind}, {len(map_id)} chars)")

    raw = build_match_start(map_code)
    info(f"MATCH-START built: {len(raw)} bytes")

    if map_id:
        if map_id.encode() not in raw:
            raise RuntimeError("map code not found in MATCH-START")
        ok(f"short form embedded ✓  ({map_id!r})")
        if is_craftland:
            full = f"#FREEFIRE{map_id}"
            if full.encode() in raw:
                ok(f"full form embedded ✓  ({full}/1)")
            else:
                raise RuntimeError("full form not found in MATCH-START")
    return raw


# ═══════════════════════════════════════════════════════════════════════
#  PHASE ② — TCP: login → AUTH → MATCH-START → get UDP server
#             (TCP is closed before return; only UDP info kept)
# ═══════════════════════════════════════════════════════════════════════

# ═══════════════════════════════════════════════════════════════════════
#  BR match-found response (opcode 0300)
# ═══════════════════════════════════════════════════════════════════════
# Working BR farm ka protocol: server match response ka hex "0300" se shuru
# hota hai. 10-30B = "match starting, please wait"; 300B+ = MATCH FOUND.
# Payload (5-byte header ke baad) ka proto:
#   field 1  = match account id
#   field 5  = { 1: block, 2: "ip:port", 3: udp_key, 4: token,
#                42: match_code }
#   field 42 = match_code (room code digits)
# Gateway hold ki maximum umar (safety) — match lifetime se thoda zyada.
HOLD_MAX_SECONDS = float(os.environ.get("BR_HOLD_SECONDS", "900"))


def _br_field(tree, key):
    v = tree.get(key)
    if isinstance(v, list):
        v = v[0] if v else None
    if isinstance(v, (bytes, bytearray)) and len(v) > 1:
        try:
            v = bytes(v).decode()
        except Exception:
            pass
    return v


def parse_br_match(payload: bytes) -> dict | None:
    """0300 match-found payload se UDP server / key / match code nikalo."""
    try:
        tree = parse_proto(payload)
        if not isinstance(tree, dict):
            return None
        f5 = tree.get(5)
        if isinstance(f5, list):
            f5 = f5[0] if f5 else None
        if isinstance(f5, (bytes, bytearray)):
            f5 = parse_proto(bytes(f5))
        if not isinstance(f5, dict):
            f5 = {}
        udp = _br_field(f5, 2)
        udp_key = _br_field(f5, 3)
        mcode = _br_field(f5, 42) or _br_field(tree, 42)
        block_val = _br_field(f5, 1)
        acc = _br_field(tree, 1)
        if not udp or not udp_key:
            return None
        udp = str(udp)
        if ":" not in udp:
            return None
        code = str(mcode or "").strip()
        try:
            mid = int(code) if code.isdigit() else abs(hash(code)) % (10 ** 9)
        except Exception:
            mid = 0
        return {
            "udp_server": udp,
            "udp_key": str(udp_key),
            "mask": DEFAULT_MASK,
            "match_id": mid,
            "match_code": code,
            "block_val": to_int(block_val) if block_val is not None else 0,
            "match_account_id": to_int(acc) if acc is not None else 0,
        }
    except Exception:
        return None


# Gateway holds: BR me match ke dauran TCP session khol kar rakhna padta hai,
# warna account lobby me gir jata hai (reference farm me yahi hota hai).
_GATEWAY_HOLDS: dict = {}


async def _gateway_drain(reader, stop):
    """Held gateway se aane wala data padhte raho (buffer block na ho)."""
    while not stop.is_set():
        try:
            chunk = await asyncio.wait_for(reader.read(8192), timeout=1.0)
        except asyncio.TimeoutError:
            continue
        except Exception:
            return
        if not chunk:
            return


def gateway_holds() -> int:
    return len(_GATEWAY_HOLDS)


async def release_hold(uid) -> None:
    """Match khatam — gateway session band karo."""
    rec = _GATEWAY_HOLDS.pop(str(uid), None)
    if not rec:
        return
    try:
        rec["stop"].set()
    except Exception:
        pass
    for t in rec.get("tasks", []):
        try:
            if t and not t.done():
                t.cancel()
        except Exception:
            pass
    try:
        rec["writer"].close()
        await rec["writer"].wait_closed()
    except Exception:
        pass


_TRANSIENT_HINTS = ("connection reset", "errno 104", "errno 111", "errno 110",
                    "connection aborted", "connection refused", "timed out",
                    "timeout", "temporarily unavailable", "ssl", "eof",
                    "closed before", "closed after", "closed during")


def _is_transient(exc) -> bool:
    m = str(exc).lower()
    return any(h in m for h in _TRANSIENT_HINTS)


async def _next_frame_tolerant(fr, timeout=1.0):
    """Desync-safe frame reader: koi bhi opcode, length galat ho to resync."""
    if not await fr._fill(5, timeout):
        return None
    for _ in range(6):
        ln = int.from_bytes(fr.buf[2:5], "big")
        if 0 < ln <= 200000:
            break
        fr.buf = fr.buf[1:]
        if not await fr._fill(5, 0.2):
            return None
    else:
        return None
    if not await fr._fill(5 + ln, timeout):
        return None
    op = fr.buf[:2]
    p = fr.buf[5:5 + ln]
    fr.buf = fr.buf[5 + ln:]
    return op, p


async def phase2_send_and_wait(uid: str, pwd: str, raw_match_start: bytes = None,
                               region: str = None, br_search: bytes = None,
                               search_wait: float = 20.0, tries: int = 3,
                               hold_gateway: bool = False, auth_variant: str = "craftland",
                               log_cb=None):
    """Transient network errors (Errno 104 reset / TLS / timeout) par khud retry.

    Garena gateway ek hi IP se burst AUTH par TCP reset (Errno 104) deta hai,
    is liye jitter ke saath 3 tries.
    """
    last_exc = None
    for attempt in range(1, max(1, int(tries)) + 1):
        try:
            return await _phase2_once(uid, pwd, raw_match_start, region,
                                      br_search, search_wait, hold_gateway,
                                      auth_variant, log_cb)
        except Exception as exc:      # noqa: BLE001
            last_exc = exc
            if not _is_transient(exc) or attempt >= tries:
                raise
            delay = 2.0 * attempt + random.uniform(0.3, 1.7)
            warn(f"[{uid}] network reset ({str(exc)[:50]}) · "
                 f"retry {attempt}/{tries - 1} in {delay:.1f}s")
            await asyncio.sleep(delay)
    if last_exc:
        raise last_exc
    return None


async def _phase2_once(uid: str, pwd: str, raw_match_start: bytes = None,
                       region: str = None, br_search: bytes = None,
                       search_wait: float = 20.0, hold_gateway: bool = False,
                       auth_variant: str = "craftland", log_cb=None):
    def _lg(lvl, msg):
        """Section console me bhi dikhao (app ke logs me)."""
        try:
            if log_cb:
                log_cb(lvl, f"· {msg}")
        except Exception:
            pass
    _proxy = None
    try:
        from protocol import proxy_for
        _proxy = proxy_for(uid)
        s = await asyncio.to_thread(login, uid, pwd, region, _proxy)
    except Exception as e:
        _em = str(e).lower()
        if _proxy and ("407" in _em or "proxy" in _em or "tunnel" in _em):
            try:
                from protocol import mark_proxy_dead
                mark_proxy_dead(_proxy)
                warn(f"proxy dead mark kiya: {_proxy.split('@')[-1]}")
            except Exception:
                pass
        if "transient" in _em or "http 500" in _em:
            warn(f"[{uid}] MAJOR_LOGIN_TRANSIENT server/session block: {str(e)[:120]}")
        elif "majorlogin" in _em or "invalid_request" in _em:
            # Marker line: controller iska per-UID count rakhta hai.
            # 3 baar bina success ke aaye to ID delete + future adds par SKIP.
            # (invalid_request = galat uid/password — ye bhi permanent dead hai)
            err(f"[{uid}] MAJOR_LOGIN_FAILED login failed: {e}")
        else:
            err(f"[{uid}] login failed: {e}")
        _lg("ERROR", f"login fail · {str(e)[:70]}")
        return None

    ok(f"account={s['acc_id']} nick={s['nickname']!r} region={s['region']}")
    # Machine line: ui_server isse account ki in-game UID / naam update karta
    # hai (logs me nahi jaata) — add-friends me yahi UID search hoti hai.
    try:
        print(f"[ACCINFO] {uid}|{s['acc_id']}|"
              f"{str(s['nickname']).replace('|', ' ')}|{s['region']}", flush=True)
    except Exception:
        pass
    info(f"TCP target: {s['host']}:{s['port']}")

    try:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(s["host"], s["port"]),
            timeout=CONNECT_TIMEOUT,
        )
    except Exception as e:
        err(f"TCP connect failed: {e}")
        _lg("ERROR", f"TCP connect fail · {str(e)[:60]}")
        return None

    ok("TCP connected")
    fr = FrameReader(reader)
    stop = asyncio.Event()
    bt = None
    result = None

    try:
        _rx_hex = []      # server ne kya bheja (diagnostics ke liye)

        # AUTH
        # AUTH — real-client format (fresh CRAFTLAND capture 2026-12-21):
        # 26B header: byte0(variable) region | acc_id(8) | kts(4) | 00000000
        # | kts+1(4) | len(4) | AES(jwt). kts+1 field zaroori hai.
        enc = aes_enc(s["jwt"].encode(), s["key"], s["iv"])
        kts = int(s["kts"])
        if br_search and auth_variant == "online":
            auth = tcp_auth_header_online(s["acc_id"], s["region"], kts, enc)
            ok(f"AUTH sent (OnLine · {len(auth)}B · region {s['region']})")
            _lg("INFO", f"AUTH OnLine header ({len(auth)}B)")
        else:
            auth = tcp_auth_header(s["acc_id"], s["region"], kts, enc)
            ok(f"AUTH sent ({len(auth)}B)")
            _lg("INFO", f"AUTH standard header ({len(auth)}B)")
        writer.write(auth); await writer.drain()
        bt = asyncio.create_task(tcp_heartbeat(writer, stop, s, TCP_HEARTBEAT))
        if br_search:
            # Reference client AUTH ke turant baad ek keepalive bhejta hai.
            try:
                writer.write(bytes([0x02, region_byte(s["region"])]))
                await writer.drain()
            except Exception:
                pass

        t0 = time.time()
        while time.time() - t0 < TCP_AUTH_WAIT:
            f = await _next_frame_tolerant(fr, timeout=0.5)
            if f and len(_rx_hex) < 4:
                _rx_hex.append(f[0].hex() + ":" + bytes(f[1][:24]).hex())
            if f:
                if PKT_DEBUG:
                    info(f"RX {f[0].hex()} {len(f[1])}B body={f[1].hex()}")
                else:
                    info(f"RX {f[0].hex()} {len(f[1])}B")
            elif reader.at_eof():
                err("server closed after AUTH")
                _lg("WARN", f"server ne AUTH ke baad connection band kiya "
                            f"(header={auth_variant}) · RX {_rx_hex or ['<none>']}")
                return None

        # Craftland/custom-room flow ka prelude. BR matchmaking me ye bhejna
        # hi nahi hai: preload session ko "room" mode me daal deta hai aur
        # search packet ka jawab server deta hi nahi.
        if not br_search:
            c = (_fv(1, 6)
                 + _fb(2, _fv(1, 3) + _fs(2, client_build_id())
                       + _fv(3, 2) + _fv(4, 1)))
            writer.write(tcp_frame("1d14", c, s["key"], s["iv"]))
            await writer.drain()
            ok("1d14 sent")
            await asyncio.sleep(TCP_PRELOAD_DELAY)
            writer.write(tcp_frame(MATCH_OPCODE, bytes.fromhex(PRELOAD_HEX),
                                   s["key"], s["iv"]))
            await writer.drain()
            ok(f"preload sent ({MATCH_OPCODE}/{PRELOAD_HEX})")
            pre_deadline = time.time() + PRELOAD_WAIT
            while time.time() < pre_deadline:
                f = await fr.next_frame(timeout=0.5)
                if not f:
                    if reader.at_eof():
                        err("server closed during preload")
                        return None
                    continue
                op, payload = f
                if op.hex() == "df00":
                    continue
                if op.hex() != "0e00":
                    continue
                tree = parse_proto(payload)
                f4 = _first(tree, 4)
                info(f"0e00 field4={f4} len={len(payload)}")
                if to_int(f4) == 32:
                    ok("preload ack received")
                    break

        # ── MATCH START / REAL BR SEARCH ──────────────────────────────
        _ticket_sent = False
        _search_deadline = 0.0
        _search_tries = 0
        _sf = b""
        _hold = False

        def _send_search():
            nonlocal _search_deadline, _search_tries
            frame = br_search_frame(br_search, s["region"], s["key"], s["iv"])
            return frame

        # Working farm BR me search har ~4s par REPEAT hota hai (queue fresh
        # rehti hai) aur match aane tak wahi connection khula rehta hai.
        _search_interval = float(os.environ.get("BR_SEARCH_INTERVAL", "4.0"))
        _search_total = max(20.0, float(search_wait))
        _max_search_tries = max(1, int(_search_total / max(1.0, _search_interval)))
        if br_search:
            try:
                _sf = _send_search()
                writer.write(_sf)
                await writer.drain()
                _search_tries = 1
                _search_deadline = time.time() + _search_interval
                ok(f"BR SEARCH sent ({len(_sf)}B · real matchmaking · field1=1)")
                _lg("INFO", f"search packet bheja · {len(_sf)}B "
                            f"(region={s['region']}, ver={CLIENT_VERSION})")
            except Exception as exc:
                warn(f"BR search send fail · {str(exc)[:70]}")
                br_search = None

        if not br_search:
            ok(f"sending MATCH-START ({len(raw_match_start)}B)")
            writer.write(tcp_frame(MATCH_OPCODE, raw_match_start, s["key"], s["iv"]))
            await writer.drain()
            ok("MATCH-START sent")
            _ticket_sent = True

        info(f"waiting ≤{MATCH_WAIT}s for match / UDP server…")
        _seen_ops = set()
        deadline = time.time() + (_search_total if br_search else MATCH_WAIT)
        while time.time() < deadline:
            if br_search and not _ticket_sent and time.time() > _search_deadline:
                # Matchmaking queue me bane raho: search dobara bhejo (real
                # client bhi interval par repeat karta hai). Custom-room
                # ticket yahan bilkul nahi jaata.
                if _search_tries < _max_search_tries:
                    try:
                        writer.write(_send_search())
                        await writer.drain()
                        _search_tries += 1
                        _search_deadline = time.time() + _search_interval
                        if _search_tries % 5 == 0:
                            _lg("INFO", f"queue me hain · search repeat "
                                        f"#{_search_tries} · "
                                        f"{int(_search_interval)}s interval")
                        continue
                    except Exception:
                        break
                warn("BR search ka match response nahi aaya · naye "
                     "connection se retry hoga (Craftland fallback OFF)")
                _lg("WARN", f"{int(search_wait)}s me koi match response nahi "
                            f"· RX {_rx_hex or ['<none>']}")
                break
            f = await _next_frame_tolerant(fr, timeout=1.0)
            if f and len(_rx_hex) < 4:
                _rx_hex.append(f[0].hex() + ":" + bytes(f[1][:24]).hex())
            if f and f[0].hex() not in ("0e00", "df00"):
                _op = f[0].hex()
                if _op not in _seen_ops:
                    _seen_ops.add(_op)
                    info(f"RX op={_op} {len(f[1])}B (match wait)")
                    _lg("INFO", f"server response op={_op} {len(f[1])}B")
            if not f:
                if reader.at_eof():
                    err("server closed before match response")
                    _lg("WARN", f"server ne match response se pehle "
                                f"connection band kiya · RX "
                                f"{_rx_hex or ['<none>']}")
                    break
                continue
            op, payload = f
            if op.hex() == "df00":
                continue
            if op.hex() == "0300":
                # ── BR matchmaking response (working farm ka format) ──
                _lg("INFO", f"0300 frame mila ({len(payload)}B) · hex "
                            f"{payload[:40].hex()}")
                if len(payload) < 30:
                    info(f"BR matchmaking: match starting… ({len(payload)}B)")
                    continue
                _bm = parse_br_match(payload)
                if not _bm:
                    warn(f"0300 match payload parse nahi hua ({len(payload)}B)")
                    continue
                ok(f"MATCH FOUND · {_bm['udp_server']} · "
                   f"match_code={_bm['match_code']!r} · "
                   f"key {len(_bm['udp_key'])} chars")
                if hold_gateway:
                    _hold = True
                return {
                    "udp_server": _bm["udp_server"],
                    "udp_key": _bm["udp_key"],
                    "mask": _bm["mask"],
                    "match_id": _bm["match_id"],
                    "match_code": _bm["match_code"],
                    "block_val": _bm["block_val"],
                    "account_id": int(_bm["match_account_id"] or s["acc_id"]),
                    "room_code": _bm["match_code"],
                    "room_name": "",
                    "jwt": s["jwt"],
                    "login_uid": str(uid),
                    "region": s["region"],
                    "open_id": s.get("open_id"),
                    "access_token": s.get("access_token"),
                    "hold_gateway": bool(_hold),
                }

            if op.hex() != "0e00":
                continue

            tree = parse_proto(payload)
            f4 = _first(tree, 4)
            info(f"0e00 field4={f4} len={len(payload)}")

            if to_int(f4) == 16:
                inner = _first(tree, 5)
                if isinstance(inner, (bytes, bytearray)):
                    inner = parse_proto(bytes(inner))
                if isinstance(inner, dict):
                    udp = to_str(_first(inner, 2))
                    if udp and ":" in udp:
                        udp_key = to_str(_first(inner, 3))
                        match_id = to_int(_first(inner, 1))
                        room_code = to_str(_first(inner, 19))
                        room_name = to_str(_first(inner, 20))
                        mask = _resolve_mask(to_str(_first(inner, 42)))

                        ok(f"UDP server: {udp}")
                        ok(f"UDP key   : {udp_key}")
                        ok(f"mask      : {mask}")
                        ok(f"match_id  : {match_id}")
                        ok(f"room_code : {room_code!r}")

                        result = {
                            "udp_server": udp,
                            "udp_key": udp_key,
                            "mask": mask,
                            "match_id": match_id,
                            "account_id": int(s["acc_id"]),
                            "room_code": room_code,
                            "room_name": room_name,
                            "jwt": s["jwt"],
                            "login_uid": str(uid),
                            "region": s["region"],
                            "open_id": s.get("open_id"),
                            "access_token": s.get("access_token"),
                        }
                        return result

            udp = find_udp_server(tree)
            if udp:
                ok(f"UDP server (fallback): {udp}")
                result = {
                    "udp_server": udp, "udp_key": "", "mask": DEFAULT_MASK,
                    "match_id": 0, "account_id": int(s["acc_id"]),
                    "room_code": "", "room_name": "",
                    "jwt": s["jwt"], "login_uid": str(uid),
                    "region": s["region"], "open_id": s.get("open_id"),
                    "access_token": s.get("access_token"),
                }
                return result

        err("no UDP server received")
        return None

    finally:
        if result and result.get("hold_gateway"):
            # BR: match ke dauran gateway TCP session khula rakhna zaroori
            # hai — band karne par account lobby me gir jata hai aur match
            # chhoot jata hai (reference farm bhi hold karta hai).
            _drain_task = asyncio.create_task(_gateway_drain(reader, stop))

            async def _hold_watchdog(_uid=uid, _stop=stop):
                try:
                    await asyncio.wait_for(_stop.wait(), timeout=HOLD_MAX_SECONDS)
                except (asyncio.TimeoutError, asyncio.CancelledError):
                    pass
                await release_hold(_uid)

            _wd = asyncio.create_task(_hold_watchdog())
            _GATEWAY_HOLDS[str(uid)] = {
                "stop": stop, "writer": writer,
                "tasks": [bt, _drain_task, _wd],
            }
            ok("gateway session HOLD · match ke dauran khula rahega")
            return result

        # Craftland/custom-room: TCP ki zaroorat nahi, band kar do.
        if bt is not None and not bt.done():
            stop.set()
            try:
                await asyncio.wait_for(bt, timeout=2.0)
            except (asyncio.TimeoutError, asyncio.CancelledError):
                bt.cancel()
        try:
            writer.close()
            await writer.wait_closed()
        except Exception:
            pass


# ═══════════════════════════════════════════════════════════════════════
#  MatchSession — one live match, pings for MATCH_LIFETIME in background
# ═══════════════════════════════════════════════════════════════════════

class MatchSession:
    """A single match. Owns its own UDP socket and packet loops.

    Lifecycle:
        start()                        → spawns run() as a background task
        await join_confirmed.wait()     → returns when join status is known
        session.joined                  → True/False
        session.entity_id               → entity id if joined, else None
        (run continues pinging + ACKing for `lifetime` seconds)
        is_done() / task.done()         → True once the match has finished
    """

    _counter = 0

    def __init__(self, tag: str, match: dict, lifetime: float):
        MatchSession._counter += 1
        self.uid = MatchSession._counter
        self.tag = tag
        self.match = match
        self.lifetime = lifetime

        self.join_confirmed = asyncio.Event()
        self.joined = False
        self.entity_id = None
        self.started_at = time.time()
        self.ended_at = None
        self.stop = asyncio.Event()
        self.task: asyncio.Task | None = None

        self.udp_server = match["udp_server"]
        self.match_id = match["match_id"]
        self.account_id = match["account_id"]
        # live telemetry (UI/console me real in-game activity dikhti hai)
        self.ping_count = 0
        self.tx_count = 0
        self.rx_count = 0
        # real in-game event histogram (cmd → packets) — console isse
        # "Group n · Event cmd X" lines banata hai
        self.cmd_counts = {}
        self.last_rx_at = 0.0

    # ── control ──
    def start(self):
        self.task = asyncio.create_task(
            self.run(), name=f"MatchSession-{self.uid}-{self.tag}"
        )
        return self.task

    def is_done(self) -> bool:
        return self.task is not None and self.task.done()

    def uptime(self) -> float:
        return time.time() - self.started_at

    async def stop_now(self):
        self.stop.set()
        if self.task and not self.task.done():
            try:
                await asyncio.wait_for(asyncio.shield(self.task), timeout=2.0)
            except (asyncio.TimeoutError, asyncio.CancelledError):
                self.task.cancel()
                try:
                    await self.task
                except Exception:
                    pass

    # ── main coroutine ──
    async def run(self):
        match = self.match
        key_hex = match["udp_key"]
        mask = match["mask"] or DEFAULT_MASK
        account_id = match["account_id"]
        match_id = match["match_id"]
        room_code = match["room_code"]
        room_name = match["room_name"]

        try:
            key = bytes.fromhex(key_hex)
        except Exception:
            err(f"{self.tag} bad udp_key")
            self.join_confirmed.set()
            return
        if len(key) != 16:
            err(f"{self.tag} udp_key not 16B")
            self.join_confirmed.set()
            return

        if not (isinstance(mask, str) and len(mask) == 5
                and sorted(mask) == list("01234")):
            mask = DEFAULT_MASK

        try:
            host, port = self.udp_server.rsplit(":", 1)
            port = int(port)
        except Exception as e:
            err(f"{self.tag} invalid UDP server: {e}")
            self.join_confirmed.set()
            return

        ip = await resolve_host(host)
        loop = asyncio.get_running_loop()
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setblocking(False)
        try:
            sock.connect((ip, port))
        except OSError as e:
            err(f"{self.tag} UDP connect failed: {e}")
            sock.close()
            self.join_confirmed.set()
            return

        info(f"{self.tag} M#{self.uid} UDP → {self.udp_server} "
             f"(match_id={match_id})")

        # ── per-match state ──
        recv_orders = set()
        ack_next = [0]
        last_ack_time = [time.time()]
        last_force = [0.0]
        stop_udp = asyncio.Event()
        t_ping_base = [time.time()]
        cmd176_seen = [False]
        my_entity = {"id": None, "spawn": (0.0, 0.0, 0.0), "aid": None}
        rx_n = [0]
        ping_n = [0]
        ack_n = [0]
        tx_n = [0]  # packet log sampling counter (flood rokne ke liye)

        def _hs(h):
            return (f"msg=0x{h['msg_key']:02x} cmd={h['cmd']:<5} "
                    f"ord={h.get('orderId')!s:<4} flags={h['flags']} "
                    f"len={h['length']:<4} "
                    f"crc={'OK' if h['crc_ok'] else 'BAD'}")

        async def tx(pkt, label):
            try:
                await loop.sock_sendall(sock, pkt)
            except OSError as e:
                warn(f"{self.tag} send error: {e}")
                return
            h = decode_header(pkt, key, mask)
            tx_n[0] += 1
            # Sampling: pehle 10 packets + har 50th print karo. 1000+ bots
            # par har packet print karne se server hang ho jata tha.
            if tx_n[0] <= 10 or tx_n[0] % 50 == 0:
                print(f"[{_ts()}] → {self.tag} M#{self.uid} {label:<20} "
                      f"({len(pkt):>3}B) {_hs(h) if h else ''}", flush=True)

        rx_err = [0]

        async def rx(timeout=1.0):
            try:
                _d = await asyncio.wait_for(
                    loop.sock_recv(sock, 65536), timeout=timeout)
                if _d:
                    self.rx_count += 1
                    self.last_rx_at = time.time()
                return _d
            except asyncio.TimeoutError:
                return None
            except OSError as e:
                # Windows UDP par transient ICMP reset (ConnectionResetError)
                # aam hai — isko socket-band mat samjho, warna session 2s me
                # khatam ho jata hai aur bot match me ruk hi nahi pata.
                # None = timeout jaisa treat karo; asal band hona 90s silence
                # check se pata chalega (keep-alive loop me).
                rx_err[0] += 1
                if rx_err[0] <= 3 or rx_err[0] % 50 == 0:
                    warn(f"{self.tag} recv error (ignored, session chalega): {e}")
                return None

        def body_plain(h, pkt):
            off = h["header_len"] + h.get("extra", 0)
            b = pkt[off:off + h["length"]]
            pl = udp_dec(b, key) if h["flags"] & 1 else b
            if h["flags"] & 1:
                pl = strip_tea_pad(pl)
            return pl

        async def send_ack(n, force=False):
            ack_n[0] += 1
            last_ack_time[0] = time.time()
            await tx(pkt_ack(n, key, mask, msg_key=0x68),
                     f"ACK next={n}" + (" (force)" if force else ""))

        async def handle(data):
            h = decode_header(data, key, mask)
            if not h:
                print(f"[{_ts()}] ← {self.tag} M#{self.uid} <bad> {len(data)}B",
                      flush=True)
                return None

            rx_n[0] += 1
            try:
                self.cmd_counts[h["cmd"]] = self.cmd_counts.get(h["cmd"], 0) + 1
            except Exception:
                pass
            if rx_n[0] <= 10 or rx_n[0] % 50 == 0:
                print(f"[{_ts()}] ← {self.tag} M#{self.uid} {_hs(h)}", flush=True)

            if h["cmd"] == 176 and not cmd176_seen[0]:
                plain = body_plain(h, data)
                eid, aid, pos = parse_player_sync(plain)
                # Debug: cmd=176 is rare (once/session) — log raw body so
                # parser rejections (eid range etc.) are diagnosable.
                _off = h["header_len"] + h.get("extra", 0)
                _raw = data[_off:_off + h["length"]]
                _dec = udp_dec(_raw, key) if h["flags"] & 1 else _raw
                if PKT_DEBUG:
                    print(f"[{_ts()}] [176] {self.tag} M#{self.uid} rawlen={len(_raw)} "
                          f"declen={len(_dec)} dec0={_dec[0] if _dec else '-'} "
                          f"plainlen={len(plain)} hex={plain.hex()} "
                          f"rawhex={_raw.hex()} msgkey=0x{h['msg_key']:02x} "
                          f"dechex={_dec.hex()[:96]} parsed_eid={eid} aid={aid}", flush=True)
                # cmd=176 packet ka aana hi join-confirm hai. Body OB55 pe
                # decrypt nahi hoti (eid parse 0 aata hai), isliye sirf
                # eid-parsed case pe session rokna galat tha — packet
                # receipt pe JOINED maan ke ping/ACK lifetime tak chalao.
                cmd176_seen[0] = True
                if eid:
                    my_entity["id"] = eid
                    my_entity["spawn"] = pos
                    my_entity["aid"] = aid
                    ok(f"{self.tag} M#{self.uid} JOINED entity={eid}")
                else:
                    ok(f"{self.tag} M#{self.uid} JOINED (cmd176 received)")

            oid = h.get("orderId")
            if oid is not None and h["cmd"] != 2:
                recv_orders.add(oid)
                while ack_next[0] in recv_orders:
                    ack_next[0] += 1
                if oid >= ack_next[0]:
                    ack_next[0] = oid + 1

            if h["cmd"] != 2:
                await send_ack(max(1, ack_next[0]))
            return h

        async def ping_loop():
            # Fresh CRAFTLAND capture: first ping ~0.737s after UDP start,
            # then every ~1.017s; tick = 636748 + 2*elapsed_ms (32-bit).
            delay = PING_FIRST_DELAY - (time.time() - t_ping_base[0])
            if delay > 0:
                try:
                    await asyncio.wait_for(stop_udp.wait(), timeout=delay)
                    return
                except asyncio.TimeoutError:
                    pass
            while not stop_udp.is_set():
                tick = (PING_TICK_BASE + 2 * int(
                    (time.time() - t_ping_base[0]) * 1000)) & 0xFFFFFFFF
                try:
                    await loop.sock_sendall(sock, pkt_ping(tick, key, mask))
                    ping_n[0] += 1
                    self.ping_count += 1
                except OSError:
                    break
                try:
                    await asyncio.wait_for(stop_udp.wait(),
                                           timeout=PING_INTERVAL)
                    break
                except asyncio.TimeoutError:
                    pass

        async def force_ack_if_needed():
            now = time.time()
            if (recv_orders
                    and now - last_ack_time[0] > ACK_FORCE_AFTER
                    and now - last_force[0] > 0.2):
                last_force[0] = now
                highest = max(recv_orders) + 1
                if highest > ack_next[0]:
                    ack_next[0] = highest
                    await send_ack(highest, force=True)

        # ── start background ping right after connect (capture timing) ──
        ping_task = asyncio.create_task(ping_loop())

        try:
            # HELLO
            suffix = str(1000 + secrets.randbelow(9000))
            await tx(pkt_hello(str(account_id), suffix, key, mask),
                     f"HELLO suffix={suffix}")

            deadline = time.time() + 8.0
            while time.time() < deadline:
                data = await rx(0.5)
                if data is None:
                    continue
                if data == b"":
                    break
                h = await handle(data)
                if h and h["cmd"] == 1:
                    break

            # AUTH-3043 ×2 (fresh: order 0/1, msg_key 0x5a/0x5d, no extra)
            await tx(pkt_auth3043(1, account_id, match_id, key, mask,
                                  order_id=0, msg_key=0x5a), "AUTH-3043 #1")
            await tx(pkt_auth3043(2, account_id, match_id, key, mask,
                                  order_id=1, msg_key=0x5d), "AUTH-3043 #2")

            deadline = time.time() + 8.0
            while time.time() < deadline:
                data = await rx(0.5)
                if data is None:
                    continue
                if data == b"":
                    break
                h = await handle(data)
                if h and h["cmd"] in (3044, 3045):
                    break

            # AUTH-447 + AUTH-448 (back-to-back after ~0.84s, fresh order 2/3)
            await asyncio.sleep(AUTH447_DELAY)
            await tx(pkt_auth447(key, mask, order_id=2, msg_key=0x61),
                     "AUTH-447")
            await tx(pkt_auth448(account_id, match_id, room_code, room_name,
                                  key, mask, order_id=3, msg_key=0x5c,
                                  uid=match.get("login_uid") or str(account_id),
                                  region=match.get("region") or "IND"),
                     "AUTH-448")

            # Wait for cmd=176 (bounded)
            ent_deadline = time.time() + ENTITY_WAIT
            while time.time() < ent_deadline and not cmd176_seen[0]:
                if self.stop.is_set():
                    break
                data = await rx(0.4)
                if data is None:
                    await force_ack_if_needed()
                    continue
                if data == b"":
                    break
                await handle(data)

            self.joined = cmd176_seen[0]
            if self.joined:
                self.entity_id = my_entity["id"]
            self.join_confirmed.set()

            if not self.joined:
                warn(f"{self.tag} M#{self.uid} no cmd=176 — session ends")
                return

            # ── keep pinging + ACKing for `lifetime` ──
            # Lifetime counts from JOIN (cmd=176), not from UDP connect,
            # so the bot stays in match for the full selected duration.
            deadline = time.time() + self.lifetime
            last_report = time.time()
            last_rx = [time.time()]
            while (time.time() < deadline
                   and not self.stop.is_set()
                   and not stop_udp.is_set()):
                data = await rx(0.5)
                if data is None:
                    await force_ack_if_needed()
                    if time.time() - last_rx[0] > 300:
                        warn(f"{self.tag} M#{self.uid} 300s se koi packet nahi — server gaya lagta hai, session ends")
                        break
                    if time.time() - last_report > 30:
                        el = time.time() - t_ping_base[0]
                        info(f"{self.tag} M#{self.uid} t+{el:.0f}s "
                             f"rx={rx_n[0]} ping={ping_n[0]} ack={ack_n[0]}")
                        last_report = time.time()
                    continue
                if data == b"":
                    warn(f"{self.tag} M#{self.uid} socket closed by server "
                         f"at t+{time.time()-t_ping_base[0]:.0f}s")
                    break
                last_rx[0] = time.time()
                await handle(data)

            el = time.time() - t_ping_base[0]
            ok(f"{self.tag} M#{self.uid} match finished: {el:.0f}s "
               f"rx={rx_n[0]} ping={ping_n[0]} ack={ack_n[0]}")

        except asyncio.CancelledError:
            raise
        except Exception as e:
            err(f"{self.tag} M#{self.uid} session crashed: {e!r}")
        finally:
            self.ended_at = time.time()
            self.join_confirmed.set()   # never let the account loop hang
            stop_udp.set()
            if ping_task and not ping_task.done():
                ping_task.cancel()
            await asyncio.gather(ping_task, return_exceptions=True)
            try:
                sock.close()
            except Exception:
                pass


# ═══════════════════════════════════════════════════════════════════════
#  Per-account loop
# ═══════════════════════════════════════════════════════════════════════

async def sleep_with_stop(delay: float, stop_event: asyncio.Event) -> bool:
    try:
        await asyncio.wait_for(stop_event.wait(), timeout=delay)
        return True
    except asyncio.TimeoutError:
        return False


# Live like counter (UI me dikhta hai; likes_stats.json se cumulative load hota hai)
LIKE_STATS = {"ok": 0, "fail": 0}
_LIKE_STATS_PATH = os.path.join(
    os.environ.get("NEXVO_DATA_DIR") or os.path.dirname(os.path.abspath(__file__)),
    "likes_stats.json",
)
_LIKE_STATS_LAST_SAVE = [0.0]


def _load_like_stats():
    try:
        with open(_LIKE_STATS_PATH, encoding="utf-8") as _f:
            _d = json.load(_f)
        LIKE_STATS["ok"] = int(_d.get("ok") or 0)
        LIKE_STATS["fail"] = int(_d.get("fail") or 0)
    except Exception:
        pass


def _save_like_stats(force=False):
    _now = time.time()
    if not force and _now - _LIKE_STATS_LAST_SAVE[0] < 5:
        return
    _LIKE_STATS_LAST_SAVE[0] = _now
    try:
        _tmp = _LIKE_STATS_PATH + ".tmp"
        with open(_tmp, "w", encoding="utf-8") as _f:
            json.dump(LIKE_STATS, _f)
        os.replace(_tmp, _LIKE_STATS_PATH)
    except Exception:
        pass


_load_like_stats()

# Har match khatam hote hi like turant jana chahiye (Garena ka like window
# ~60s hai; late request = HTTP 500). Isliye serial queue nahi — POWER
# mode: 256 parallel (CRAFTLAND_LIKE_WORKERS se badlo).
try:
    _LIKE_WORKERS = max(1, int(os.environ.get("CRAFTLAND_LIKE_WORKERS", "256")))
except ValueError:
    _LIKE_WORKERS = 256
_LIKE_GATE = threading.Semaphore(_LIKE_WORKERS)
_LIKE_EXECUTOR = ThreadPoolExecutor(max_workers=_LIKE_WORKERS, thread_name_prefix="like")
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "proxies.txt"), encoding="utf-8") as _pf:
        _LIKE_PROXIES = [l.strip() for l in _pf if l.strip() and not l.strip().startswith("#")]
except Exception:
    _LIKE_PROXIES = []
_LIKE_PROXY_IDX = [0]
_LIKE_PROXY_LOCK = threading.Lock()
_LIKE_DEAD = set()


def _pick_like_proxies(n=3):
    out = []
    with _LIKE_PROXY_LOCK:
        if not _LIKE_PROXIES:
            return out
        # VPS par proxy pool already fail ho chuka hai -> like bhi seedha
        # direct bhejo, warna har like 3 dead proxy + timeout waste karega.
        try:
            from protocol import proxy_pool_disabled
            if proxy_pool_disabled():
                return out
        except Exception:
            pass
        total = len(_LIKE_PROXIES)
        for _ in range(total):
            if len(out) >= n:
                break
            p = _LIKE_PROXIES[_LIKE_PROXY_IDX[0] % total]
            _LIKE_PROXY_IDX[0] += 1
            if p not in _LIKE_DEAD and p not in out:
                out.append(p)
    return out


def _send_workshop_like_blocking(jwt, code):
    from protocol import send_workshop_like
    with _LIKE_GATE:
        candidates = _pick_like_proxies(3)
        if not candidates:
            candidates = [None]
        else:
            candidates.append(None)  # direct fallback
        last = None
        for proxy in candidates:
            try:
                return send_workshop_like(jwt, code, proxy=proxy, timeout=8)
            except Exception as e:
                last = e
                msg = str(e)
                # Server ne reply diya (HTTP 500 = match window miss / reject).
                # Proxy badalne se fayda nahi, turant fail do.
                if "SendWorkshopLike HTTP" in msg:
                    raise
                if proxy is not None:
                    with _LIKE_PROXY_LOCK:
                        _LIKE_DEAD.add(proxy)
                    try:
                        from protocol import note_proxy_failure
                        note_proxy_failure(proxy)
                    except Exception:
                        pass
                    continue
                raise
        if last:
            raise last


async def _auto_workshop_like(tag, uid, match, map_code=""):
    """Bot apna match khatam karke khud map ko workshop like dega.
    HAR match khatam hone par like jayega — turant, parallel me, taaki
    Garena ke match-end like window ke andar pahunch jaye."""
    code = str(map_code or (match or {}).get("room_code") or "").strip()
    jwt = str((match or {}).get("jwt") or "")
    if not code or not jwt:
        return
    last = None
    for attempt in (1, 2):
        try:
            await asyncio.get_running_loop().run_in_executor(
                _LIKE_EXECUTOR, _send_workshop_like_blocking, jwt, code)
            LIKE_STATS["ok"] += 1
            _save_like_stats()
            ok(f"{tag} ♥♥♥ LIKE DIYA ♥♥♥ workshop like diya · map={code} · total likes={LIKE_STATS['ok']}")
            return
        except Exception as e:
            last = e
            # Ek chhota immediate retry (match-end propagate hone me 1-2s lag sakta hai).
            if attempt == 1:
                await asyncio.sleep(1.5)
    LIKE_STATS["fail"] += 1
    _save_like_stats()
    warn(f"{tag} workshop like fail: {str(last)[:140]}")


async def run_account(*, idx: int, total: int, uid: str, pwd: str,
                      raw_match_start: bytes,
                      rejoin_delay: float,
                      state: GlobalState,
                      region: str = None,
                      lifetime: float = MATCH_LIFETIME,
                      map_code: str = ""):
    """STABLE mode: ek account = ek session. Join hone ke baad bot session
    tab tak nahi chhodta jab tak server match khatam na kare, socket band
    na ho, 90s silence na ho ya user STOP na dabaye — phir 2s me wapas
    join. Connect/disconnect cycle nahi hoga."""
    tag = f"[{idx}/{total}·{uid}]"
    iteration = 0
    fail_streak = 0

    while not state.stop.is_set():
        if uid in state.dead_uids:
            info(f"{tag} deleted (2x MajorLogin failed) — bot band")
            break
        if not await state.reserve():
            await sleep_with_stop(2.0, state.stop)
            continue

        iteration += 1
        session = None
        committed = False

        print()
        print(f"{'─' * 70}")
        print(f"  {tag} iter {iteration} · {state.summary()}")
        print(f"{'─' * 70}", flush=True)

        try:
            async with state.login_sem:
                match = await phase2_send_and_wait(uid, pwd, raw_match_start,
                                                   region)
            if not match:
                fail_streak += 1
                # Exponential backoff: 5s -> 10s -> 20s -> 40s (cap 60s).
                # OAuth 429 rate-limit par har bot ka 5s retry IP ko aur
                # throttle kar deta tha — backoff se limit thandi hoti hai.
                _bd = min(5.0 * (2 ** min(fail_streak - 1, 3)), 60.0)
                warn(f"{tag} phase ② failed — {_bd:g}s me retry (streak {fail_streak})")
                await state.release_attempt()
                if uid in state.dead_uids:
                    info(f"{tag} deleted (MajorLogin failed) — bot band")
                    break
                await sleep_with_stop(_bd, state.stop)
                continue
            fail_streak = 0

            # User jitna Match Time set karega bot utne second game me
            # rahega (deadline = join time + lifetime), phir turant rejoin.
            session = MatchSession(tag, match, lifetime)
            session.start()
            await session.join_confirmed.wait()

            if not session.joined:
                warn(f"{tag} ✗ not joined — 5s me retry")
                await state.release_attempt()
                await session.stop_now()
                session = None
                await sleep_with_stop(min(rejoin_delay, 5.0), state.stop)
                continue

            committed = await state.commit_join()
            if not committed:
                warn(f"{tag} joined but slots full — dobara try karega")
                await session.stop_now()
                session = None
                await sleep_with_stop(5.0, state.stop)
                continue

            ok(f"{tag} ✓ JOINED entity={session.entity_id}  "
               f"({state.joined}/{state.max} in game)")
            await session.task
            # Match khatam = ID wapas aayi. Yahan map ko workshop like.
            await _auto_workshop_like(tag, uid, match, map_code=map_code)
            await state.release_join()
            committed = False
            session = None
            _delay = max(0.5, float(rejoin_delay or 3.0))
            info(f"{tag} session khatam — {_delay:g}s me wapas join karega (selected delay)")
            await sleep_with_stop(_delay, state.stop)

        except asyncio.CancelledError:
            if session:
                await session.stop_now()
            if committed:
                await state.release_join()
            raise
        except Exception as e:
            err(f"{tag} iter {iteration} crashed: {e!r}")
            if committed:
                await state.release_join()
            else:
                await state.release_attempt()
            if session:
                await session.stop_now()
            await sleep_with_stop(5.0, state.stop)


# ═══════════════════════════════════════════════════════════════════════
#  Orchestrator
# ═══════════════════════════════════════════════════════════════════════

async def main_async(accounts: list[dict], map_code: str,
                     rejoin_delay: float, max_matches: int,
                     lifetime: float):
    try:
        raw = phase1_build_match_start(map_code)
    except Exception as e:
        err(f"phase ① failed: {e}")
        return

    state = GlobalState(max_matches)

    ok(f"launching {len(accounts)} account(s)  "
       f"(target={max_matches} matches, rejoin={rejoin_delay}s, "
       f"match_lifetime={lifetime:.0f}s)")

    tasks = [
        asyncio.create_task(run_account(
            idx=i, total=len(accounts),
            uid=acc["uid"], pwd=acc["password"],
            raw_match_start=raw,
            rejoin_delay=rejoin_delay,
            state=state,
            region=acc.get("region"),
            lifetime=lifetime,
            map_code=map_code,
        ))
        for i, acc in enumerate(accounts, 1)
    ]

    try:
        await asyncio.gather(*tasks)
    except asyncio.CancelledError:
        info("cancelling all account tasks…")
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        raise
    finally:
        print()
        print("=" * 70)
        print(f"  FINAL: {state.summary()}")
        print("=" * 70)


# ═══════════════════════════════════════════════════════════════════════
#  Entry point
# ═══════════════════════════════════════════════════════════════════════

def main():
    print("=" * 70)
    print("  FF · BULK launcher  (600 cap · per-match 600 s background ping)")
    print("=" * 70)

    accounts_file = input("Accounts JSON [accounts.json]: ").strip() or "accounts.json"
    try:
        accounts = load_accounts(accounts_file)
    except Exception as e:
        print(f"[-] cannot load {accounts_file}: {e}")
        return
    if not accounts:
        print("[-] no valid accounts found")
        return
    print(f"[i] loaded {len(accounts)} account(s)")

    print()
    print("Map code (blank = default Q07D64):")
    print("  · 6-char BR code     e.g. B01013, Q07D64")
    print("  · 36-char Craftland  e.g. 068B6C8B…Q465")
    print("  · #FREEFIRE<id>[/N]  Craftland full form")
    map_code = input("Map Code: ").strip()
    if map_code.startswith("#"):
        map_code = map_code[1:].strip()

    r = input("Delay between matches (s) [3]: ").strip()
    try:
        rejoin = float(r) if r else 3.0
    except ValueError:
        rejoin = 3.0

    m = input(f"Total matches to complete (global) [{len(accounts)}]: ").strip()
    try:
        max_matches = int(m) if m else len(accounts)
    except ValueError:
        max_matches = len(accounts)
    if max_matches <= 0:
        max_matches = len(accounts)

    lf = input(f"Per-match lifetime in seconds [{int(MATCH_LIFETIME)}]: ").strip()
    try:
        lifetime = float(lf) if lf else MATCH_LIFETIME
    except ValueError:
        lifetime = MATCH_LIFETIME

    print()
    print(f"[i] cap={max_matches}  rejoin={rejoin}s  lifetime={lifetime:.0f}s")

    try:
        asyncio.run(main_async(accounts, map_code, rejoin,
                               max_matches, lifetime))
    except KeyboardInterrupt:
        print("\n[i] interrupted")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[i] interrupted")