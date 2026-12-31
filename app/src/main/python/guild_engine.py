"""Guild Glory engine — group (squad) based real match farming.

Behaviour mirror of the reference app (Guild Glory Pro Max V4):

  * accounts are grouped into groups of 4 same-region accounts
    (2-4 per group, reference caps the selection at 40)
  * at most 4 groups live at once ("Capped launch to maximum 4 active squads")
  * >2 groups → "Warning: Running more than 2 squads may cause Honor Score issues"
  * modes: BR Ranked (BR_RANK) / BR Classic (BR_CLASSIC)
  * console lines use the reference console format (see logfmt.py):
        [21:43]  BOOT   Developer Rushi core online
        [21:43]  RUN    BR Ranked launched · 7 groups · Unlimited
        [21:44]  READY  All groups connected · 24/28 players online
        [21:44]  MATCH  Group 1 · Finished
  * every account logs in for real (OAuth guest + MajorLogin), optionally sends
    a real guild (clan) join request for the online Guild UID, then joins a real
    BR match, keeps the UDP session alive and reports in-game events
    (landed / ping / session end).

Glory model (`glory_boost` ON by default — "1000 Glory per 10 minutes"):
    boost OFF : 10 / match, +2 honour>=90, +1 per full 10 min (max 3)
    boost ON  : 1000 * (in-match seconds / 600)  + 100 honour>=90
"""

import asyncio
import json
import os
import time

import protocol
import app as bulk_app
import logfmt

# ── tunables ───────────────────────────────────────────────────────────
GLORY_PER_MATCH = 10
GLORY_HONOR_BONUS = 2
GLORY_TIME_BONUS_STEP = 600.0
GLORY_TIME_BONUS_MAX = 3

# Boost (reference "more Glory" upgrade): 1000 glory per 10 minutes in game.
GLORY_BOOST_PER_10MIN = 1000.0
GLORY_BOOST_HONOR_BONUS = 100
GLORY_BOOST_MIN_SECONDS = 60.0

HONOR_MIN = 90
MAX_SQUADS = 4
SQUAD_WARN_AT = 2
SQUAD_SIZE = 4
SQUAD_SIZE_MIN = 2
SELECT_CAP = 48
# Real matchmaking (BR search) ka response kitni der tak wait karna hai
# uske baad hi purana custom-room ticket fallback try hota hai.
SEARCH_WAIT = float(os.environ.get("BR_SEARCH_WAIT", "20") or 20)


MODES = ("BR_RANK", "BR_CLASSIC")

STATE = {
    "running": False,
    "phase": "idle",
    "mode": "BR_RANK",
    "mode_label": "BR Ranked",
    "guild_uid": "",
    "auto_join": True,
    "glory_boost": True,
    "squad_size": SQUAD_SIZE,
    "max_squads": MAX_SQUADS,
    "groups": 0,
    "active_squads": 0,
    "matches_started": 0,
    "matches_done": 0,
    "matches_failed": 0,
    "total_glory": 0,
    "avg_honour": 0,
    "round": 0,
    "rounds": 0,
    "live_matches": 0,
    "status_text": "idle",
    "started_at": 0.0,
    "stopped_at": 0.0,
    "error": "",
    "guild_requests": 0,
    "guild_failed": 0,
    "accounts": {},
    "squads": [],
}

_LOCK = None


def _lock():
    global _LOCK
    if _LOCK is None:
        import threading
        _LOCK = threading.RLock()
    return _LOCK


# ═══════════════════════════════════════════════════════════════════════
#  Group planning
# ═══════════════════════════════════════════════════════════════════════

def plan_squads(accounts, size=SQUAD_SIZE):
    """Same-region accounts → groups (reference: 2-4 same-region players)."""
    size = max(SQUAD_SIZE_MIN, min(int(size or SQUAD_SIZE), 4))
    by_region = {}
    seen = set()
    for a in accounts:
        uid = str(a.get("uid") or "").strip()
        if not uid or uid in seen:
            continue
        seen.add(uid)
        reg = str(a.get("region") or "IND").strip().upper() or "IND"
        by_region.setdefault(reg, []).append(a)

    squads = []
    leftovers = []
    for reg, group in by_region.items():
        i = 0
        while i + size <= len(group):
            squads.append({"region": reg, "members": group[i:i + size]})
            i += size
        rest = group[i:]
        if len(rest) >= SQUAD_SIZE_MIN:
            squads.append({"region": reg, "members": rest})
        elif rest:
            leftovers.extend(rest)
    for a in leftovers:
        reg = str(a.get("region") or "IND").strip().upper() or "IND"
        squads.append({"region": reg, "members": [a], "solo": True})
    return squads


