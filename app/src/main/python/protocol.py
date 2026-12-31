"""Wire layer: crypto, protobuf, login chain, TCP framing, UDP framing."""

import asyncio, socket, struct, random, time
import os, threading
import base64, hashlib, hmac, ipaddress, json, uuid
from datetime import datetime

import requests, urllib3
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad

from constants import (
    AES_KEY, AES_IV, CLIENT_SECRET, APP_ID, OAUTH_URL, MAJOR_LOGIN_URL,
    GETLOGIN_HOST, CLIENT_VERSION, RELEASE_VERSION, REGION,
    GA_SV, UNITY_VERSION, GAME_VERSION_CODE,
    UNITY_LOGIN_VERSION, UNITY_LOGIN_UA, MSDK_UA_TMPL,
    DEFAULT_MASK, UDP_DEVICE_ID, UDP_CLIENT_IP, UDP_DEVICE_HASH,
    FIELD_SIZES, FIELD_NAMES, PING_MSG_KEYS, 
    MATCH_START_HEX_STANDARD, MATCH_START_HEX_CRAFTLAND,
    AUTH448_TOKEN_HEX, AUTH447_HASH_HEX, AUTH447_BLOB_HEX,
    TCP_AUTH_FIRST_BYTE, TCP_AUTH_WAIT, TCP_PRELOAD_DELAY, AUTH447_DELAY,
    TCP_HEARTBEAT_JITTER,
)

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


# === NEW CAPTURE PATCH 2026-12-19 - OS15 SG MAX ===
# Identity selector: MIDX_IDENTITY=clean (default) | max
# Import V2 profiles (put og_profiles_v2.py in same folder)
try:
    from og_profiles_v2 import (
        OG_V2_LOGIN_STATIC, OG_V2_GETLOGIN_STATIC,
        GGRE_LOGIN_V2, GGRE_DATA_V2,
        OG_V2_LOGIN_STATIC_ARMSAFE, OG_V2_GETLOGIN_STATIC_ARMSAFE,
        OG_V2_LOGIN_STATIC_MAX, OG_V2_GETLOGIN_STATIC_MAX,
        GGRE_LOGIN_V2_MAX, GGRE_DATA_V2_MAX,
    )
    HAS_OG_V2 = True
    _OG_V2_LOGIN = dict(OG_V2_LOGIN_STATIC_ARMSAFE)
    _OG_V2_GETLOGIN = dict(OG_V2_GETLOGIN_STATIC_ARMSAFE)
    _OG_V2_LOGIN_MAX = dict(OG_V2_LOGIN_STATIC_MAX)
    _OG_V2_GETLOGIN_MAX = dict(OG_V2_GETLOGIN_STATIC_MAX)
except ImportError:
    try:
        from og_profiles import OG_LOGIN_STATIC, OG_GETLOGIN_STATIC, OG_GGRE_LOGIN_108, OG_GGRE_DATA_108
        HAS_OG_V2 = False
        HAS_OG = True
        _OG_V2_LOGIN = dict(OG_LOGIN_STATIC)
        _OG_V2_GETLOGIN = dict(OG_GETLOGIN_STATIC)
        _OG_V2_LOGIN_MAX = dict(OG_LOGIN_STATIC)
        _OG_V2_GETLOGIN_MAX = dict(OG_GETLOGIN_STATIC)
        GGRE_LOGIN_V2 = OG_GGRE_LOGIN_108
        GGRE_DATA_V2 = OG_GGRE_DATA_108
        GGRE_LOGIN_V2_MAX = OG_GGRE_LOGIN_108
        GGRE_DATA_V2_MAX = OG_GGRE_DATA_108
    except ImportError:
        HAS_OG_V2 = False
        HAS_OG = False
        _OG_V2_LOGIN = None
        _OG_V2_GETLOGIN = None
        _OG_V2_LOGIN_MAX = None
        _OG_V2_GETLOGIN_MAX = None
        GGRE_LOGIN_V2 = GGRE_DATA_V2 = None
        GGRE_LOGIN_V2_MAX = GGRE_DATA_V2_MAX = None
        print("[!] No OG profiles found, using fallback old profile (will ban)")


def identity_mode():
    return "max" if os.environ.get("MIDX_IDENTITY", "clean").strip().lower() == "max" else "clean"


def selected_profile(which="login"):
    """Return (static_profile, ggre_login, ggre_data) for current mode.

    clean = real-device identity (emulator_score 0); max = fresh 2.136.4
    MAX capture identity (server marks it emulator=100).
    Sealed fields come 100% from the selected capture profile.
    """
    if identity_mode() == "max":
        st = _OG_V2_LOGIN_MAX if which == "login" else _OG_V2_GETLOGIN_MAX
        return st, GGRE_LOGIN_V2_MAX, GGRE_DATA_V2_MAX
    st = _OG_V2_LOGIN if which == "login" else _OG_V2_GETLOGIN
    return st, GGRE_LOGIN_V2, GGRE_DATA_V2


def client_build_id():
    """Build id (field 83) of the selected identity for TCP/UDP headers."""
    try:
        return str(selected_profile("login")[0].get(83) or "2019121492")
    except Exception:
        return "2019121492"
# ═══════════════════════════════════════════════════════════════════════
#  Logging
# ═══════════════════════════════════════════════════════════════════════
def _ts(): return time.strftime("%H:%M:%S")
def hdr(t):  print(f"\n{'='*70}\n  {t}\n{'='*70}", flush=True)
def ok(m):   print(f"[{_ts()}] [+] {m}", flush=True)
def info(m): print(f"[{_ts()}] [i] {m}", flush=True)
def warn(m): print(f"[{_ts()}] [!] {m}", flush=True)
def err(m):  print(f"[{_ts()}] [-] {m}", flush=True)

# ═══════════════════════════════════════════════════════════════════════
#  MATCH-START builder (BR + Craftland, dynamic map code)
# ═══════════════════════════════════════════════════════════════════════
CRAFTLAND_DEFAULT_ID = "068B6C8B700BE9C165760D65AED88604Q465"
STANDARD_DEFAULT_CODE = "Q07D64"
# Public alias so main.py can inspect/verify map codes without touching privates.

def _parse_map_code(code: str):
    """Return (map_id, is_craftland) or (None, False) for empty.

    Accepts:
        ""                                            → default
        "Q07D64"            (6-char)                  → BR
        "B01013"            (6-char)                  → BR
        "068B6C8B…Q465"     (36-char hex)             → Craftland
        "FREEFIRE<36>"                                → Craftland
        "#FREEFIRE<36>"                               → Craftland
        "#FREEFIRE<36>/1"                             → Craftland
    """
    code = str(code or "").strip()
    if not code:
        return None, False
    # Copy-paste me brackets/quotes/parens aa jate hain:
    #   "(#FREEFIRE<36>)" / '["<6-char>"]' / "<#FREEFIRE…/1>"  → saaf karo
    for _ch in "()[]{}<>\"'`|,;: ":
        code = code.replace(_ch, "")
    if not code:
        return None, False

    if code.startswith("#"):
        code = code[1:]

    up = code.upper()
    if up.startswith("FREEFIRE"):
        map_id = code[len("FREEFIRE"):]
        if "/" in map_id:
            map_id = map_id.split("/", 1)[0]
        return map_id, True

    if len(code) == 36:
        return code, True

    if len(code) == 6:
        return code, False

    raise ValueError(
        f"unrecognised map code: {code!r} "
        f"(expected 6-char BR, 36-char hex, or #FREEFIRE…)"
    )

# Public alias so main.py can inspect/verify map codes without touching privates.
parse_map_code = _parse_map_code

# MATCH-START ticket ke andar mode enum (inner message field 1).
# Captured payload me value 1 = BR Ranked tha; classic/cs ke liye 2/3.
MATCH_MODE_ENUM = {"BR_RANK": 1, "BR_CLASSIC": 2, "CS_RANK": 3, "RANK": 1, "CLASSIC": 2}


def strip_map_field(data: bytes, map_code: str = "") -> bytes:
    """Ticket se custom-room map field hata do → normal matchmaking attempt.

    6-char code (Q07D64) Free Fire me **custom room (Craftland) map** hai —
    usse bots seedha us room me chale jate hain (jaise koi "1v1 One Tap" map).
    Map field hata kar bhejne se server normal matchmaking karta hai; agar
    reject ho jaye to caller template ticket par fallback kar sakta hai.
    """
    if not data:
        return data
    code = str(map_code or "").strip()
    if len(code) != 6:
        code = STANDARD_DEFAULT_CODE
    try:
        needle = b"\x12\x06" + code.encode()
        idx = data.find(needle)
        if idx < 0:
            return data
        out = bytearray(data[:idx] + data[idx + len(needle):])
        # inner message length (outer field 2) ko 8 se kam karo
        if len(out) > 8 and out[0] == 0x08 and out[2] == 0x12:
            i = 3
            ln = 0
            shift = 0
            while True:
                byte = out[i]
                ln |= (byte & 0x7f) << shift
                if not byte & 0x80:
                    break
                i += 1
                shift += 7
            new_ln = ln - len(needle)
            # same byte-count me re-encode (len 1229 → 1221, dono 2-byte)
            enc = []
            v = new_ln
            while True:
                b7 = v & 0x7f
                v >>= 7
                if v:
                    enc.append(b7 | 0x80)
                else:
                    enc.append(b7)
                    break
            if len(enc) == i - 3 + 1:
                out[3:i + 1] = bytes(enc)
                return bytes(out)
        return data
    except Exception:
        return data


def ticket_summary(data: bytes):
    """Ticket ka readable summary (console/UI ke liye)."""
    info = {"bytes": len(data), "map": "", "mode": None, "kind": "unknown"}
    try:
        t = parse_proto(data)
        inner = t.get(2) if isinstance(t, dict) else None
        if isinstance(inner, list):
            inner = inner[0] if inner else {}
        if isinstance(inner, dict):
            info["mode"] = to_int(_first(inner, 1), 0) or None
            m = to_str(_first(inner, 2), "") or ""
            if m.lower() == "none":
                m = ""
            info["map"] = m
            info["kind"] = ("custom-room" if len(m) == 6
                            else "craftland-room" if len(m) >= 30
                            else "matchmaking")
    except Exception:
        pass
    return info


def set_match_mode(data: bytes, mode) -> bytes:
    """MATCH-START ticket ka mode field set karo (byte-level, length same).

    Structure: 08 33  12 <len>  08 <mode>  12 06 <map code> …
    Sirf `<mode>` byte badalta hai, isliye message valid protobuf rehta hai.
    """
    if not data:
        return data
    try:
        val = int(mode) if not isinstance(mode, str) else MATCH_MODE_ENUM.get(
            mode.strip().upper(), 1)
    except Exception:
        val = 1
    if val <= 0 or val > 120:
        return data
    buf = bytearray(data)
    try:
        # top level: field 1 varint, phir field 2 (inner message)
        if len(buf) > 8 and buf[0] == 0x08 and buf[2] == 0x12:
            i = 3
            while buf[i] & 0x80:
                i += 1
            inner = i + 1
            if buf[inner] == 0x08 and buf[inner + 1] < 0x80:
                buf[inner + 1] = val
                return bytes(buf)
    except Exception:
        return data
    return data


def build_match_start(map_code: str = "") -> bytes:
    """Build the MATCH-START plaintext for the given map code.

    Returns the exact plaintext bytes to feed to `tcp_frame(MATCH_OPCODE, ...)`.
    Raises ValueError on an unrecognised map code.
    """
    map_id, is_craftland = _parse_map_code(map_code)

    if map_id is None:
        # No override → default BR template (Q07D64)
        return bytes.fromhex(MATCH_START_HEX_STANDARD)

    if is_craftland:
        if len(map_id) != 36:
            raise ValueError(
                f"Craftland map ID must be 36 chars, got {len(map_id)}: {map_id!r}"
            )
        template = MATCH_START_HEX_CRAFTLAND
        # 1. Replace the short 36-char ID
        old_short_hex = CRAFTLAND_DEFAULT_ID.encode().hex()
        new_short_hex = map_id.encode().hex()
        template = template.replace(old_short_hex, new_short_hex)
        # 2. Replace the full form "#FREEFIRE<id>/1"
        old_full_hex = f"#FREEFIRE{CRAFTLAND_DEFAULT_ID}/1".encode().hex()
        new_full_hex = f"#FREEFIRE{map_id}/1".encode().hex()
        template = template.replace(old_full_hex, new_full_hex)
        return bytes.fromhex(template)

    # Standard BR map
    if len(map_id) != 6:
        raise ValueError(
            f"BR map code must be 6 chars, got {len(map_id)}: {map_id!r}"
        )
    template = MATCH_START_HEX_STANDARD
    template = template.replace(
        STANDARD_DEFAULT_CODE.encode().hex(),
        map_id.encode().hex(),
    )
    return bytes.fromhex(template)


# ═══════════════════════════════════════════════════════════════════════
#  AES
# ═══════════════════════════════════════════════════════════════════════
def aes_enc(data, key=AES_KEY, iv=AES_IV):
    return AES.new(key, AES.MODE_CBC, iv).encrypt(pad(data, AES.block_size))