def _honour_value(acc):
    v = acc.get("honour_score")
    try:
        if v is None or str(v).strip() == "":
            return None
        return int(float(v))
    except Exception:
        return None


def glory_for_match(honour, in_match_seconds, boost=True):
    """Reference-style glory: boost = 1000 glory per 10 minutes."""
    played = max(0.0, float(in_match_seconds or 0.0))
    if boost:
        base = GLORY_BOOST_PER_10MIN * (max(played, GLORY_BOOST_MIN_SECONDS) / 600.0)
        g = int(round(base))
        if honour is not None and honour >= HONOR_MIN:
            g += GLORY_BOOST_HONOR_BONUS
        return max(0, g)
    g = GLORY_PER_MATCH
    if honour is not None and honour >= HONOR_MIN:
        g += GLORY_HONOR_BONUS
    extra = int(played // GLORY_TIME_BONUS_STEP)
    g += min(extra, GLORY_TIME_BONUS_MAX)
    return g


# FF match UDP command ids → readable in-match event names (jo packets
# hamare engine me actually aate hain).
# Sirf wahi cmd ids naam se likhte hain jo hamare engine me verify hue hain;
# baaki real opcodes "server event" ke roop me log hote hain (galat naam nahi).
EVENT_NAMES = {
    2: "keep-alive ack",
    176: "player sync / join confirm",
}


def ingame_event_name(cmd):
    return EVENT_NAMES.get(cmd, "server event")


def _acc_stats(uid, nick=""):
    with _lock():
        st = STATE["accounts"].setdefault(uid, {
            "uid": uid,
            "status": "offline",
            "squad": 0,
            "region": "",
            "honour_score": None,
            "glory": 0,
            "matches_done": 0,
            "matches_failed": 0,
            "playing_seconds": 0,
            "joined_at": 0.0,
            "match_started_at": 0.0,
            "ingame_name": nick or "",
            "ingame_uid": "",
            "guild_state": "none",
            "last_log": "",
            "ping_ms": 0,
        })
        if nick:
            st["ingame_name"] = nick
        return st


def set_status(uid, status, **kw):
    st = _acc_stats(uid)
    with _lock():
        st["status"] = status
        for k, v in kw.items():
            st[k] = v
    return st


def _bump(key, delta=1):
    with _lock():
        STATE[key] = STATE.get(key, 0) + delta
        return STATE[key]


def _alive_count():
    with _lock():
        return sum(1 for v in STATE["accounts"].values()
                   if v.get("status") in ("online", "in_match", "team"))


# ═══════════════════════════════════════════════════════════════════════
#  Guild join (real request, leader approval pending)
# ═══════════════════════════════════════════════════════════════════════

async def _join_guild(acc, match, guild_uid, tag, log):
    """Guild join — asli schema: CSJoinClanReq{ uint64 clan_id = 1 }.

    Login ke baad wahi JWT use hota hai (dobara login nahi). 200 = application
    register, phir profile se membership verify hoti hai; approval ke baad hi
    "joined" banega.
    """
    uid = str(acc["uid"])
    st = _acc_stats(uid)
    gs = str(st.get("guild_state") or "none")
    if gs == "joined":
        return True
    if gs == "requested" and (time.time() - float(st.get("guild_ts") or 0)) < 60:
        return True
    if gs == "other" and (time.time() - float(st.get("guild_ts") or 0)) < 600:
        # Pehle se doosre clan me hai — 10 min tak dobara request na bhejein
        # (429 se bachne ke liye).
        return True
    try:
        cid = int(str(guild_uid).strip())
    except Exception:
        log("ERROR", f"Guild UID numeric nahi ({guild_uid!r}) · sirf digits daalo")
        return False
    jwt = str(match.get("jwt") or "")
    reg = match.get("region") or acc.get("region") or "IND"
    if not jwt:
        log("WARN", f"{tag} guild join skip · JWT nahi mila")
        return False
    try:
        code, reason, _blen = await asyncio.to_thread(
            protocol.request_join_clan, jwt, cid, reg, uid, None, None, None)
    except Exception as exc:
        with _lock():
            STATE["guild_failed"] += 1
            st["guild_state"] = "failed"
            st["guild_reason"] = f"request: {str(exc)[:60]}"
        log("WARN", f"{tag} guild join error · {str(exc)[:80]}")
        return False
    with _lock():
        st["guild_ts"] = time.time()
        STATE["guild_requests"] += 1
        st["guild_code"] = code
        st["guild_reason"] = reason

    member = False
    try:
        member, why = await asyncio.to_thread(
            protocol.clan_member_check, jwt, uid, cid, reg, None, None)
        if member:
            st["guild_reason"] = why
    except Exception:
        pass

    if member:
        with _lock():
            st["guild_state"] = "joined"
        log("INFO", f"{tag} Guild {cid} me JOINED · glory guild me count hogi")
        return True
    if code == 200:
        with _lock():
            st["guild_state"] = "requested"
        log("INFO", f"{tag} Guild {cid} join application bheji · "
                    f"leader approve karega tab member banega")
        return True
    with _lock():
        st["guild_state"] = "failed"
        STATE["guild_failed"] += 1
    if code == 0:
        log("WARN", f"{tag} guild join nahi hua · HTTP 0 = Garena tak "
                    f"connection nahi pahuncha (net/TLS/proxy) · thodi der "
                    f"me khud retry hoga")
    elif reason in ("BR_CLAN_ALREADY_IN_OTHER_CLAN", "BR_CLAN_ALREADY_IN_CLAN"):
        with _lock():
            st["guild_state"] = "other"
            st["guild_reason"] = reason
        log("WARN", f"{tag} ye ID pehle se kisi doosre clan me hai "
                    f"({reason}) · guild change karne ke liye pehle usse "
                    f"leave karna padega")
    elif code == 429:
        log("WARN", f"{tag} guild join rate-limited (HTTP 429) · 2-3 min "
                    f"rukk kar retry hoga")
    else:
        log("WARN", f"{tag} guild join fail (HTTP {code}"
                    f"{' · ' + reason if reason else ''})")
    return False


# ═══════════════════════════════════════════════════════════════════════
#  Per-account loop
# ═══════════════════════════════════════════════════════════════════════

async def _sleep_or_stop(delay, stop):
    try:
        await asyncio.wait_for(stop.wait(), timeout=max(0.0, delay))
        return False
    except asyncio.TimeoutError:
        return True


async def _run_account(*, acc, group_no, total, raw_match_start, raw_match_fallback,
                       lifetime,
                       rejoin_delay, stop, sem, max_matches, guild_uid,
                       auto_join, glory_boost, mode_label, log):
    uid = str(acc["uid"])
    pwd = str(acc["password"])
    region = acc.get("region") or "IND"
    tag = f"Group {group_no} · {uid}"
    honour = _honour_value(acc)
    st = _acc_stats(uid)
    with _lock():
        st["squad"] = group_no
        st["region"] = str(region).upper()
        st["honour_score"] = honour

    if honour is not None and honour < HONOR_MIN:
        log("WARN", f"{tag} low Honor Score ({honour}) · Rank lock ho sakta hai")
    elif honour is None:
        log("INFO", f"{tag} Honor Score JWT me nahi mila · estimate use hoga "
                    f"(~1145 glory / 10 min)")

    set_status(uid, "team")
    fail_streak = 0
    _ticket = raw_match_start
    _ticket_idx = 0
    _tickets_all = [raw_match_start] + ([raw_match_fallback] if raw_match_fallback else [])
    _tried_fallback = False

    while not stop.is_set():
        with _lock():
            if STATE["matches_done"] >= max_matches:
                set_status(uid, "offline")
                return

        async with sem:
            if stop.is_set():
                return
            set_status(uid, "online", last_log="login")
            try:
                match = await bulk_app.phase2_send_and_wait(
                    uid, pwd, _ticket, region,
                    br_search=protocol.br_search_payload(region or "IND"),
                    search_wait=SEARCH_WAIT)
            except Exception as exc:
                match = None
                log("ERROR", f"{tag} login exception · {str(exc)[:100]}")

            if not match:
                if _ticket_idx + 1 < len(_tickets_all) and not _tried_fallback:
                    _ticket_idx += 1
                    _tried_fallback = True
                    _ticket = _tickets_all[_ticket_idx]
                    _ks = protocol.ticket_summary(_ticket)
                    log("WARN", f"Group {group_no} · matchmaking ticket se match nahi "
                                f"mila · {'custom-room ' + (_ks.get('map') or 'Q07D64') + ' ticket par fallback'}"
                                f" (proven ticket)")
                fail_streak += 1
                _bump("matches_failed")
                with _lock():
                    st["matches_failed"] = st.get("matches_failed", 0) + 1
                backoff = min(5.0 * (2 ** min(fail_streak - 1, 3)), 60.0)
                set_status(uid, "offline", last_log="login incomplete")
                log("WARN", f"Group {group_no} skipped · Login incomplete")
                if not await _sleep_or_stop(backoff, stop):
                    return
                continue

            fail_streak = 0
            if (match.get("room_code") or ""):
                log("INFO", f"Group {group_no} · match mila (room_code="
                            f"{match.get('room_code')!r}) · BR listing")
            else:
                log("INFO", f"Group {group_no} · match mila · real BR "
                            f"matchmaking (mode {mode_label})")
            nick = match.get("nickname") or ""
            acc_id = str(match.get("account_id") or "")
            if nick or acc_id:
                with _lock():
                    if nick:
                        st["ingame_name"] = nick
                    if acc_id:
                        st["ingame_uid"] = acc_id
                    STATE["connected"] = STATE.get("connected", 0) + 1
            st["joined_at"] = time.time()

            # ── guild join (auto) ──────────────────────────────────────
            if auto_join and guild_uid:
                await _join_guild(acc, match, guild_uid, tag, log)

            session = bulk_app.MatchSession(tag, match, lifetime)
            session.start()
            try:
                await session.join_confirmed.wait()
            except Exception:
                pass

            if not session.joined:
                _bump("matches_failed")
                with _lock():
                    st["matches_failed"] = st.get("matches_failed", 0) + 1
                set_status(uid, "offline", last_log="not joined")
                log("WARN", f"Group {group_no} skipped · not joined")
                await session.stop_now()
                if not await _sleep_or_stop(min(rejoin_delay, 5.0), stop):
                    return
                continue

            started = time.time()
            _bump("matches_started")
            _bump("live_matches")
            with _lock():
                STATE["round"] = STATE.get("round", 0) + 1
                match_no = STATE["round"]
            set_status(uid, "in_match", match_started_at=started,
                       last_log=f"match #{match.get('match_id')}")
            log("MATCH", f"Group {group_no} · Match #{match.get('match_id')} started")
            log("INGAME", f"Group {group_no} · Entering arena"
                          f" · entity {session.entity_id}"
                          f" · {mode_label} Unlimited")

            # ── real in-game telemetry (jo engine actually dekhta hai) ──
            async def _telemetry():
                landed = False
                next_report = 30.0
                seen_cmds = set()
                while not session.is_done():
                    await asyncio.sleep(1.0)
                    up = session.uptime()
                    # asli in-match game events (server packets ka histogram)
                    try:
                        counts = getattr(session, "cmd_counts", {}) or {}
                        for cmd, cnt in list(counts.items()):
                            if cmd in seen_cmds:
                                continue
                            seen_cmds.add(cmd)
                            log("INGAME", f"Group {group_no} · Game event cmd "
                                          f"{cmd} · {ingame_event_name(cmd)}"
                                          f" · x{cnt}")
                            if len(seen_cmds) > 12:
                                break
                    except Exception:
                        pass
                    if not landed and up > 6:
                        landed = True
                        with _lock():
                            st["ping_ms"] = int(getattr(session, "ping_count", 0))
                        log("INGAME", f"Group {group_no} · Landed · Auto navigation on"
                                      f" · {getattr(session, 'rx_count', 0)} packets in")
                    elif landed and up >= next_report:
                        next_report += 30.0
                        log("INGAME", f"Group {group_no} · In game {int(up)}s"
                                      f" · ping {getattr(session, 'ping_count', 0)}"
                                      f" · rx {getattr(session, 'rx_count', 0)}"
                                      f" · still alive")

            tel = asyncio.create_task(_telemetry())
            try:
                await session.task
            except asyncio.CancelledError:
                tel.cancel()
                await session.stop_now()
                raise
            except Exception as exc:
                log("WARN", f"Group {group_no} session error · {str(exc)[:90]}")
            finally:
                if not tel.done():
                    tel.cancel()
                _bump("live_matches", -1)

            played = max(0.0, time.time() - started)
            glory = glory_for_match(honour, played, glory_boost)
            _bump("matches_done")
            _bump("total_glory", glory)
            with _lock():
                st["matches_done"] = st.get("matches_done", 0) + 1
                st["glory"] = st.get("glory", 0) + glory
                st["playing_seconds"] = int(st.get("playing_seconds", 0) + played)
                if 0 < group_no <= len(STATE["squads"]):
                    sq = STATE["squads"][group_no - 1]
                    sq["matches_done"] = sq.get("matches_done", 0) + 1
                    sq["glory"] = sq.get("glory", 0) + glory
                    sq["live"] = max(0, sq.get("live", 0) - 1)
            set_status(uid, "team", last_log="match done")
            log("MATCH", f"Group {group_no} · Finished")
            log("SYNC", f"Group {group_no} · +{glory} Glory · total "
                        f"{STATE['total_glory']} · {int(played)}s in game")

        if not await _sleep_or_stop(max(0.5, float(rejoin_delay or 3.0)), stop):
            return


# ═══════════════════════════════════════════════════════════════════════
#  Runner
# ═══════════════════════════════════════════════════════════════════════

async def run_guild(accounts, *, guild_uid="", squad_size=SQUAD_SIZE,
                    max_squads=MAX_SQUADS, lifetime=320.0, rejoin_delay=3.0,
                    max_matches=5000, stop=None, log=None,
                    mode="BR_RANK", auto_join=True, glory_boost=True,
                    classic_map=""):
    stop = stop or asyncio.Event()
    log = log or (lambda lvl, msg: print(logfmt.fmt(lvl, msg), flush=True))
    mode = mode if mode in MODES else "BR_RANK"
    mode_label = logfmt.mode_label(mode)

    squads = plan_squads(accounts, squad_size)
    if not squads:
        log("ERROR", "Koi group nahi bana · har group me 2-4 same-region accounts chahiye")
        STATE["error"] = "no groups"
        return

    total = sum(len(s["members"]) for s in squads)
    with _lock():
        STATE["squads"] = [
            {"idx": i + 1, "squad_no": i + 1, "region": s["region"],
             "members": [str(m["uid"]) for m in s["members"]],
             "member_uids": [str(m["uid"]) for m in s["members"]],
             "size": len(s["members"]), "status_label": "idle",
             "status_text": "queued",
             "matches_done": 0, "failed_matches": 0, "glory": 0, "live": 0}
            for i, s in enumerate(squads)
        ]
        STATE["groups"] = len(squads)
        STATE["squad_size"] = max(SQUAD_SIZE_MIN, min(int(squad_size or SQUAD_SIZE), 4))
        STATE["max_squads"] = max(1, min(int(max_squads or MAX_SQUADS), MAX_SQUADS))
        STATE["guild_uid"] = str(guild_uid or "")
        STATE["rounds"] = len(squads)
        STATE["mode"] = mode
        STATE["mode_label"] = mode_label
        STATE["auto_join"] = bool(auto_join)
        STATE["glory_boost"] = bool(glory_boost)
        STATE["connected"] = 0

    log("INFO", f"Mode {mode_label} · {logfmt.mode_risk_line(mode)}")
    if guild_uid:
        log("INFO", f"Guild UID {guild_uid} · auto guild join "
                    f"{'ON' if auto_join else 'OFF'} · leader approval required")
    log("RUN", f"{mode_label} launched · {len(squads)} groups · Unlimited")
    if len(squads) > SQUAD_WARN_AT:
        log("WARN", f"Running more than {SQUAD_WARN_AT} squads may cause Honor Score issues.")
    if len(squads) > MAX_SQUADS:
        log("INFO", f"Capped launch to maximum {MAX_SQUADS} active squads")

    # Mode → match-start input.
    #   BR Ranked  : ranked map (fixed Bermuda Q07D64 = default captured template)
    #   BR Classic : user ka BR map code (classic me map choice free hota hai)
    _map_arg = ""
    if mode == "BR_CLASSIC":
        _map_arg = str(classic_map or "").strip()
        try:
            _mid, _iscraft = protocol.parse_map_code(_map_arg) if _map_arg else (None, False)
            if _mid and not _iscraft and len(_mid) == 6:
                _map_arg = _mid
            else:
                _map_arg = ""
        except Exception:
            _map_arg = ""
        log("INFO", f"BR Classic · map {_map_arg or 'Q07D64 (default Bermuda)'}"
                    f" · classic me map choice free hota hai")
    else:
        log("INFO", "BR Ranked · ranked map Q07D64 · Honor risk mode")
    base_ticket = bulk_app.phase1_build_match_start(_map_arg)
    tickets = []
    try:
        _mv = protocol.MATCH_MODE_ENUM.get(mode, 1)
        # 1) Asli matchmaking attempt — ticket se custom-room (6-char) map hata do.
        #    Warna bots seedha us room me chale jate hain (jaise "1v1 One Tap").
        _mm = protocol.strip_map_field(protocol.set_match_mode(base_ticket, _mv))
        _s1 = protocol.ticket_summary(_mm)
        if _s1.get("kind") == "matchmaking":
            tickets.append(_mm)
        # 2) Fallback: captured custom-room ticket (jo proven kaam karta hai)
        _room = protocol.set_match_mode(base_ticket, _mv)
        _s2 = protocol.ticket_summary(_room)
        tickets.append(_room)
        log("INFO", f"Ticket 1 → matchmaking · mode {mode} (field={_mv})"
                    f" · {_s1['bytes']}B · map none")
        log("INFO", f"Ticket 2 → custom-room · map {_s2['map'] or 'Q07D64'}"
                    f" · {_s2['bytes']}B (fallback)")
        if _s2.get("kind") == "custom-room":
            log("WARN", "6-char map code custom-room join karta hai (1v1 One Tap "
                        "jaisi rooms) — isliye Ticket 1 (matchmaking) pehle try hota hai")
    except Exception as _me:
        log("WARN", f"ticket build fallback · {str(_me)[:60]}")
        tickets = [base_ticket]
    raw_match_start = tickets[0]
    raw_match_fallback = tickets[1] if len(tickets) > 1 else None
    sem = asyncio.Semaphore(max(1, STATE["max_squads"]))
    tasks = []
    for group_no, squad in enumerate(squads, 1):
        for m in squad["members"]:
            tasks.append(asyncio.create_task(_run_account(
                acc=m, group_no=group_no, total=total,
                raw_match_start=raw_match_start,
                raw_match_fallback=raw_match_fallback, lifetime=lifetime,
                rejoin_delay=rejoin_delay, stop=stop, sem=sem,
                max_matches=max_matches, guild_uid=guild_uid,
                auto_join=auto_join, glory_boost=glory_boost,
                mode_label=mode_label, log=log,
            )))
            await asyncio.sleep(0.35)

    with _lock():
        STATE["active_squads"] = min(len(squads), STATE["max_squads"])

    async def _watch():
        """READY + offline-relaunch console lines (reference parity)."""
        ready_done = False
        offline_since = {}
        relaunched = set()
        while not stop.is_set():
            await asyncio.sleep(3.0)
            with _lock():
                alive = sum(1 for v in STATE["accounts"].values()
                            if v.get("status") in ("online", "in_match", "team"))
                groups_offline = []
                for i, sq in enumerate(STATE["squads"], 1):
                    live = sum(1 for u in sq["member_uids"]
                               if (STATE["accounts"].get(u) or {}).get("status")
                               in ("online", "in_match", "team"))
                    if live == 0:
                        offline_since.setdefault(i, time.time())
                        if time.time() - offline_since[i] > 45 and i not in relaunched:
                            groups_offline.append(i)
                    else:
                        offline_since.pop(i, None)
                        if i in relaunched:
                            relaunched.discard(i)
            if not ready_done and alive > 0 and STATE.get("connected", 0) >= total:
                ready_done = True
                log("READY", f"All groups connected · {alive}/{total} players online")
            elif not ready_done and alive > 0 and STATE["matches_started"] > 0:
                ready_done = True
                log("READY", f"All groups connected · {alive}/{total} players online")
            if groups_offline:
                for i in groups_offline:
                    relaunched.add(i)
                log("SYNC", ", ".join(f"Group {i}" for i in groups_offline)
                            + " offline · relaunching")
                for i in groups_offline:
                    with _lock():
                        if 0 < i <= len(STATE["squads"]):
                            STATE["squads"][i - 1]["status_text"] = "relaunching"

    watch = asyncio.create_task(_watch())
    try:
        await asyncio.gather(*tasks, return_exceptions=True)
    except asyncio.CancelledError:
        pass
    finally:
        watch.cancel()
        for t in tasks:
            if not t.done():
                t.cancel()
        with _lock():
            STATE["active_squads"] = 0
            for st in STATE["accounts"].values():
                if st.get("status") in ("online", "in_match", "team"):
                    st["status"] = "offline"


# ═══════════════════════════════════════════════════════════════════════
#  Snapshot / persistence
# ═══════════════════════════════════════════════════════════════════════

def reset_state(*, guild_uid="", squad_size=SQUAD_SIZE, max_squads=MAX_SQUADS,
                max_matches=5000, mode="BR_RANK", auto_join=True,
                glory_boost=True):
    with _lock():
        STATE.update({
            "running": True,
            "phase": "starting",
            "mode": mode if mode in MODES else "BR_RANK",
            "mode_label": logfmt.mode_label(mode),
            "guild_uid": str(guild_uid or ""),
            "auto_join": bool(auto_join),
            "glory_boost": bool(glory_boost),
            "squad_size": int(squad_size or SQUAD_SIZE),
            "max_squads": int(max_squads or MAX_SQUADS),
            "groups": 0,
            "active_squads": 0,
            "matches_started": 0,
            "matches_done": 0,
            "matches_failed": 0,
            "total_glory": 0,
            "avg_honour": 0,
            "round": 0,
            "rounds": 0,
            "live_matches": 0,
            "status_text": "running",
            "started_at": time.time(),
            "stopped_at": 0.0,
            "error": "",
            "guild_requests": 0,
            "guild_failed": 0,
            "accounts": {},
            "squads": [],
            "max_matches": int(max_matches or 5000),
            "connected": 0,
        })


def finish_state(error=""):
    with _lock():
        STATE["running"] = False
        STATE["phase"] = "idle"
        STATE["status_text"] = "stopped"
        STATE["stopped_at"] = time.time()
        STATE["error"] = error or STATE.get("error", "")
        STATE["active_squads"] = 0
        STATE["live_matches"] = 0


def snapshot():
    with _lock():
        st = dict(STATE)
        st["accounts"] = {k: dict(v) for k, v in STATE["accounts"].items()}
        st["squads"] = [dict(s) for s in STATE["squads"]]
        honours = [v.get("honour_score") for v in st["accounts"].values()
                   if v.get("honour_score") is not None]
        st["avg_honor"] = int(sum(honours) / len(honours)) if honours else 0
        st["avg_honour"] = st["avg_honor"]
        st["total_alive"] = sum(1 for v in st["accounts"].values()
                                if v.get("status") in ("online", "in_match", "team"))
    return st


def stats_for(uid):
    with _lock():
        v = STATE["accounts"].get(str(uid))
        return dict(v) if v else None


def _blank(uid):
    return {
        "uid": str(uid), "status": "offline", "squad": 0, "region": "",
        "honour_score": None, "glory": 0, "matches_done": 0,
        "matches_failed": 0, "playing_seconds": 0, "joined_at": 0.0,
        "match_started_at": 0.0, "ingame_name": "", "guild_state": "none",
        "last_log": "", "ingame_uid": "", "ping_ms": 0,
    }


def load_glory_stats(path):
    try:
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                with _lock():
                    for uid, rec in (data.get("accounts") or {}).items():
                        st = STATE["accounts"].setdefault(str(uid), _blank(uid))
                        st.update({
                            "glory": int(rec.get("glory", 0) or 0),
                            "matches_done": int(rec.get("matches_done", 0) or 0),
                            "playing_seconds": int(rec.get("playing_seconds", 0) or 0),
                            "guild_state": rec.get("guild_state", "none"),
                        })
                    STATE["total_glory"] = int(data.get("total_glory", 0) or 0)
    except Exception:
        pass


def save_glory_stats(path):
    try:
        snap = snapshot()
        with open(path, "w", encoding="utf-8") as f:
            json.dump({
                "guild_uid": snap.get("guild_uid", ""),
                "mode": snap.get("mode", ""),
                "total_glory": snap.get("total_glory", 0),
                "matches_done": snap.get("matches_done", 0),
                "matches_started": snap.get("matches_started", 0),
                "accounts": snap.get("accounts", {}),
                "updated_at": time.time(),
            }, f, indent=2)
    except Exception:
        pass