def aes_dec(data, key=AES_KEY, iv=AES_IV):
    if not data or len(data) % 16: return None
    try:
        try: return unpad(AES.new(key, AES.MODE_CBC, iv).decrypt(data), 16)
        except ValueError: return AES.new(key, AES.MODE_CBC, iv).decrypt(data)
    except Exception:
        return None

# ═══════════════════════════════════════════════════════════════════════
#  CRC7
# ═══════════════════════════════════════════════════════════════════════
_CRC7_TABLE = bytes([
    0,9,18,27,36,45,54,63,72,65,90,83,108,101,126,119,25,16,11,2,61,52,47,38,
    81,88,67,74,117,124,103,110,50,59,32,41,22,31,4,13,122,115,104,97,94,87,
    76,69,43,34,57,48,15,6,29,20,99,106,113,120,71,78,85,92,100,109,118,127,
    64,73,82,91,44,37,62,55,8,1,26,19,125,116,111,102,89,80,75,66,53,60,39,
    46,17,24,3,10,86,95,68,77,114,123,96,105,30,23,12,5,58,51,40,33,79,70,
    93,84,107,98,121,112,7,14,21,28,35,42,49,56,65,72,83,90,101,108,119,126,
    9,0,27,18,45,36,63,54,88,81,74,67,124,117,110,103,16,25,2,11,52,61,38,
    47,115,122,97,104,87,94,69,76,59,50,41,32,31,22,13,4,106,99,120,113,78,
    71,92,85,34,43,48,57,6,15,20,29,37,44,55,62,1,8,19,26,109,100,127,118,
    73,64,91,82,60,53,46,39,24,17,10,3,116,125,102,111,80,89,66,75,23,30,5,
    12,51,58,33,40,95,86,77,68,123,114,105,96,14,7,28,21,42,35,56,49,70,79,
    84,93,98,107,112,121,
])

def crc7(buf, c=0):
    c &= 0x7F
    for b in buf:
        c = _CRC7_TABLE[((2 * c) ^ b) & 0xFF] & 0x7F
    return c

# ═══════════════════════════════════════════════════════════════════════
#  TEA
# ═══════════════════════════════════════════════════════════════════════
_M, _DELTA, _ROUNDS = 0xFFFFFFFF, 0x9E3779B9, 16

def _tea_enc(v0, v1, k):
    s = 0
    for _ in range(_ROUNDS):
        s = (s + _DELTA) & _M
        v0 = (v0 + ((((v1 << 4) + k[0]) & _M) ^ ((v1 + s) & _M) ^ ((v1 >> 5) + k[1]))) & _M
        v1 = (v1 + ((((v0 << 4) + k[2]) & _M) ^ ((v0 + s) & _M) ^ ((v0 >> 5) + k[3]))) & _M
    return v0, v1

def _tea_dec(v0, v1, k):
    s = (_DELTA * _ROUNDS) & _M
    for _ in range(_ROUNDS):
        v1 = (v1 - ((((v0 << 4) + k[2]) & _M) ^ ((v0 + s) & _M) ^ ((v0 >> 5) + k[3]))) & _M
        v0 = (v0 - ((((v1 << 4) + k[0]) & _M) ^ ((v1 + s) & _M) ^ ((v1 >> 5) + k[1]))) & _M
        s = (s - _DELTA) & _M
    return v0, v1

def _udp_pad(c):
    p = (8 - (len(c) + 10) % 8) % 8
    return bytes([p]) + bytes(p + 2) + c + bytes(7)

def udp_enc(content, key):
    padded = _udp_pad(content)
    k = struct.unpack("<4I", key)
    out = bytearray(len(padded))
    pc = pi = bytes(8)
    for i in range(0, len(padded), 8):
        d = bytes(a ^ b for a, b in zip(padded[i:i+8], pc))
        x = struct.pack("<2I", *_tea_enc(*struct.unpack("<2I", d), k))
        c = bytes(a ^ b for a, b in zip(x, pi))
        out[i:i+8] = c
        pc, pi = c, d
    return bytes(out)

def udp_dec(body, key):
    if not body or len(body) % 8: return b""
    k = struct.unpack("<4I", key)
    out = bytearray(len(body))
    pc = pi = bytes(8)
    for i in range(0, len(body), 8):
        x = bytes(a ^ b for a, b in zip(body[i:i+8], pi))
        d = struct.pack("<2I", *_tea_dec(*struct.unpack("<2I", x), k))
        out[i:i+8] = bytes(a ^ b for a, b in zip(d, pc))
        pc, pi = body[i:i+8], d
    return bytes(out)

def strip_tea_pad(pl):
    if len(pl) < 10: return pl
    p = pl[0]
    start = p + 3
    end = len(pl) - 7
    if start >= end: return b""
    return pl[start:end]

# ═══════════════════════════════════════════════════════════════════════
#  Protobuf
# ═══════════════════════════════════════════════════════════════════════
def _wv(v):
    if v < 0: v &= (1 << 64) - 1
    out = bytearray()
    while True:
        b = v & 0x7F; v >>= 7
        if v: b |= 0x80
        out.append(b)
        if not v: break
    return bytes(out)

def _fv(n, v): return _wv((n << 3) | 0) + _wv(int(v))
def _fs(n, s):
    b = s.encode() if isinstance(s, str) else bytes(s)
    return _wv((n << 3) | 2) + _wv(len(b)) + b
def _fb(n, b): return _wv((n << 3) | 2) + _wv(len(b)) + bytes(b)

def _serialize(d):
    # Real client (and reference generator) emit fields in ascending field
    # number order; dict insertion order would fingerprint differently.
    out = bytearray()
    for k in sorted(d.keys(), key=lambda x: int(x)):
        v = d[k]
        if   isinstance(v, bool):               out += _fv(k, 1 if v else 0)
        elif isinstance(v, int):                out += _fv(k, v)
        elif isinstance(v, str):                out += _fs(k, v)
        elif isinstance(v, (bytes, bytearray)): out += _fb(k, v)
    return bytes(out)

def _rv(buf, off):
    r, s = 0, 0
    while True:
        b = buf[off]; off += 1
        r |= (b & 0x7F) << s
        if not (b & 0x80): return r, off
        s += 7

def _dec_len(raw, depth):
    if raw and all(32 <= b < 127 or b in (9, 10, 13) for b in raw):
        try: return raw.decode("utf-8")
        except Exception: pass
    if depth < 6 and len(raw) >= 2:
        try:
            sub, used = _parse(raw, depth + 1)
            if used == len(raw) and sub: return sub
        except Exception: pass
    try: return raw.decode("utf-8")
    except Exception: return raw

def _parse(buf, depth=0):
    out, off = {}, 0
    while off < len(buf):
        try: tag, off = _rv(buf, off)
        except Exception: break
        f, w = tag >> 3, tag & 7
        if f == 0: break
        try:
            if   w == 0: v, off = _rv(buf, off)
            elif w == 1: v = buf[off:off+8]; off += 8
            elif w == 2:
                ln, off = _rv(buf, off)
                chunk = buf[off:off+ln]; off += ln
                v = _dec_len(chunk, depth)
            elif w == 5: v = buf[off:off+4]; off += 4
            else: break
        except Exception: break
        if f in out:
            if isinstance(out[f], list): out[f].append(v)
            else: out[f] = [out[f], v]
        else: out[f] = v
    return out, off

def parse_proto(b):
    try: return _parse(b, 0)[0]
    except Exception: return {}

def _first(d, k, dflt=None):
    v = d.get(k, dflt)
    if isinstance(v, list): v = v[0] if v else dflt
    return v

def to_int(v, dflt=0):
    if isinstance(v, int): return v
    if isinstance(v, (bytes, bytearray)):
        try: return int(v.decode("ascii", "ignore"))
        except Exception: return dflt
    try: return int(v)
    except Exception: return dflt

def to_str(v, dflt=""):
    if isinstance(v, (bytes, bytearray)):
        try: return v.decode("utf-8", "ignore")
        except Exception: return dflt
    return v if isinstance(v, str) else str(v)

# ═══════════════════════════════════════════════════════════════════════
#  UDP framing
# ═══════════════════════════════════════════════════════════════════════
def non_reliable(mask):
    return "".join(c for c in mask if c != "2")

def build_pkt(cmd, content, key, mask, *, reliable=True, order_id=0,
              send_option=1, flags=1, msg_key=None, extra=b""):
    k0 = key[0]
    if extra: flags |= 4
    layout = [int(c) for c in (mask if reliable else non_reliable(mask))]
    body = udp_enc(content, key) if flags & 1 else content
    values = {0: send_option, 1: cmd, 2: order_id, 3: flags, 4: len(body)}
    head = b""
    for c in layout:
        v, n = values[c], FIELD_SIZES[c]
        head += (bytes([(v ^ k0) & 0xFF]) if n == 1
                 else struct.pack("<H", (v ^ ((k0 << 8) | k0)) & 0xFFFF))
    rest = head + bytes(b ^ k0 for b in extra) + body
    mk = msg_key if msg_key is not None else 90 + random.randrange(20)
    return bytes([mk, crc7(rest)]) + rest

def decode_header(pkt, key, mask):
    if len(pkt) < 8: return None
    k0 = key[0]
    v80 = ((k0 << 8) | k0) & 0xFFFF
    crc_ok = (pkt[1] & 0x7F) == crc7(pkt[2:])
    for m in (mask, non_reliable(mask)):
        off, f, valid = 2, {}, True
        for ch in m:
            c = int(ch); n = FIELD_SIZES[c]
            if off + n > len(pkt): valid = False; break
            if n == 1: f[FIELD_NAMES[c]] = pkt[off] ^ k0
            else: f[FIELD_NAMES[c]] = ((pkt[off] | (pkt[off+1] << 8)) ^ v80) & 0xFFFF
            off += n
        if not valid: continue
        if f["flags"] > 0x1F or f["sendOption"] > 7: continue
        extra = 3 if f["flags"] & 4 else 0
        if f["length"] != len(pkt) - off - extra: continue
        return {"mask": m, "header_len": off, "extra": extra,
                "crc_ok": crc_ok, "msg_key": pkt[0], "orderId": None, **f}
    return None

# ═══════════════════════════════════════════════════════════════════════
#  UDP packet builders
# ═══════════════════════════════════════════════════════════════════════
def pkt_hello(player_id, suffix, key, mask, msg_key=0x62):
    data = f"{player_id}_{suffix}".encode()
    data = data.ljust(16, b"\x00")[:16]
    # Fresh CRAFTLAND capture: body 48B padded -> content 33B =
    # 4B prefix + 16B player_id_suffix + 9 zero bytes + b5010005.
    body = b"\x10\x00\x00\x00" + data + b"\x00" * 9 + b"\xb5\x01\x00\x05"
    return build_pkt(1, body, key, mask, reliable=True, order_id=0,
                     send_option=1, flags=1, msg_key=msg_key)

def pkt_ack(acked, key, mask, msg_key=0x68):
    body = struct.pack("<H", acked & 0xFFFF)
    return build_pkt(2, body, key, mask, reliable=False, order_id=0,
                     send_option=0, flags=1, msg_key=msg_key)

def pkt_auth3043(seq, account_id, match_id, key, mask, order_id, msg_key,
                 extra=b""):
    # Capture parity: seq + varint(acc) + varint(match_id) = 15B for a
    # 9-byte match id (body 32B, pad 7).
    body = bytes([seq & 0xFF]) + _wv(account_id) + _wv(match_id)
    return build_pkt(3043, body, key, mask, reliable=True, order_id=order_id,
                     send_option=2, flags=1, msg_key=msg_key, extra=extra)


def pkt_auth447(key, mask, order_id=2, msg_key=0x61,
                hash_hex=None, blob=None):
    # Fresh CRAFTLAND capture: plain 506B/padded 520B =
    # 008001 + 64-char hex + 439B opaque session blob.
    hx = AUTH447_HASH_HEX if hash_hex is None else str(hash_hex)
    try:
        hb = bytes.fromhex(hx)
    except ValueError:
        hb = b""
    if len(hx) != 64 or len(hb) != 32:
        raise ValueError("AUTH-447 hash must be 64 hex chars")
    if blob is None:
        blob_b = bytes.fromhex(AUTH447_BLOB_HEX)
    elif isinstance(blob, str):
        blob_b = bytes.fromhex(blob)
    else:
        blob_b = bytes(blob)
    if len(blob_b) != 439:
        raise ValueError(f"AUTH-447 blob must be 439 bytes, got {len(blob_b)}")
    body = bytes.fromhex("008001") + hx.encode() + blob_b
    return build_pkt(447, body, key, mask, reliable=True, order_id=order_id,
                     send_option=2, flags=1, msg_key=msg_key)


def _build_auth448(acc, mid, rc, rn, uid_for_antiban=None, region="IND",
                   token=None, client_ip=None):
    # Identity sent in the UDP auth must match the HTTP login session
    # (same captured profile, client version, build number and
    # region-pinned client IP). Fresh capture (169B content) omits the
    # trailing dev_hash and matches this layout byte-for-byte.
    reg = _canonical_login_region(region)
    p_static, _p_login, _p_data = selected_profile("login")

    def _per_uid_client_ip(uid):
        return pick_client_ip(_login_region_key(reg),
                              seed=(f'{uid}|{reg}' if uid else None))

    if client_ip is None:
        client_ip = _per_uid_client_ip(uid_for_antiban)
    else:
        client_ip = str(client_ip)
    dev_id = str(p_static.get(83) or GAME_VERSION_CODE)
    client_ver = str(p_static.get(7) or CLIENT_VERSION)
    region_code = "IN" if reg in ("IND", "IN") else str(reg or "IN")[:2]
    if token is None:
        token = os.environ.get("MIDX_AUTH448_TOKEN") or AUTH448_TOKEN_HEX
    token_hex = str(token)
    try:
        token_b = bytes.fromhex(token_hex)
    except ValueError:
        token_b = b""
    if len(token_b) != 8:
        raise ValueError("AUTH-448 token must be 8 bytes hex")

    o = bytearray()
    o += _wv(acc) + _wv(mid)
    o += bytes([0x01, 0x35])
    o += _wv(mid)
    o += bytes.fromhex("2000e907000001000102020101")
    o += _wv((len(region_code) << 1)) + region_code.encode()
    o += bytes.fromhex("0002030001000004")
    o += _wv((len(client_ver) << 1)) + client_ver.encode()
    o += _wv((len(dev_id) << 1)) + dev_id.encode()
    o += bytes(8)
    o += _wv((len(rc) << 1)) + rc.encode()
    o += _wv((len(rn) << 1)) + rn.encode()
    # Fresh CRAFTLAND 169B content: 10 zero bytes + 01 + 5 zeros + 01 +
    # 4 zeros + 01 + 0c00 (exact 24B before the 8B token).
    o += bytes.fromhex("000000000000000000000100000000000100000000010c00")
    o += token_b
    o += bytes.fromhex("110200")
    o += _wv((len(client_ip) << 1)) + client_ip.encode()
    o += bytes(1)
    return bytes(o)

def pkt_auth448(acc, mid, rc, rn, key, mask, order_id=3, msg_key=0x5c,
                uid=None, region="IND", token=None, client_ip=None):
    body = _build_auth448(acc, mid, rc, rn, uid_for_antiban=uid,
                          region=region, token=token, client_ip=client_ip)
    return build_pkt(448, body, key, mask, reliable=True, order_id=order_id,
                     send_option=2, flags=1, msg_key=msg_key)


def pkt_ping(tick, key, mask, msg_key=None):
    if msg_key is None: msg_key = random.choice(PING_MSG_KEYS)
    body = _wv(tick & 0xFFFFFFFF) + b"\x00\x00\x00"
    return build_pkt(3, body, key, mask, reliable=False, order_id=0,
                     send_option=0, flags=0, msg_key=msg_key)

def pkt_idle(key, mask, msg_key=0x64):
    body = struct.pack("<I", int(time.time() * 1000) & 0xFFFFFFFF) + b"\x00" * 4
    return build_pkt(4, body, key, mask, reliable=False, order_id=0,
                     send_option=0, flags=1, msg_key=msg_key)

# ═══════════════════════════════════════════════════════════════════════
#  cmd=176 parser
# ═══════════════════════════════════════════════════════════════════════
def parse_player_sync(plain):
    if not plain: return 0, 0, (0.0, 0.0, 0.0)
    def _pos_from_bytes(b):
        if isinstance(b, (bytes, bytearray)) and len(b) >= 12:
            return struct.unpack("<fff", b[:12])
        return None
    def _pos_from_nested(b):
        if not isinstance(b, (bytes, bytearray)): return None
        try:
            pn, _ = _parse(b, 0)
            def _f(v):
                if isinstance(v, list): v = v[0] if v else b""
                if isinstance(v, (bytes, bytearray)) and len(v) >= 4:
                    return struct.unpack("<f", v[:4])[0]
                return 0.0
            return (_f(pn.get(1)), _f(pn.get(2)), _f(pn.get(3)))
        except Exception:
            return None
    try:
        node, _ = _parse(plain, 0)
        if isinstance(node, dict) and node:
            def g(f):
                v = node.get(f)
                if isinstance(v, list): return v[0] if v else None
                return v
            eid, aid, pos_raw = g(1), g(2), g(3)
            if isinstance(eid, int) and 0 < eid < 100000:
                pos = (_pos_from_bytes(pos_raw) or _pos_from_nested(pos_raw)
                       or (0.0, 0.0, 0.0))
                return int(eid), int(aid if isinstance(aid, int) else 0), pos
    except Exception:
        pass
    if len(plain) >= 24:
        try:
            eid, aid, x, y, z, _st = struct.unpack("<IIfffI", plain[:24])
            if 0 < eid < 100000:
                return int(eid), int(aid), (x, y, z)
        except Exception:
            pass
    if len(plain) >= 8:
        try:
            eid, aid = struct.unpack("<II", plain[:8])
            if 0 < eid < 100000:
                return int(eid), int(aid), (0.0, 0.0, 0.0)
        except Exception:
            pass
    return 0, 0, (0.0, 0.0, 0.0)

# ═══════════════════════════════════════════════════════════════════════
#  Recursive UDP-server finder
# ═══════════════════════════════════════════════════════════════════════
import re
_IP_PORT_RE = re.compile(rb"(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}):(\d{1,5})")
_IP_PORT_STR_RE = re.compile(r"(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}):(\d{1,5})")

def _valid_ip_port(host, port):
    try:
        parts = host.split(".")
        if len(parts) != 4: return False
        if not all(0 <= int(p) <= 255 for p in parts): return False
        n = int(port)
        if not (1 <= n <= 65535): return False
        if parts[0] in ("0", "127") and parts[3] == "1": return False
        return True
    except Exception:
        return False

def find_udp_server(tree, depth=0, _seen=None):
    if _seen is None: _seen = set()
    if id(tree) in _seen: return None
    _seen.add(id(tree))
    if depth > 10: return None
    if isinstance(tree, dict):
        for v in tree.values():
            if isinstance(v, str):
                h, s, p = v.partition(":")
                if s and _valid_ip_port(h, p): return v
            r = find_udp_server(v, depth + 1, _seen)
            if r: return r
    elif isinstance(tree, list):
        for item in tree:
            r = find_udp_server(item, depth + 1, _seen)
            if r: return r
    elif isinstance(tree, (bytes, bytearray)):
        m = _IP_PORT_RE.search(bytes(tree))
        if m:
            h = m.group(1).decode(); p = m.group(2).decode()
            if _valid_ip_port(h, p): return f"{h}:{p}"
        sub = parse_proto(bytes(tree))
        if sub: return find_udp_server(sub, depth + 1, _seen)
    return None

def _resolve_mask(raw):
    if raw and len(raw) >= 5:
        cand = raw[-5:]
        if sorted(cand) == list("01234"):
            info(f"mask resolved: {raw!r} → {cand!r}")
            return cand
    if raw: warn(f"mask {raw!r} invalid → {DEFAULT_MASK}")
    return DEFAULT_MASK

# ═══════════════════════════════════════════════════════════════════════
#  DNS
# ═══════════════════════════════════════════════════════════════════════
async def resolve_host(h):
    if not h: return h
    p = h.split(".")
    if len(p) == 4 and all(x.isdigit() and 0 <= int(x) <= 255 for x in p):
        return h
    try:
        inf = await asyncio.get_running_loop().getaddrinfo(h, None,
                                                          family=socket.AF_INET)
        if inf: return inf[0][4][0]
    except Exception: pass
    return h

# ═══════════════════════════════════════════════════════════════════════
#  Login chain — MIDX LoginKit (MajorLogin + GetLoginData, naya wala)
#  Source: MidxLogin.py v1.0 · verified live 2026-12-16
# ═══════════════════════════════════════════════════════════════════════
def _oauth(uid, pwd, proxy=None):
    r = requests.post(OAUTH_URL, headers={
        "User-Agent": "GarenaMSDK/4.0.19P9(SM-M526B ;Android 13;en;IN;)",
        "Content-Type": "application/x-www-form-urlencoded",
        "Connection": "close",
    }, data={
        "uid": uid, "password": pwd, "response_type": "token",
        "client_type": "2", "client_secret": CLIENT_SECRET, "client_id": APP_ID,
    }, proxies=_proxies(proxy), timeout=20, verify=False)
    if r.status_code != 200:
        raise RuntimeError(f"OAuth HTTP {r.status_code}: {r.text[:200]}")
    j = r.json()
    oid, at = j.get("open_id"), j.get("access_token")
    if not oid or not at:
        raise RuntimeError(f"OAuth missing: {j}")
    return oid, at

# ─────────────────────────────────────────────────────────────────────
#  MIDX LoginKit — MajorLogin + GetLoginData (naya wala)
#  Source: MidxLogin.py v1.0 — verified live 2026-12-16 (OB56)
#  Host: loginbp.ppmainecoonghj.com (user config 17-Dec-2026 + capture SNI
#  dono confirm — real client isi host par MajorLogin karta hai).
#  Body key server-side ROTATE hoti hai → key-rotation fallback bhi hai.
# ─────────────────────────────────────────────────────────────────────

# Real-client region routing (same mapping as the reference generator):
# server host is shared, client host depends on the IND / AMERICA / OTHERS
# group. BR logs in as SAC (client.us) but keeps its country elsewhere.
REGION_URLS = {
    "IND": {"server": "https://loginbp.ppmainecoonghj.com/",
            "client": "https://client.ind.freefiremobile.com/"},
    "AMERICA": {"server": "https://loginbp.ppmainecoonghj.com/",
                "client": "https://client.us.freefiremobile.com/"},
    "OTHERS": {"server": "https://loginbp.ppmainecoonghj.com/",
               "client": "https://clientbp.ppmainecoonghj.com/"},
}
AMERICA_REGIONS = {"AMERICA", "US", "USA", "NA", "BR", "SAC", "CA", "MX", "LATAM"}
LOGIN_REGION_OVERRIDES = {"BR": "SAC"}

_LANG_MAP = {
    "BD": "bn", "IND": "hi", "IN": "hi", "SG": "en", "PK": "ur", "ID": "id",
    "TH": "th", "VN": "vi", "TW": "zh", "BR": "pt", "MENA": "ar", "ME": "ar",
    "NA": "en", "SAC": "es", "EU": "en", "EUROPE": "en", "RU": "ru",
    "US": "en", "USA": "en",
}
_LOGIN_REGION_ALIAS = {"IN": "IND", "AMERICA": "US", "USA": "US", "NA": "US",
                      "MENA": "ME", "EU": "EUROPE", "CIS": "RU"}


def _canonical_login_region(region):
    r = str(region or "").strip().upper()
    return _LOGIN_REGION_ALIAS.get(r, r)


def _login_region_key(region):
    reg = _canonical_login_region(region)
    return LOGIN_REGION_OVERRIDES.get(reg, reg)


def _lang_for(region):
    r = str(region or "").upper()
    return _LANG_MAP.get(_canonical_login_region(r)) or _LANG_MAP.get(r, "en")


def _region_group(region):
    reg = str(region or "").upper()
    if reg in ("IND", "IN"):
        return "IND"
    if reg in AMERICA_REGIONS:
        return "AMERICA"
    return "OTHERS"


def region_urls(region):
    return REGION_URLS[_region_group(region)]


def region_server(region):
    return region_urls(region)["server"].rstrip("/")


def region_client(region):
    return region_urls(region)["client"].rstrip("/")


def norm_region(region):
    return _canonical_login_region(region)


# Region-plausible city/state for GetLoginData fields 90/91 (kept coherent
# with the region-pinned client IP written to field 20).
_REGION_CITY = {
    "IND": ("New Delhi", "DL"), "SG": ("Singapore", "SG"),
    "ID": ("Jakarta", "JK"), "TH": ("Bangkok", "TH"),
    "PK": ("Karachi", "SD"), "BD": ("Dhaka", "DH"),
    "VN": ("Hanoi", "HN"), "ME": ("Riyadh", "RI"),
    "BR": ("São Paulo", "SP"), "SAC": ("São Paulo", "SP"),
    "USA": ("Los Angeles", "CA"), "NA": ("Los Angeles", "CA"),
    "US": ("Los Angeles", "CA"), "EUROPE": ("London", "EN"),
    "EU": ("London", "EN"), "RU": ("Moscow", "MC"),
    "TW": ("Taipei", "TP"),
}


def region_city(region):
    return _REGION_CITY.get(_canonical_login_region(region),
                            _REGION_CITY.get(str(region or "").upper(),
                                             ("New Delhi", "DL")))


def _host_of(url):
    try:
        from urllib.parse import urlparse
        return (urlparse(str(url)).hostname or "").lower()
    except Exception:
        return ""


def apply_ip_headers(headers, client_ip):
    """Same three IP headers the real client sends (reference parity)."""
    if not client_ip:
        return headers
    headers["X-Forwarded-For"] = client_ip
    headers["X-Real-IP"] = client_ip
    headers["Client-IP"] = client_ip
    return headers

# Body cipher keys. HAR capture (2026-12-21) proved the real client uses the
# REGISTER key for MajorLogin/GetLoginData; the others are legacy fallbacks.
BODY_KEYS = [
    (b"4>!?DMF*4U+:T$.4", b"tru1*eN!tIC.b}j~"),    # HAR-verified (MajorLogin/GLD)
    (b"&l87h*%W9j45j$ya", b"Jh7%$ga$yei*tap#"),    # legacy
    (b"Yg&tc%DEuh6%Zc^8", b"6oyZDr22E3ychjM%"),    # retired
]
_MAJOR_BODY_KEY = BODY_KEYS[0]

# Guest connect API (token:grant for uid/password logins)
GRANT_APP_ID   = 100067
GRANT_API_KEY  = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
GRANT_API_BASE = "https://100067.connect.garena.com"

# Region client-IP pools (X-Forwarded-For pinning + payload field 20)
REGION_IP_CIDRS = {
    "IND": ["1.6.0.0/15", "1.38.0.0/15", "14.96.0.0/15", "27.4.0.0/14",
            "27.56.0.0/13", "49.32.0.0/11", "106.51.0.0/16", "117.192.0.0/12",
            "182.64.0.0/11", "203.192.192.0/19", "219.64.0.0/12"],
    "BD": ["27.147.128.0/17", "37.111.192.0/19", "49.0.32.0/20",
           "59.152.96.0/20", "114.130.0.0/17", "115.127.0.0/17",
           "119.30.32.0/20", "123.49.0.0/18"],
    "ID": ["36.64.0.0/11", "101.255.0.0/16", "103.10.60.0/22",
           "114.120.0.0/13", "180.240.0.0/12", "202.134.0.0/16"],
    "TH": ["1.46.0.0/15", "27.55.0.0/16", "49.228.0.0/15", "101.108.0.0/15",
           "171.96.0.0/13", "203.150.0.0/16"],
    "VN": ["1.52.0.0/14", "14.160.0.0/11", "27.64.0.0/12", "113.160.0.0/12",
           "171.224.0.0/11", "203.113.128.0/18"],
    "PK": ["39.32.0.0/11", "111.68.96.0/19", "182.176.0.0/12",
           "203.81.192.0/19", "119.73.0.0/16"],
    "ME": ["2.88.0.0/13", "5.100.0.0/14", "31.166.0.0/15", "37.104.0.0/13",
           "94.200.0.0/13", "176.28.0.0/15"],
    "BR": ["177.0.0.0/13", "186.192.0.0/12", "189.0.0.0/11",
           "200.96.0.0/12", "201.0.0.0/12", "177.128.0.0/12"],
    "RU": ["2.92.0.0/14", "5.136.0.0/13", "31.128.0.0/12", "46.0.0.0/12",
           "77.88.0.0/15", "95.108.0.0/14"],
    "NA": ["3.0.0.0/9", "8.0.0.0/12", "12.0.0.0/10", "24.0.0.0/10",
           "67.0.0.0/10", "72.0.0.0/11", "98.0.0.0/10"],
    "SG": ["116.12.0.0/14", "118.189.0.0/16", "119.56.0.0/16",
           "165.21.0.0/16", "175.156.0.0/14", "182.55.0.0/16",
           "183.90.0.0/16", "202.156.0.0/16", "203.116.0.0/14",
           "210.184.0.0/13"],
    "MENA": ["2.88.0.0/13", "5.100.0.0/14", "31.166.0.0/15",
             "37.104.0.0/13", "94.200.0.0/13", "176.28.0.0/15"],
    "EUROPE": ["2.16.0.0/12", "5.144.0.0/14", "31.40.0.0/14",
               "46.16.0.0/14", "62.0.0.0/12", "80.0.0.0/11",
               "194.0.0.0/10"],
    "USA": ["3.0.0.0/9", "8.0.0.0/12", "12.0.0.0/10", "24.0.0.0/10",
            "67.0.0.0/10", "72.0.0.0/11", "98.0.0.0/10"],
    "SAC": ["186.0.0.0/10", "190.0.0.0/11", "200.0.0.0/11",
            "179.0.0.0/11", "191.0.0.0/11"],
    "TW": ["1.160.0.0/12", "36.224.0.0/12", "114.24.0.0/12",
           "118.160.0.0/12", "210.60.0.0/14", "220.128.0.0/12"],
}

# Real-client device profile - byte-exact vs the OB56 captures (work/rbc)
REAL_CLIENT_PROFILE = _OG_V2_LOGIN if (_OG_V2_LOGIN) else {
    8: 'Android OS 11 / API-30 (RP1A.200720.012/P7UH_JDC)', 9: 'Handheld',
    12: 1080, 13: 2400, 14: '409', 15: 'ARM64 FP ASIMD AES VMH | 3052 | 10',
    16: 4086, 17: 'Adreno (TM) 730', 18: 'OpenGL ES 3.2 v1.r42p1',
    24: 'Handheld', 25: 'Poco M2102J20SG', 57: '1ac4b80ecf0478a44203bf8fac6120f5',
    60: 84552, 61: 72757, 62: 4425, 63: 2992, 64: 72757, 65: 84552,
    66: 72757, 67: 84552, 73: 2,
    74: '/data/app/~~p7Uh_JDc-8hCjRgLvsaRqg==/com.garena.game.ffi-com74619==/lib/arm64',
    76: 2,
    77: '8f5243298552d35a99f44ee9a6bb3b6f|/data/app/~~p7Uh_JDc-8hCjRgLvsaRqg==/com.garena.game.ffi-com98409==/base.apk',
    78: 2, 79: 2, 81: '64', 85: 3, 86: 'OpenGLES3', 87: 8191, 88: 4,
    92: 8780, 93: 'android', 95: 111207, 97: 1,
    94: 'dTGvSqQioY7Spebge98lrZ5DcfRsOpJRMeN6AEY6epbS6YzRZ9mJbHYR',
    96: '{"cur_rate":[60,45,90],"support_etc2":true}',
    104: 12780, 105: 1,
    106: 'https://dl-tata.freefireind.in/live/ABHotUpdates/|https://core-tata.freefireind.in/live/ABHotUpdates/|ac2c27398b1d5d95a4b6b6e04fa94066',
    107: '1.1686d744a88f55b9',
}
REAL_CLIENT_PROFILE_GETLOGIN = _OG_V2_GETLOGIN if (_OG_V2_GETLOGIN) else dict(REAL_CLIENT_PROFILE)





def device_identity(uid):
    """Per-account identity - ONLY fields the real client varies.

    Sealed fields (57 device hash, 73/74/76/77 apk/lib paths, 83 version
    code, 93 client channel, 94 certificate, 104 client integrity,
    107 vercfg sign, 108 GGRE) must stay byte-identical to the captured
    profile, otherwise the GGRE attestation no longer matches the body and
    the server flags/bans the account.
    """
    s = str(uid).strip()
    gaid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"gaid.{s}"))
    dev_id = "02-" + str(uuid.uuid5(uuid.NAMESPACE_DNS, f"dev.{s}"))
    return {"_device_id": dev_id, 19: f"Google|{gaid}"}

def _region_cidrs(region):
    canon = _canonical_login_region(region)
    keys = [canon]
    if canon == "US":
        keys = ["US", "USA", "NA"]
    elif canon == "ME":
        keys = ["ME", "MENA"]
    for k in keys:
        if k in REGION_IP_CIDRS:
            return REGION_IP_CIDRS[k], k
    return REGION_IP_CIDRS["IND"], "IND"


def pick_client_ip(region, seed=None):
    """Region CIDR se client IP. seed diya to wo IP stable hoga (us
    account ke har login par wahi IP) — random har call par alag IP
    MajorLogin vs GetLoginData me mismatch tha."""
    cidrs, _key = _region_cidrs(region)
    rng = random.Random(seed) if seed is not None else random
    try:
        net = ipaddress.ip_network(rng.choice(cidrs), strict=False)
        total = 2 ** (32 - net.prefixlen)
        return str(net.network_address + rng.randint(1, max(total - 2, 1)))
    except Exception:
        return "1.6.0.1"


def mksdk_ua(region):
    return MSDK_UA_TMPL.format(lang=_lang_for(region),
                               region=_canonical_login_region(region))


# Real-client MajorLogin UA (capture unity_headers se byte-exact)
UNITY_UA = UNITY_LOGIN_UA



def build_login_fields(open_id, access_token, region="IND", lang=None,
                       uid=None, dev=None, client_ip=None):
    """MajorLogin fields = selected captured static profile + GGRE login
    blob, then only the per-account fields a real client varies
    (3/19/20/21/22/26/29). Same as reference `_og_login_fields`."""
    reg = _canonical_login_region(region)
    p_static, p_login, _p_data = selected_profile("login")
    if client_ip is None:
        client_ip = pick_client_ip(
            _login_region_key(reg),
            seed=(f"{uid}|{reg}" if uid is not None else None))
    f = dict(p_static)
    f[108] = p_login
    f.update({
        3: datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        19: ((dev or {}).get("unique_device_id")
             or (device_identity(uid).get(19) if uid is not None else None)
             or f"Google|{uuid.uuid4()}"),
        20: client_ip,
        21: lang or "en",
        22: str(open_id),
        26: str(reg or "BD").upper(),
        29: str(access_token),
    })
    # field 76 = main-client engine. The real-device profile's value 3 is
    # IND-only and forces lock=IND on every region; non-IND servers need the
    # main-client value 2 so the XFF/region pin is honoured.
    if reg not in ("IND", "IN"):
        f[76] = 2
    return f


def build_login_fields_getlogin(open_id, jwt_token, region="IND", lang=None,
                                uid=None, dev=None, client_ip=None):
    """GetLoginData fields = MajorLogin body + city/state, f85=3, f99='0'
    and the data GGRE blob. Same as reference `_og_getlogin_fields`."""
    f = build_login_fields(open_id, jwt_token, region, lang, uid=uid,
                           dev=dev, client_ip=client_ip)
    city, state = region_city(region)
    f[85] = 3
    f[90] = city
    f[91] = state
    f[99] = "0"
    f[108] = selected_profile("login")[2]
    return f



def encrypt_body(proto_bytes, idx=0):
    """Encrypt with one of the rotating body keys (idx 0 = live key)."""
    k, iv = BODY_KEYS[idx % len(BODY_KEYS)]
    return AES.new(k, AES.MODE_CBC, iv).encrypt(pad(proto_bytes, 16))


def _headers(region, bearer=None, content_type="application/x-www-form-urlencoded",
             uid=None, client_ip=None):
    """MajorLogin headers, byte-for-byte the real client's set.

    Authorization is literally `Bearer` (no token) for MajorLogin; the
    session token travels in body field 29 instead.
    """
    h = {
        "User-Agent": UNITY_LOGIN_UA,
        "Accept-Encoding": "deflate, gzip",
        "X-GA-SV": str(int(time.time())),
        "Authorization": "Bearer",
        "X-GA": "v1 1",
        "ReleaseVersion": RELEASE_VERSION,
        "Content-Type": content_type,
        "X-Unity-Version": UNITY_LOGIN_VERSION,
        "Accept": "*/*",
    }
    return h


def _getlogin_headers(jwt, region, uid=None, client_ip=None, client_base=None):
    """GetLoginData headers: JWT bearer + Host (latest HAR has no
    X-EP-Counter and no X-Forwarded-For)."""
    cbase = (client_base or region_client(_login_region_key(region))).rstrip("/")
    h = {
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "Authorization": f"Bearer {jwt}",
        "Content-Type": "application/x-www-form-urlencoded",
        "Host": _host_of(cbase) or "clientbp.freefireind.in",
        "ReleaseVersion": RELEASE_VERSION,
        "User-Agent": UNITY_LOGIN_UA,
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "X-Unity-Version": UNITY_LOGIN_VERSION,
    }
    return h


_PROXY_POOL = {"list": None, "assigned": {}, "dead": set(),
               "lock": threading.Lock()}


def _load_proxy_pool():
    if _PROXY_POOL["list"] is not None:
        return _PROXY_POOL["list"]
    items = []
    try:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "proxies.txt")
        if os.path.exists(p):
            with open(p, encoding="utf-8", errors="ignore") as f:
                items = [ln.strip() for ln in f
                         if ln.strip() and not ln.strip().startswith("#")]
    except Exception:
        items = []
    _PROXY_POOL["list"] = items
    return items


def proxy_for(uid):
    """One stable proxy per account (proxies.txt); MIDX_PROXY overrides.
    Proxies marked dead (407/tunnel failure) are never handed out again."""
    env = (os.environ.get("MIDX_PROXY") or "").strip()
    if env:
        if env.lower() in ("direct", "none", "off", "0", "false"):
            return None
        return env
    if (os.environ.get("MIDX_NO_PROXY") or "").strip().lower() not in ("", "0", "false"):
        return None
    if proxy_pool_disabled():
        return None
    pool = _load_proxy_pool()
    if not pool:
        return None
    key = str(uid)
    with _PROXY_POOL["lock"]:
        dead = _PROXY_POOL.setdefault("dead", set())
        live = [p for p in pool if p not in dead]
        if not live:
            return None
        cur = _PROXY_POOL["assigned"].get(key)
        if cur not in live:
            _PROXY_POOL["assigned"][key] = live[
                len(_PROXY_POOL["assigned"]) % len(live)]
        return _PROXY_POOL["assigned"][key]


def mark_proxy_dead(proxy):
    """A proxy returned 407/tunnel failure - drop it for this process."""
    if not proxy:
        return
    p = str(proxy).strip()
    with _PROXY_POOL["lock"]:
        _PROXY_POOL.setdefault("dead", set()).add(p)
        for key, val in list(_PROXY_POOL["assigned"].items()):
            if val == p:
                _PROXY_POOL["assigned"].pop(key, None)


# ═════════════════════════════════════════════════════════════════════
#  PROXY FAILSAFE  — VPS (Instabox) par proxy port blocked ho toh bot
#  ruke nahi: proxy gire toh direct (seedha VM IP) se login retry hota
#  hai, aur lagatar _PROXY_FAIL_LIMIT failures ke baad poora proxy pool
#  OFF ho jata hai (sab accounts direct chalte hain).
#  Manual off:  MIDX_NO_PROXY=1  ya  MIDX_PROXY=direct
# ═════════════════════════════════════════════════════════════════════

_PROXY_FAIL = {"n": 0, "disabled": False, "lock": threading.Lock()}
_PROXY_FAIL_LIMIT = 5


def _proxy_error(e) -> bool:
    """Kya ye proxy-ki-wajah-se-fail tha? (407 / tunnel / connect / max retries)"""
    em = str(e).lower()
    return ("proxy" in em or "tunnel" in em or "407" in em
            or "max retries exceeded" in em or "socks" in em)


def note_proxy_failure(proxy=None):
    if proxy:
        mark_proxy_dead(proxy)
    with _PROXY_FAIL["lock"]:
        _PROXY_FAIL["n"] += 1
        if _PROXY_FAIL["n"] >= _PROXY_FAIL_LIMIT and not _PROXY_FAIL["disabled"]:
            _PROXY_FAIL["disabled"] = True
            warn(f"proxy pool OFF kiya ({_PROXY_FAIL['n']} failures) -> "
                 f"ab direct mode (bina proxy) chalega")


def proxy_pool_disabled() -> bool:
    with _PROXY_FAIL["lock"]:
        return _PROXY_FAIL["disabled"]


def _proxies(proxy):
    if not proxy:
        return None
    p = proxy if "://" in proxy else "http://" + proxy
    return {"http": p, "https": p}


def _post_with_rotation(url, proto_bytes, headers, proxy=None, timeout=20):
    last = None
    for idx in range(len(BODY_KEYS)):
        body = encrypt_body(proto_bytes, idx)
        try:
            r = requests.post(url, headers=headers, data=body,
                              proxies=_proxies(proxy), timeout=timeout, verify=False)
        except Exception as e:
            raise
        if r.status_code == 429:
            import time, random
            sleep_t = random.uniform(10, 25)
            try:
                warn(f"HTTP 429 rate limit, sleeping {sleep_t:.1f}s before retry")
                time.sleep(sleep_t)
            except:
                pass
            try:
                r = requests.post(url, headers=headers, data=body,
                                  proxies=_proxies(proxy), timeout=timeout, verify=False)
            except:
                pass
        if r.status_code != 500 or idx == len(BODY_KEYS) - 1:
            return r
        last = r
    return last


def _jwt_payload(jwt):
    try:
        return json.loads(base64.urlsafe_b64decode(jwt.split(".")[1] + "=="))
    except Exception:
        return {}


def pb_parse(buf):
    """Flat protobuf decode -> {field_num: value} (ints/str/bytes).
    (MidxLogin.py wala — nested-decode nahi, taaki raw session-key bytes
    kahin dict na ban jaayein.)"""
    out, i, n = {}, 0, len(buf)
    while i < n:
        key, shift = 0, 0
        while i < n:
            b = buf[i]; i += 1
            key |= (b & 0x7F) << shift
            if not (b & 0x80):
                break
            shift += 7
        num, wt = key >> 3, key & 7
        if wt == 0:
            v, shift = 0, 0
            while i < n:
                b = buf[i]; i += 1
                v |= (b & 0x7F) << shift
                if not (b & 0x80):
                    break
                shift += 7
            out[num] = v
        elif wt == 2:
            ln, shift = 0, 0
            while i < n:
                b = buf[i]; i += 1
                ln |= (b & 0x7F) << shift
                if not (b & 0x80):
                    break
                shift += 7
            data = buf[i:i + ln]; i += ln
            try:
                out[num] = data.decode("utf-8")
            except Exception:
                out[num] = data
        elif wt == 5:
            i += 4
        elif wt == 1:
            i += 8
        else:
            break
    return out


def _as_text(v):
    if isinstance(v, (bytes, bytearray)):
        try:
            return v.decode("utf-8", "ignore")
        except Exception:
            return ""
    return v if isinstance(v, str) else ""


def _as_key16(v):
    """Response field 22/23 (session key/iv) ko 16-byte me badlo."""
    if isinstance(v, (bytes, bytearray)):
        b = bytes(v)
    elif isinstance(v, str):
        b = None
        if len(v) == 32:
            try:
                b = bytes.fromhex(v)
            except ValueError:
                b = None
        if b is None:
            try:
                b = v.encode("utf-8")
            except Exception:
                b = b""
    else:
        b = b""
    return b if len(b) == 16 else b""


def grant(uid, password, device_id=None, region="IND", proxy=None):
    """Guest token:grant (uid/password → open_id/access_token).
    Naya JSON + HMAC-signature endpoint; fail ho to login() purana OAuth
    try karta hai."""
    device_id = device_id or device_identity(uid)["_device_id"]
    try:
        uid_val = int(str(uid).strip())
    except ValueError:
        uid_val = str(uid).strip()
    payload = json.dumps({
        "client_id": GRANT_APP_ID, "client_secret": GRANT_API_KEY,
        "client_type": 2, "device_id": device_id, "password": password,
        "response_type": "token", "uid": uid_val},
        separators=(",", ":"))
    sig = hmac.new(GRANT_API_KEY.encode(), payload.encode(),
                   hashlib.sha256).hexdigest()
    headers = {
        "Connection": "Keep-Alive", "Accept": "application/json",
        "Accept-Encoding": "gzip",
        "Content-Type": "application/json; charset=utf-8",
        "Host": "100067.connect.garena.com", "User-Agent": mksdk_ua(region),
        "Authorization": f"Signature {sig}",
        "X-GA-SV": str(int(time.time())),
    }
    # Real client sends the three IP headers. Proxy exit IP can conflict with
    # the pinned region IP (observed live: 400 BR_IP_FORBIDDEN_REGISTER), so
    # only add them on a direct connection.
    if not proxy:
        apply_ip_headers(headers, pick_client_ip(
            _login_region_key(region), seed=f"{uid}|{region}"))
    r = requests.post(f"{GRANT_API_BASE}/api/v2/oauth/guest/token:grant",
                      headers=headers, data=payload,
                      proxies=_proxies(proxy), timeout=20, verify=False)
    if r.status_code != 200:
        raise RuntimeError(f"token:grant HTTP {r.status_code}: "
                           f"{(r.text or '')[:200]}")
    j = r.json()
    if j.get("code") != 0:
        raise RuntimeError(f"token:grant api_{j.get('code')}: "
                           f"{json.dumps(j)[:200]}")
    return j["data"]["open_id"], j["data"]["access_token"], device_id


def _extract_major(raw):
    """MajorLogin response → (jwt, key, iv, acc_id, kts).
    JWT response proto field 8 se hi padho (raw regex overshoot karke
    signature bigad deta hai jo GetLoginData 401 de deta hai)."""
    for off in (64, 0):
        if len(raw) <= off:
            continue
        chunk = raw[off:]
        resp = pb_parse(chunk)
        jwt = _as_text(resp.get(8))
        if not (isinstance(jwt, str) and jwt.startswith("eyJ")):
            m = re.search(rb"eyJ[A-Za-z0-9_\-.=]+", chunk)
            jwt = m.group().decode() if m else ""
            if jwt.count(".") == 2:
                h, p, s = jwt.split(".")
                try:
                    alg = json.loads(base64.urlsafe_b64decode(
                        h + "==")).get("alg", "")
                except Exception:
                    alg = ""
                # HS256 signature exactly 43 base64url chars hota hai
                if alg.upper().startswith("HS") and len(s) > 43:
                    jwt = f"{h}.{p}.{s[:43]}"
        if not (jwt.count(".") == 2 and len(jwt) > 100):
            continue
        key, iv = _as_key16(resp.get(22)), _as_key16(resp.get(23))
        if not key or not iv:
            continue
        pl = _jwt_payload(jwt)
        acc = to_int(pl.get("account_id"), 0) or to_int(resp.get(1), 0)
        if not acc:
            continue
        kts = to_int(resp.get(21), 0) or int(time.time())
        return jwt, key, iv, acc, kts, _as_text(resp.get(10))
    raise RuntimeError("MajorLogin: JWT/session-key nahi mila response me")


def _major_login(open_id, at, region=REGION, lang="en", uid=None, proxy=None,
                 client_ip=None):
    """MajorLogin with the real client's field set, headers and host."""
    reg = _canonical_login_region(region)
    login_reg = _login_region_key(reg)
    login_lang = _lang_for(login_reg) if login_reg != reg else (lang or "en")
    if client_ip is None:
        client_ip = pick_client_ip(
            login_reg, seed=(f"{uid}|{reg}" if uid is not None else None))
    fields = build_login_fields(open_id, at, login_reg, login_lang,
                                uid=uid, client_ip=client_ip)
    url = region_server(reg).rstrip("/") + "/MajorLogin"
    hdrs = _headers(reg, None, "application/x-www-form-urlencoded",
                    uid=uid, client_ip=client_ip)
    saw_500 = False
    saw_short = False
    try:
        r = _post_with_rotation(url, _serialize(fields), hdrs,
                                proxy=proxy, timeout=30)
    except Exception as e:
        raise RuntimeError(f"MajorLogin {url}: {e}")
    if r.status_code != 200:
        if r.status_code == 500:
            saw_500 = True
        last = f"MajorLogin HTTP {r.status_code}: {(r.text or '')[:120]}"
    else:
        try:
            return _extract_major(r.content)
        except Exception as e:
            if len(r.content or b'') < 200:
                # 200 with a tiny opaque body = session/state error, not a ban
                saw_short = True
            last = f"MajorLogin parse ({url}): {e}"
    if saw_short and not saw_500:
        raise RuntimeError("MajorLogin TRANSIENT session-active "
                           "(short 200 body, not a ban)")
    if saw_500:
        raise RuntimeError("MajorLogin TRANSIENT server block "
                           "(HTTP 500, not a ban)")
    raise RuntimeError(last or "MajorLogin failed")


def _get_login_data(jwt, open_id, at, region=REGION, lang="en", uid=None,
                    proxy=None, client_ip=None, expected_acc=None,
                    client_base=None):
    """GetLoginData with the real client's body/headers + profile checks."""
    reg = _canonical_login_region(region)
    login_reg = _login_region_key(reg)
    login_lang = _lang_for(login_reg) if login_reg != reg else (lang or "en")
    if client_ip is None:
        client_ip = pick_client_ip(
            login_reg, seed=(f"{uid}|{reg}" if uid is not None else None))
    fields = build_login_fields_getlogin(open_id, jwt, login_reg, login_lang,
                                         uid=uid, client_ip=client_ip)
    cbase = (client_base or region_client(login_reg)).rstrip("/")
    url = cbase + "/GetLoginData"
    hdrs = _getlogin_headers(jwt, reg, uid=uid, client_ip=client_ip,
                            client_base=cbase)
    r = _post_with_rotation(url, _serialize(fields), hdrs, proxy=proxy, timeout=20)
    if r.status_code != 200:
        raise RuntimeError(f"GetLoginData HTTP {r.status_code}: "
                           f"{(r.text or '')[:120]}")
    raw = r.content
    # Payload header size varies per response, so parse both candidate
    # offsets. Field 14 = match/TCP server (preferred), 16 = may be a URL
    # like "https://bdevent.ggpolarbear.com/", 32 = lobby fallback. Only a
    # real ip:port is ever accepted.
    parsed = []
    for off in (64, 0):
        if len(raw) <= off:
            continue
        try:
            resp = pb_parse(raw[off:])
        except Exception:
            continue
        if isinstance(resp, dict) and resp:
            parsed.append(resp)
    winner = None
    online = ""
    for _fn in (14, 16, 32):
        for _resp in parsed:
            _a = _as_text(_resp.get(_fn))
            for _m in _IP_PORT_STR_RE.finditer(_a or ""):
                if _valid_ip_port(_m.group(1), _m.group(2)):
                    online = _m.group(0)
                    winner = _resp
                    break
            if online:
                break
        if online:
            break
    if online:
        if expected_acc is not None:
            got_acc = to_int(winner.get(1), 0)
            if got_acc and str(got_acc) != str(expected_acc):
                raise RuntimeError(
                    f"GetLoginData account mismatch: got {got_acc}, "
                    f"expected {expected_acc}")
        region_out = norm_region(_as_text(winner.get(3)) or reg)
        nickname = _as_text(winner.get(4))
        return {"online": online, "region": region_out,
                "nickname": nickname, "addrs": [online]}
    # last-ditch: ip:port response bytes me hi dhoond lo
    m = _IP_PORT_RE.search(raw)
    if m and _valid_ip_port(m.group(1).decode(), m.group(2).decode()):
        return {"online": m.group().decode(), "region": reg,
                "nickname": "", "addrs": []}
    raise RuntimeError("GetLoginData: online_ip_port nahi mila response me")


def _ping(region, proxy=None):
    """Real-client keepalive: POST /Ping with AES(empty) body (capture
    ciphertext 8e8f8d11... matches BODY_KEYS[1])."""
    try:
        body = aes_enc(b"", _MAJOR_BODY_KEY[0], _MAJOR_BODY_KEY[1])
        h = _headers(region, None)
        h["Content-Length"] = str(len(body))
        requests.post(region_server(region) + "/Ping", headers=h, data=body,
                      proxies=_proxies(proxy), timeout=8, verify=False)
    except Exception:
        pass


# ── region auto-detect ────────────────────────────────────────────────
# Agar accounts.json me region galat/missing ho, MajorLogin version error
# deta hai (BR_USING_VERSION_NOT_ALLOW). Tab doosre regions try karke sahi
# region khud detect kar lete hain; per-uid hint process ke andar cache hota
# hai taaki agli baar pehla attempt hi sahi ho.
_REGION_HINTS = {}
_REGION_HINT_LOCK = threading.Lock()
_AUTO_REGION_ORDER = ("IND", "BD", "US", "BR", "ID", "PK", "TH", "VN",
                      "SG", "TW", "ME", "RU", "EUROPE")
_AUTO_REGION_MAX_TRIES = 8


def _region_candidates(declared, uid=None):
    hint = None
    if uid is not None:
        with _REGION_HINT_LOCK:
            hint = _REGION_HINTS.get(str(uid))
    order = []
    for r in (hint, declared) + _AUTO_REGION_ORDER:
        if not r:
            continue
        try:
            rr = norm_region(r)
        except Exception:
            rr = str(r).strip().upper()
        if rr and rr not in order:
            order.append(rr)
    return order[:_AUTO_REGION_MAX_TRIES]


def _set_region_hint(uid, region):
    if uid is None or not region:
        return
    with _REGION_HINT_LOCK:
        _REGION_HINTS[str(uid)] = str(region).upper()


def _region_retryable(exc):
    s = str(exc).upper()
    return any(k in s for k in ("USING_VERSION_NOT_ALLOW", "VERSION_NOT_ALLOW",
                               "REGION_NOT_ALLOW", "REGION_LOCK",
                               "LOCK_MISMATCH"))


_GRANT_WARN = {}


def login(uid, pwd, region=None, proxy=None):
    """Proxy failsafe wrapper: proxy se login fail ho toh ek baar direct
    (bina proxy) try hota hai. Instabox/VPS par proxy port block ho toh
    bot band nahi hota — direct mode me chalta rehta hai."""
    try:
        return _login_once(uid, pwd, region, proxy)
    except Exception as e:
        if proxy and _proxy_error(e):
            note_proxy_failure(proxy)
            warn(f"proxy fail -> direct retry: {str(e)[:110]}")
            return _login_once(uid, pwd, region, None)
        raise


def _login_once(uid, pwd, region=None, proxy=None):
    """uid/password → token:grant → MajorLogin → GetLoginData.

    Region auto-detect: declared region pehle, fail hone par baaki regions
    try hote hain; jo kaam kare wahi use hota hai.

    Return shape same hai purane login jaisa: jwt, key, iv, acc_id, kts,
    host, port, region, nickname (+ open_id/access_token extras).
    """
    reg = norm_region(region or REGION)
    login_reg = _login_region_key(reg)
    client_ip = pick_client_ip(login_reg, seed=f"{uid}|{reg}")

    # 1) guest token:grant — naya wala, warna purana OAuth fallback
    try:
        oid, at, _dev = grant(uid, pwd, region=reg, proxy=proxy)
    except Exception as e1:
        try:
            oid, at = _oauth(uid, pwd, proxy=proxy)
            # 429 spam mat karo — per UID 5 minute me ek hi line
            _now = time.time()
            _last = _GRANT_WARN.get(str(uid), 0.0)
            if _now - _last > 300.0:
                _GRANT_WARN[str(uid)] = _now
                warn(f"token:grant 429 → OAuth fallback se login hua ({str(e1)[:80]})")
        except Exception as e2:
            raise RuntimeError(f"{e2} | grant: {e1}")

    # 2) MajorLogin (session key/iv + account_id) with region auto-detect
    jwt = key = iv = acc = kts = client_base = None
    last_err = None
    used_reg = reg
    used_ip = client_ip
    for cand in _region_candidates(reg, uid=uid):
        cand_ip = client_ip
        if cand != reg:
            cand_ip = pick_client_ip(_login_region_key(cand),
                                     seed=f"{uid}|{cand}")
        try:
            jwt, key, iv, acc, kts, client_base = _major_login(
                oid, at, cand, uid=uid, proxy=proxy, client_ip=cand_ip)
        except Exception as e:
            last_err = e
            if _region_retryable(e):
                continue
            raise
        used_reg, used_ip = cand, cand_ip
        break
    if jwt is None:
        raise last_err or RuntimeError("MajorLogin failed")
    _ping(used_reg, proxy)

    # 3) GetLoginData — TCP target (online ip:port) + region/nickname
    gld = _get_login_data(jwt, oid, at, used_reg, uid=uid, proxy=proxy,
                          client_ip=used_ip, expected_acc=acc,
                          client_base=client_base)
    _ping(used_reg, proxy)
    _set_region_hint(uid, gld["region"])
    host, _, port = gld["online"].rpartition(":")
    try:
        port_i = int(port)
    except ValueError:
        raise RuntimeError(f"GetLoginData: online addr galat hai "
                           f"{gld['online']!r}")
    return {"jwt": jwt, "key": key, "iv": iv, "acc_id": acc, "kts": kts,
            "host": host, "port": port_i,
            "region": gld["region"], "nickname": gld["nickname"],
            "open_id": oid, "access_token": at}


_RE_CLAN_CODE = re.compile(r"BR_[A-Z0-9_]{3,}")


def _clan_error_code(raw):
    """Garena ke clan error codes (BR_CLAN_*) raw response se nikaalo."""
    try:
        txt = (raw.decode("latin-1", "ignore")
               if isinstance(raw, (bytes, bytearray)) else str(raw or ""))
    except Exception:
        txt = ""
    m = _RE_CLAN_CODE.search(txt)
    return m.group(0) if m else ""


def _proto_scan(buf, depth=0, varints=None, strings=None):
    """Protobuf ko recursively padho → (varints set, printable strings list)."""
    if varints is None:
        varints = set()
    if strings is None:
        strings = []
    try:
        d = _parse(buf, 0)
    except Exception:
        return varints, strings
    if not isinstance(d, dict):
        return varints, strings
    for _k, _v in d.items():
        vals = _v if isinstance(_v, list) else [_v]
        for item in vals:
            if isinstance(item, (bytes, bytearray)):
                try:
                    txt = bytes(item).decode("ascii")
                    if len(txt) >= 3 and txt.isprintable():
                        strings.append(txt)
                except Exception:
                    pass
                if depth < 4:
                    _proto_scan(bytes(item), depth + 1, varints, strings)
            elif isinstance(item, int):
                varints.add(item)
    return varints, strings


_RESP_OFFSETS = (0, 4, 8, 12, 16, 20, 24, 28, 32, 40, 48, 64, 96, 128)


def _raw_has_int(raw, value):
    """Raw response me value (clan id / uid) kisi bhi encoding me hai kya.

    Protobuf field ka offset/encoding badalta rehta hai, isliye seedha bytes
    me dhoondte hain: ASCII digits, varint, aur little-endian fixed64.
    """
    if not raw:
        return False
    try:
        v = int(str(value).strip())
    except Exception:
        return False
    if v <= 0:
        return False
    try:
        if str(v).encode() in raw:
            return True
    except Exception:
        pass
    try:
        if _wv(v) in raw:
            return True
    except Exception:
        pass
    try:
        import struct as _struct
        if _struct.pack("<Q", v) in raw:
            return True
        if _struct.pack("<Q", v) in raw:
            return True
    except Exception:
        pass
    try:
        if _struct.pack(">Q", v) in raw:
            return True
    except Exception:
        pass
    return False


def _best_scan(raw):
    """Client-base response scan — header offset har response me alag hota hai.

    `_get_login_data` bhi (64, 0) offsets try karta hai; hum yahan zyada
    candidates try karke sabse zyada fields wala parse chunte hain.
    """
    best = (0, set(), [])
    if not raw:
        return best[1], best[2]
    for off in _RESP_OFFSETS:
        if len(raw) <= off + 2:
            continue
        try:
            d = _parse(raw[off:], 0)
        except Exception:
            continue
        if not isinstance(d, dict) or not d:
            continue
        varints, strings = _proto_scan(raw[off:], 0)
        score = len(d) + len(strings)
        if score > best[0]:
            best = (score, varints, strings)
    return best[1], best[2]


def _clan_base(region, client_base=None):
    login_reg = _login_region_key(_canonical_login_region(region))
    return (client_base or region_client(login_reg)).rstrip("/")


def request_join_clan(jwt, clan_id, region=REGION, uid=None, client_ip=None,
                      client_base=None, proxy=None, timeout=15, app_type=0):
    """POST /RequestJoinClan — asli FF schema (APK dump):

        CSJoinClanReq {
            uint64 clan_id = 1;      // numeric guild/clan id
            ApplicationType type = 2; // 0 = normal application
        }

    `clan_id` **numeric** hona chahiye (guild UID hi clan id hai). Pehle hum
    yahan string bhej rahe the — isi liye server request reject kar deta tha
    aur bots guild me join nahi hote the.

    Return: (http_status, BR_CLAN_* error code ya "", body length)
      * 200 + khaali body = application register ho gayi (leader approval pending)
      * BR_CLAN_SAME_CLAN_REQUEST = pehle se isi clan me request pending
      * BR_CLAN_TOO_MANY_UNDEALT_REQUESTS = ek hi waqt me ek request allowed
      * BR_CLAN_NOT_EXIST = galat clan id
    """
    try:
        cid = int(str(clan_id).strip())
    except Exception:
        raise ValueError(f"clan_id numeric hona chahiye (guild UID): {clan_id!r}")
    reg = _canonical_login_region(region)
    cbase = _clan_base(reg, client_base)
    fields = {1: cid}
    if int(app_type or 0):
        fields[2] = int(app_type)
    proto = _serialize(fields)
    hdrs = _getlogin_headers(jwt, reg, uid=uid, client_ip=client_ip,
                             client_base=cbase)
    r = _post_with_rotation(cbase + "/RequestJoinClan", proto, hdrs,
                            proxy=proxy, timeout=timeout)
    raw = r.content or b""
    return r.status_code, _clan_error_code(raw), len(raw)


def search_clan_id(jwt, name, region=REGION, uid=None, client_base=None,
                   proxy=None, timeout=15):
    """POST /FuzzySearchClanByName — naam se numeric clan id nikalo."""
    reg = _canonical_login_region(region)
    cbase = _clan_base(reg, client_base)
    proto = _serialize({1: str(name or "").strip()})
    hdrs = _getlogin_headers(jwt, reg, uid=uid, client_base=cbase)
    r = _post_with_rotation(cbase + "/FuzzySearchClanByName", proto, hdrs,
                            proxy=proxy, timeout=timeout)
    if r.status_code != 200:
        return 0, f"HTTP {r.status_code}"
    varints, _strings = _proto_scan(r.content or b"")
    cands = sorted(v for v in varints if 100000 <= v <= 10 ** 12)
    return (cands[0] if cands else 0), "search"


def clan_member_check(jwt, player_uid, clan_id, region=REGION,
                      client_base=None, proxy=None, timeout=15, clan_name=""):
    """Profile se verify: player us clan me hai ya nahi.

    Do source: apna profile (`GetPlayerPersonalShow` → clanbasicinfo) aur
    `GetClanMembers` (member list me apni uid). Response ka offset/encoding
    fix nahi hota, isliye raw bytes me clan id / uid / clan-name dhoondte hain.
    """
    reg = _canonical_login_region(region)
    cbase = _clan_base(reg, client_base)
    try:
        puid = int(str(player_uid).strip())
        cid = int(str(clan_id).strip())
    except Exception:
        return False, "uid/clan id numeric nahi"
    hdrs = _getlogin_headers(jwt, reg, uid=str(player_uid), client_base=cbase)
    diag = []
    name_b = (str(clan_name).strip().encode("utf-8")
              if str(clan_name or "").strip() else b"")

    # 1) apna profile
    try:
        r = _post_with_rotation(cbase + "/GetPlayerPersonalShow",
                               _serialize({1: puid}), hdrs,
                               proxy=proxy, timeout=timeout)
        body = r.content or b""
        diag.append(f"profile HTTP {r.status_code} {len(body)}B")
        if r.status_code == 200:
            if _raw_has_int(body, cid):
                return True, "profile clan id"
            if name_b and name_b in body:
                return True, f"profile clan name {clan_name}"
    except Exception as exc:
        diag.append(f"profile err {str(exc)[:24]}")

    # 2) clan members list — apni uid member list me
    try:
        r2 = _post_with_rotation(cbase + "/GetClanMembers",
                                _serialize({1: cid}), hdrs,
                                proxy=proxy, timeout=timeout)
        body2 = r2.content or b""
        diag.append(f"members HTTP {r2.status_code} {len(body2)}B")
        if r2.status_code == 200 and _raw_has_int(body2, puid):
            return True, "clan members list"
    except Exception as exc:
        diag.append(f"members err {str(exc)[:24]}")

    return False, ("not in clan · " + " · ".join(diag)) if diag else "not in clan"


def clan_info_name(jwt, clan_id, region=REGION, uid=None, client_base=None,
                   proxy=None, timeout=15):
    """Clan ka naam nikalo (/GetClanInfoByClanID) — cards par dikhane ke liye."""
    reg = _canonical_login_region(region)
    cbase = _clan_base(reg, client_base)
    try:
        cid = int(str(clan_id).strip())
    except Exception:
        return ""
    hdrs = _getlogin_headers(jwt, reg, uid=uid, client_base=cbase)
    try:
        r = _post_with_rotation(cbase + "/GetClanInfoByClanID", _serialize({1: cid}),
                               hdrs, proxy=proxy, timeout=timeout)
        if r.status_code != 200:
            return ""
        _v, strings = _best_scan(r.content or b"")
    except Exception:
        return ""
    for txt in strings:
        t = txt.strip()
        if 2 <= len(t) <= 24 and not t.isdigit() and not t.upper().startswith("BR_"):
            return t
    return ""


def join_clan(uid, pwd, clan_id, region=None, proxy=None, verify=True,
              token=None, acc_id=None, send_request=True, clan_name=""):
    """Poora guild join step: (login) → RequestJoinClan → membership check.

    `token` diya ho to login skip (generation ke turant baad wahi JWT use hota
    hai, taaki 429 na lage). Return dict:
      {uid, state: joined|requested|failed, code, reason, nickname, acc_id}
    """
    out = {"uid": str(uid), "state": "failed", "code": 0, "reason": "",
           "nickname": "", "acc_id": str(acc_id or "")}
    jwt = str(token or "")
    reg = region
    if not jwt:
        try:
            s = login(uid, pwd, region, proxy)
        except Exception as exc:
            em = str(exc)
            low = em.lower()
            if "429" in em or "too many" in low:
                out["reason"] = "rate limited (HTTP 429) · retry in a few minutes"
            elif ("ssl" in low or "connection" in low or "timeout" in low
                  or "proxy" in low):
                out["reason"] = "network block (connection/TLS) · proxy ya net check karo"
            elif "majorlogin" in low:
                out["reason"] = "login rejected (MajorLogin) · ID/password ya region galat"
            else:
                out["reason"] = f"login: {em[:60]}"
            return out
        if not s:
            out["reason"] = "login failed"
            return out
        jwt = s["jwt"]
        reg = s.get("region") or region
        out["nickname"] = s.get("nickname") or ""
        out["acc_id"] = str(s.get("acc_id") or "")
    try:
        cid = int(str(clan_id).strip())
    except Exception:
        out["reason"] = f"guild UID numeric nahi: {clan_id!r}"
        return out
    code, reason, blen = 0, "", 0
    if send_request:
        try:
            code, reason, blen = request_join_clan(jwt, cid, region=reg or REGION,
                                                   uid=str(uid), proxy=proxy)
        except Exception as exc:
            out["reason"] = f"request: {str(exc)[:70]}"
            return out
    out["code"], out["reason"] = code, reason
    if not send_request:
        out["state"] = "verify"
    elif code == 200:
        out["state"] = "requested"
    elif reason in ("BR_CLAN_ALREADY_IN_OTHER_CLAN", "BR_CLAN_ALREADY_IN_CLAN",
                    "BR_CLAN_SAME_CLAN_REQUEST"):
        # Account pehle se kisi clan me hai (ya request pending) — membership
        # check decide karega joined hai ya nahi.
        out["state"] = "requested"
    if code == 404 or reason == "BR_CLAN_NOT_EXIST":
        try:
            found, _why = search_clan_id(jwt, clan_id, region=reg or REGION,
                                        uid=str(uid), proxy=proxy)
            if found and found != cid:
                out["resolved_clan_id"] = found
                code2, reason2, _b = request_join_clan(
                    jwt, found, region=reg or REGION, uid=str(uid), proxy=proxy)
                if code2 == 200:
                    out.update({"state": "requested", "code": 200,
                                "reason": f"search→{found}"})
                    cid = found
        except Exception:
            pass
    out["_jwt"] = jwt
    out["region"] = reg or REGION
    if verify:
        try:
            member, why = clan_member_check(jwt, uid, cid,
                                            region=reg or REGION, proxy=proxy,
                                            clan_name=clan_name)
            if member:
                out["state"] = "joined"
                out["reason"] = why
        except Exception:
            pass
    return out


def _workshop_headers(jwt):
    return {
        "Host": GETLOGIN_HOST,
        "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 13; A063 Build/TKQ1.221220.001)",
        "Accept": "*/*", "X-GA-SV": str(int(time.time())),
        "Authorization": f"Bearer {jwt}", "X-GA": "v1 1",
        "ReleaseVersion": RELEASE_VERSION,
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": UNITY_VERSION,
        "Accept-Encoding": "gzip",
    }


_WORKSHOP_AUTHOR_CACHE = {"ts": 0.0, "map": {}}


def _workshop_post(jwt, path, fields):
    """Workshop HTTP body BODY_KEYS tho encrypt avutundi (aes_enc kaadu) -
    thappu key tho Garena 500 istundi. 500 vasthe _post_with_rotation
    taruvata key try chestundi."""
    return _post_with_rotation(
        f"https://{GETLOGIN_HOST}/{path}",
        _serialize(fields), _workshop_headers(jwt), timeout=30)


def _workshop_author_lookup(jwt, map36):
    """Latest/Recommendation lists scan karke map36 -> author_id (entry f2) nikalo.
    Lists cached rehte hain (10 min) taaki har like par heavy calls na hon."""
    now = time.time()
    cache = _WORKSHOP_AUTHOR_CACHE
    if now - cache["ts"] > 600 or not cache["map"]:
        found = {}
        for path in ("GetWorkshopLatestInfo", "GetWorkshopRecommendationInfo"):
            try:
                r = _workshop_post(jwt, path, {})
                if r.status_code != 200:
                    continue
                root = parse_proto(r.content)
                entries = root.get(1)
                if isinstance(entries, dict):
                    entries = [entries]
                for e in entries or []:
                    if not isinstance(e, dict):
                        continue
                    ent = e.get(1) if isinstance(e.get(1), dict) else e
                    if isinstance(ent, dict) and ent.get(56) and ent.get(2):
                        found[str(ent[56])] = int(ent[2])
            except Exception:
                continue
        if found:
            cache["map"] = found
            cache["ts"] = now
    return cache["map"].get(str(map36))


def _workshop_search(jwt, code6):
    """SearchWorkshopCode se asal workshop code (6-char) ki entry nikalo.
    Entry fields (live-verified): f44=code, f53+... , f56=map36, f2=numeric author id."""
    try:
        r = _workshop_post(jwt, "SearchWorkshopCode", {1: str(code6)})
        if r.status_code != 200:
            return None
        root = parse_proto(r.content)
        entries = root.get(2)
        if isinstance(entries, dict):
            entries = [entries]
        for e in entries or []:
            if isinstance(e, dict):
                ent = e.get(1) if isinstance(e.get(1), dict) else e
                if isinstance(ent, dict) and ent.get(56):
                    return ent
    except Exception:
        pass
    return None


# ═══════════════════════════════════════════════════════════════════════
#  PROFILE LIKE  (Like Bots section)
# ═══════════════════════════════════════════════════════════════════════
# Free Fire profile like client API par jaata hai (wahi host jahan
# RequestJoinClan jaata hai). Body protobuf: {1: target_uid}. Endpoint ke
# naam version ke saath badalte hain, is liye 3 candidate try hote hain aur
# jo 200 deta hai wahi lock ho jata hai.
LIKE_ENDPOINTS = ("/LikeProfile", "/LikePlayerProfile", "/SendProfileLike")


def like_profile(jwt, target_uid, region=REGION, uid=None, proxy=None,
                 timeout=15, client_base=None, endpoints=None, app_type=0):
    """Target ke profile par ek like bhejo.

    Return: {"ok": bool, "http": int, "endpoint": str, "body": str,
             "fields": [...], "note": str}
    """
    out = {"ok": False, "http": 0, "endpoint": "", "body": "",
           "fields": [], "note": ""}
    try:
        tuid = int(str(target_uid).strip())
    except Exception:
        out["note"] = "target UID numeric nahi hai"
        return out
    if not jwt:
        out["note"] = "JWT nahi mila"
        return out
    reg = _canonical_login_region(region)
    cbase = _clan_base(reg, client_base)
    hdrs = _getlogin_headers(jwt, reg, uid=str(uid or ""), client_base=cbase)
    # Asli schema: CSLikeProfileReq { uint64 target_id = 1;
    #                                string target_region = 2; }
    reg_s = str(reg or REGION or "IND").upper()
    bodies = [("f1+f2region", {1: tuid, 2: reg_s}), ("f1only", {1: tuid})]
    last = ""
    for ep in (endpoints or LIKE_ENDPOINTS):
        for tag, fields in bodies:
            try:
                r = _post_with_rotation(cbase + ep, _serialize(fields), hdrs,
                                        proxy=proxy, timeout=timeout)
            except Exception as exc:
                last = f"{ep} {tag} · {str(exc)[:40]}"
                continue
            out["http"] = int(getattr(r, "status_code", 0) or 0)
            out["endpoint"] = ep
            out["body"] = tag
            try:
                out["fields"] = sorted(parse_proto(r.content or b"").keys())
            except Exception:
                out["fields"] = []
            if out["http"] == 200:
                out["ok"] = True
                out["note"] = "like sent"
                return out
            last = f"{ep} {tag} HTTP {out['http']}"
            if out["http"] in (401, 403):
                out["note"] = "JWT reject (expired/invalid)"
                return out
    out["note"] = last or "koi endpoint kaam nahi kiya"
    return out


def profile_int_map(jwt, target_uid, region=REGION, uid=None, proxy=None,
                    timeout=15, client_base=None):
    """GetPlayerPersonalShow se saare integer fields ka flat map.

    Like-count ka exact field number version ke saath badalta hai, is liye
    hum poora map nikaal ke like se pehle/baad diff karte hain — jis field
    ki value badhe wahi likes counter hai (self-discovery, koi guess nahi).
    """
    try:
        tuid = int(str(target_uid).strip())
    except Exception:
        return {}
    reg = _canonical_login_region(region)
    cbase = _clan_base(reg, client_base)
    hdrs = _getlogin_headers(jwt, reg, uid=str(uid or ""), client_base=cbase)
    try:
        r = _post_with_rotation(cbase + "/GetPlayerPersonalShow",
                                _serialize({1: tuid}), hdrs,
                                proxy=proxy, timeout=timeout)
    except Exception:
        return {}
    if getattr(r, "status_code", 0) != 200:
        return {}
    flat = {}

    def walk(node, path):
        if isinstance(node, dict):
            for k in node:
                walk(node[k], path + [str(k)])
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, path + [str(i)])
        elif isinstance(node, int) and not isinstance(node, bool):
            flat[".".join(path)] = int(node)

    try:
        walk(parse_proto(r.content or b""), [])
    except Exception:
        return {}
    return flat


def profile_likes(jwt, target_uid, region=REGION, uid=None, proxy=None,
                  timeout=15, client_base=None):
    """Target profile ka asli likes counter (basicinfo.liked = field 21).

    Asli schema: PlayerPersonalShow { 1: basicinfo{ 21: liked } ... }
    — likes ki asli ginti yahi hoti hai, is se hum like verify karte hain.
    """
    try:
        tuid = int(str(target_uid).strip())
    except Exception:
        return None
    reg = _canonical_login_region(region)
    cbase = _clan_base(reg, client_base)
    hdrs = _getlogin_headers(jwt, reg, uid=str(uid or ""), client_base=cbase)
    try:
        r = _post_with_rotation(cbase + "/GetPlayerPersonalShow",
                                _serialize({1: tuid}), hdrs,
                                proxy=proxy, timeout=timeout)
    except Exception:
        return None
    if getattr(r, "status_code", 0) != 200:
        return None
    try:
        tree = parse_proto(r.content or b"")
    except Exception:
        return None
    basic = tree.get(1)
    if isinstance(basic, list):
        basic = basic[0] if basic else None
    if isinstance(basic, (bytes, bytearray)):
        try:
            basic = parse_proto(bytes(basic))
        except Exception:
            basic = None
    if not isinstance(basic, dict):
        return None
    v = basic.get(21)
    if isinstance(v, list):
        v = v[0] if v else None
    try:
        return int(v)
    except Exception:
        return None


def get_liked_record(jwt, region=REGION, uid=None, proxy=None, timeout=15,
                     client_base=None):
    """Bot ne kise like kiya — `/GetLikedRecord` (verified proof)."""
    reg = _canonical_login_region(region)
    cbase = _clan_base(reg, client_base)
    hdrs = _getlogin_headers(jwt, reg, uid=str(uid or ""), client_base=cbase)
    try:
        r = _post_with_rotation(cbase + "/GetLikedRecord", _serialize({}),
                                hdrs, proxy=proxy, timeout=timeout)
    except Exception:
        return []
    if getattr(r, "status_code", 0) != 200:
        return []
    try:
        tree = parse_proto(r.content or b"")
    except Exception:
        return []
    out = []

    def walk(node):
        if isinstance(node, dict):
            for k in node:
                walk(node[k])
        elif isinstance(node, list):
            for v in node:
                walk(v)
        elif isinstance(node, int) and not isinstance(node, bool):
            if node > 10000:
                out.append(int(node))

    walk(tree)
    return out


def send_workshop_like(jwt, workshop_code, proxy=None, timeout=30):
    """POST https://client.ind.freefiremobile.com/SendWorkshopLike

    Working payload (live-tested 2026-12-24 HTTP 200): {1: bare36 map-id}
    only. field 2 (author id) bhejne par server 500 deta hai.
    - 6-char code aaye to SearchWorkshopCode se map36 nikalta hai.
    - Match khatam hone ke turant baad bhejna zaroori hai (late = HTTP 500).
    """
    code = str(workshop_code or "").strip()
    if not code:
        raise RuntimeError("workshop code empty hai")
    bare = code.lstrip("#").strip()
    if bare.upper().startswith("FREEFIRE"):
        bare = bare[8:].strip()
    bare = bare.split("/")[0].strip()
    if len(bare) == 6:
        ent = _workshop_search(jwt, bare)
        if ent and ent.get(56):
            bare = str(ent[56])
    fields = {1: bare}
    # Keys ek-ek karke try karo jab tak 200 na mile (401/500 par agla key).
    # Spacing aur proxy rotation caller (app gate) deta hai.
    proto = _serialize(fields)
    r = None
    for key_idx in range(len(BODY_KEYS)):
        r = requests.post(
            f"https://{GETLOGIN_HOST}/SendWorkshopLike",
            headers=_workshop_headers(jwt), data=encrypt_body(proto, key_idx),
            proxies=_proxies(proxy), timeout=timeout, verify=False)
        if r.status_code == 200:
            break
    if r is None or r.status_code != 200:
        import re as _re
        _hits = [h.decode() for h in _re.findall(rb"[\x20-\x7e]{6,}", r.content or b"")]
        _extra = (" · server: " + " | ".join(_hits[:3])) if _hits else ""
        raise RuntimeError(f"SendWorkshopLike HTTP {r.status_code} fields={sorted(fields.keys())}{_extra} (len={len(r.content)})")
    return {"status": r.status_code, "fields": sorted(parse_proto(r.content).keys())}


# ═══════════════════════════════════════════════════════════════════════
#  TCP framing
# ═══════════════════════════════════════════════════════════════════════
class FrameReader:
    def __init__(self, r):
        self.r = r; self.buf = b""
    async def _fill(self, n, t):
        if len(self.buf) >= n: return True
        end = time.time() + t
        while len(self.buf) < n:
            rem = end - time.time()
            if rem <= 0: return False
            try:
                ch = await asyncio.wait_for(self.r.read(65536), timeout=rem)
            except asyncio.TimeoutError:
                return False
            if not ch: return False
            self.buf += ch
        return True
    async def next_frame(self, timeout=1.5):
        if not await self._fill(5, timeout): return None
        op = self.buf[:2]
        ln = int.from_bytes(self.buf[2:5], "big")
        if ln <= 0 or ln > 200000:
            self.buf = self.buf[1:]; return None
        if not await self._fill(5 + ln, timeout): return None
        p = self.buf[5:5+ln]; self.buf = self.buf[5+ln:]
        return op, p

def region_byte(region):
    r = str(region).upper()
    return 0x19 if r == "BD" else 0x14 if r == "IND" else 0x15

def tcp_frame(opcode_hex, plain, key, iv):
    enc = aes_enc(plain, key, iv)
    return bytes.fromhex(opcode_hex) + len(enc).to_bytes(4, "big") + enc

# ═══════════════════════════════════════════════════════════════════════
#  REAL BR MATCHMAKING (search) packet  —  Craftland se alag
# ═══════════════════════════════════════════════════════════════════════
# Captured `MainTeam.StartMatch` search request jo ek live BR bot-farm me
# har match me use hota hai. Structure (decode kiya hua):
#   field 1            = 1        -> match type = BATTLE ROYALE (Craftland
#                                    ticket me ye 51 hota hai = custom room,
#                                    isi liye bots Creative/Craftland me
#                                    land kar rahe the)
#   field 2 (main)     = 1: map_id, 2: mode_id, 7: region_list
#                        (repeated {1: region, 2: code, 3: "EUROPE"}),
#                        12: client_version {8: remote_version, ...}
# Runtime par sirf region + client version patch hote hain (jaise real
# client karta hai), phir AES + "search" framing me bheja jaata hai.
BR_SEARCH_HEX = (
    "080112800a0a010110013a110a044944433110aa011a064555524f50453a100a044944433210311a064555524f504540"
    "014a0801090a0b1219202758016291090a80013038384638324246303241393637363730323031303130303030303030"
    "303030303031363030303130303135303030323232463937454545304630303030303034363736323531343030303030"
    "303030303030303030303030303030303030303030303030303030303030303030666630303030303030306361636661"
    "31366410241afb02735d5e571400024a775d45414d1a041b1c001f11010449715f4243481a001e1d071c1703004b1a40"
    "66785c524570735c51486775421b5c5a4c07504042685a63610816054e19025e75196001477c015165406370195f5547"
    "404e4550640103020f1304064863754268676c755f65576e40467e5f0a417a4701026d675d6e73670b1108495a4c6a0b"
    "78470b740065645e525a057258425f584a447d4e6759440c11044e7c596d7f4b625f7d04055a47505c4e1d6b5b410744"
    "7d7201057d7f0f14084e430457674f7e517d72015172415d027473577c4d615f79535256780911030f4d5e027a797f61"
    "4165067806505d53777750475e75064257076500460817014e741e7e5078487e7a7c465e7669767153497064605a7376"
    "677773550d160148037e18675966787f4c42607a645f577e7b441b460776026b18685d0b110205490060020f70676175"
    "654674706671797f41067346677c4e06585e780f15074c57047b40517075415f6364027259674b5b0166407f73406004"
    "07770a22047a5d5c52300b3a0a167305067162727516134208312e3133302e3232480350015ae9040362625351363568"
    "6e556f4e36416456324b796f566c636f477776484f624e56526c4d727073504b4f436541776168484941767955564972"
    "73743752737149734a7a786b3247525268377a2f637664626d504f6a73552f79626d38547a4c69586d2f474351696d49"
    "4b53486833447955726f39515152756c34545350626d6d624b7949565937545671577059455372323646572f59624578"
    "507338514f706d317372785455736c30796a434144444d4f34616a654b615753366361496c554b4963797a494e396d52"
    "516f715277687939797257476d337a644345337a6a61436f492f5a585233656f65365a42647a64677654636b6b665733"
    "356e4d4c6a6a565072564b6433523172756174394e50514150724a5546627859696c4c5a3859707336654d5447666b66"
    "49793574666a526c314d4648706b51774c6373374439656378566c41636f374e664f6d2b30654756466c443474447870"
    "6771385533595973587645384842502f70666c767a737138316a32524f4d7857437556445442492f6847356254627731"
    "66456e4249725162762b636144775147696f74554e316d4c4b77734379456f4766706746614251457645672b736a764c"
    "4c78704743334c304a5344532f74526169504354553344374e6249306547516651622f5a466f4c36455630775a324d6f"
    "583932414c572f5049752f56634663584e70596b356f7966326151416a536971486a2f363276354843644f5255513035"
    "78754e6171795251625653704654303137655237675255636b4966366c6f447476342b514e4a4670766d747570777077"
    "74396a5a5974437a4b56743657726d6e36785837706658456251555434684f3758a201050803108703a2010508041081"
    "03a20105080510c001a20105081d10cc01a2010408161078a20105080e10af01a201020815"
)


def _ser_any(d):
    """Nested serializer (dict/list/int/str/bytes) — patch ke baad wapas bytes."""
    out = bytearray()
    for k in sorted(d.keys(), key=lambda x: int(x)):
        v = d[k]
        vals = v if isinstance(v, list) else [v]
        for item in vals:
            if isinstance(item, bool):
                out += _fv(k, 1 if item else 0)
            elif isinstance(item, int):
                out += _fv(k, item)
            elif isinstance(item, dict):
                out += _fb(k, _ser_any(item))
            elif isinstance(item, str):
                out += _fs(k, item)
            elif isinstance(item, (bytes, bytearray)):
                out += _fb(k, item)
    return bytes(out)


def br_search_payload(region=None, client_version=None, patch_region=True):
    """BR search packet (plain proto) — region + version patch ke saath.

    patch_region=False par region_list waise hi rehta hai (capture ke
    IDC1/IDC2 = India cluster). Kuch accounts par server region patch
    reject karta hai, is liye dono variant try hote hain.
    """
    raw = bytes.fromhex(BR_SEARCH_HEX)
    reg = str(region or REGION or "IND").upper()
    reg = "IND" if reg in ("IND", "INDIA") else reg
    ver = str(client_version or CLIENT_VERSION)
    try:
        tree = parse_proto(raw)
        main = tree.get(2)
        if isinstance(main, list):
            main = main[0]
        if not isinstance(main, dict):
            return raw
        # region_list -> har entry ka region (field 1)
        rl = main.get(7)
        rl = rl if isinstance(rl, list) else ([rl] if isinstance(rl, dict) else [])
        for ent in rl:
            if isinstance(ent, dict) and patch_region:
                ent[1] = reg
        # client_version -> remote_version (field 8)
        cv = main.get(12)
        cv = cv[0] if isinstance(cv, list) and cv else cv
        if isinstance(cv, dict):
            cv[8] = ver
        tree[2] = main
        out = _ser_any(tree)
        return out if len(out) > 100 else raw
    except Exception:
        return raw


def br_search_frame(payload, region, key, iv):
    """Search frame: 0x03 + region byte + 0x00 + 6 ASCII-hex length + AES."""
    enc = aes_enc(payload, key, iv)
    hx = format(len(enc), "x")
    hx = hx if len(hx) > 1 else "0" + hx
    prefix = bytes([0x03, region_byte(region), 0x00])
    return prefix + ("0" * (6 - len(hx)) + hx).encode() + enc

def tcp_auth_header_online(acc_id, region, kts, enc, *, first_byte=None):
    """OnLine/BR matchmaking AUTH header — working BR farm ka exact format.

    71 14 (IND) / 72 19 (BD) / 71 15 (baaki) + uid(8) + kts(4) +
    00000000 (4) + len(4) + AES(jwt)  ->  22-byte header.
    Craftland capture wala 26-byte header (extra kts+1 field) BR flow me
    session ko "room" mode me daal deta hai, is liye matchmaking me ye chahiye.
    """
    r = str(region).upper()
    b0 = (0x72 if r == "BD" else 0x71) if first_byte is None else int(first_byte) & 0xFF
    return (bytes([b0, region_byte(region)])
            + int(acc_id).to_bytes(8, "big")
            + int(kts).to_bytes(4, "big")
            + bytes(4)
            + len(enc).to_bytes(4, "big")
            + enc)


def tcp_auth_header(acc_id, region, kts, enc, *, first_byte=None, short=False):
    # Fresh CRAFTLAND: 39698 = 26B header (first byte varied 0x91/0x7a),
    # 39800 = 18B short header (0x8b/0x6d, no reserved/kts+1 fields).
    b0 = TCP_AUTH_FIRST_BYTE if first_byte is None else int(first_byte) & 0xFF
    kts = int(kts)
    acc_b = int(acc_id).to_bytes(8, "big")
    kts_b = kts.to_bytes(4, "big")
    ln_b = len(enc).to_bytes(4, "big")
    if short:
        return bytes([b0, region_byte(region)]) + acc_b + kts_b + ln_b + enc
    return (bytes([b0, region_byte(region)]) + acc_b + kts_b + bytes(4)
            + (kts + 1).to_bytes(4, "big") + ln_b + enc)

# ═══════════════════════════════════════════════════════════════════════
#  TCP heartbeat
# ═══════════════════════════════════════════════════════════════════════
async def tcp_heartbeat(writer, stop, s, interval=8.0):
    # Fresh CRAFTLAND: bare 2-byte 0214 every ~8.005s (not AES 0e14),
    # first keepalive ~8s after AUTH — wait first, then send.
    hb = b"\x02\x14"
    while not stop.is_set():
        try:
            jitter = interval + random.uniform(-TCP_HEARTBEAT_JITTER,
                                               TCP_HEARTBEAT_JITTER)
            await asyncio.wait_for(stop.wait(), timeout=max(0.5, jitter))
            return
        except asyncio.TimeoutError:
            pass
        try:
            if writer.is_closing(): return
            writer.write(hb); await writer.drain()
        except Exception:
            return