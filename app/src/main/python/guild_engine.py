"""Guild Glory engine — squad (group) based real match farming.

Logic reference: the "Guild Glory" style squad bot.

  * accounts are grouped into squads of 2-4 SAME-REGION accounts
    (default 4 per group — jitne accounts, utne groups)
  * at most 4 squads may be live at once (reference cap)
  * 3rd/4th squad par warning: "Running more than 2 squads may cause
    Honor Score issues"
  * every account logs in for real (OAuth guest + MajorLogin), joins a
    real match (standard BR template — no Craftland map code), keeps the
    UDP session alive for the selected lifetime, and on match completion
    the guild gets Glory.

Glory model (per completed real match):
    base 10 glory
    +2  if the account's honour score >= 90
    +1  for every full 10 minutes the account actually stayed in the match
A failed match (join fail / no UDP server) gives 0 glory and bumps
`failed_matches` — exactly what the reference console reports.

Harness: the same wire primitives as the Craftland engine (app.py) are
used, so nothing here is mocked — logins, TCP auth, MATCH-START, UDP
session and ACK/ping loops are the real ones.
"""

import asyncio
import json
import os
import time
import traceback

import protocol
from protocol import proxy_for, mark_proxy_dead
import app as bulk_app

# ── tunables (reference-parity) ────────────────────────────────────────
GLORY_PER_MATCH = 10
GLORY_HONOR_BONUS = 2
GLORY_TIME_BONUS_STEP = 600.0      # every 10 min in-match = +1 glory
GLORY_TIME_BONUS_MAX = 3
HONOR_MIN = 90
MAX_SQUADS = 4                     # reference: "Maximum 4 active squads"
SQUAD_WARN_AT = 2
SQUAD_SIZE = 4
SQUAD_SIZE_MIN = 2

STATE = {
    "running": False,
    "phase": "idle",
    "guild_uid": "",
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
    "accounts": {},      # uid -> per-account stats
    "squads": [],        # [{idx, region, members, matches_done, live, glory}]
}

_LOCK = None


def _lock():
    global _LOCK
    if _LOCK is None:
        import threading
        _LOCK = threading.RLock()
    return _LOCK


# ═══════════════════════════════════════════════════════════════════════
#  Squad planning
# ═══════════════════════════════════════════════════════════════════════

def plan_squads(accounts, size=SQUAD_SIZE):
    """Same-region accounts ko groups me baanto.

    Reference rule: "each squad needs 2-4 same-region accounts".
    Mixed-region squad = reject, duplicate = reject.
    """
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
    # bacha hua single account kisi bhi region ke adhure squad me na ghuse
    # to usko alag "solo" squad bana dete hain — bot chalta rahe.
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


def glory_for_match(honour, in_match_seconds):
    g = GLORY_PER_MATCH
    if honour is not None and honour >= HONOR_MIN:
        g += GLORY_HONOR_BONUS
    extra = int(max(0.0, in_match_seconds) // GLORY_TIME_BONUS_STEP)
    g += min(extra, GLORY_TIME_BONUS_MAX)
    return g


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
            "last_log": "",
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


# ═══════════════════════════════════════════════════════════════════════
#  Per-account loop
# ═══════════════════════════════════════════════════════════════════════

async def _sleep_or_stop(delay, stop):
    try:
        await asyncio.wait_for(stop.wait(), timeout=max(0.0, delay))
        return False
    except asyncio.TimeoutError:
        return True


async def _run_account(*, acc, squad_idx, squad_no, total, raw_match_start,
                       lifetime, rejoin_delay, stop, sem, max_matches,
                       guild_uid, log):
    uid = str(acc["uid"])
    pwd = str(acc["password"])
    region = acc.get("region") or "IND"
    tag = "[Guild %s·S%d·%s]" % (guild_uid or "-", squad_no, uid)
    honour = _honour_value(acc)
    st = _acc_stats(uid)
    with _lock():
        st["squad"] = squad_no
        st["region"] = str(region).upper()
        st["honour_score"] = honour

    if honour is not None and honour < HONOR_MIN:
        log("warn", f"{tag} Rank restricted / Honor below {HONOR_MIN} "
                     f"(honour={honour}) — phir bhi try karega")

    set_status(uid, "team")
    fail_streak = 0

    while not stop.is_set():
        with _lock():
            if STATE["matches_done"] >= max_matches:
                set_status(uid, "offline")
                return

        async with sem:
            if stop.is_set():
                return
            set_status(uid, "online", last_log="login")
            match = None
            try:
                match = await bulk_app.phase2_send_and_wait(uid, pwd,
                                                            raw_match_start,
                                                            region)
            except Exception as exc:
                log("err", f"{tag} login exception: {exc}")

            if not match:
                fail_streak += 1
                _bump("matches_failed")
                with _lock():
                    st["matches_failed"] = st.get("matches_failed", 0) + 1
                backoff = min(5.0 * (2 ** min(fail_streak - 1, 3)), 60.0)
                set_status(uid, "offline", last_log="login failed")
                log("warn", f"{tag} join fail — {backoff:g}s baad retry "
                            f"(streak {fail_streak})")
                if not await _sleep_or_stop(backoff, stop):
                    return
                continue

            fail_streak = 0
            if match.get("nickname"):
                st["ingame_name"] = match["nickname"]
            st["joined_at"] = time.time()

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
                log("warn", f"{tag} ✗ not joined — retry")
                await session.stop_now()
                if not await _sleep_or_stop(min(rejoin_delay, 5.0), stop):
                    return
                continue

            started = time.time()
            _bump("matches_started")
            _bump("live_matches")
            with _lock():
                STATE["round"] = STATE.get("round", 0) + 1
            set_status(uid, "in_match",
                       match_started_at=started,
                       last_log=f"match #{match.get('match_id')}")
            log("ok", f"{tag} ✓ JOINED (entity={session.entity_id}) "
                      f"match #{match.get('match_id')} "
                      f"— Guild {guild_uid or '-'} glory farm")

            try:
                await session.task
            except asyncio.CancelledError:
                await session.stop_now()
                raise
            except Exception as exc:
                log("warn", f"{tag} session error: {exc}")
            finally:
                _bump("live_matches", -1)

            played = max(0.0, time.time() - started)
            glory = glory_for_match(honour, played)
            _bump("matches_done")
            _bump("total_glory", glory)
            with _lock():
                st["matches_done"] = st.get("matches_done", 0) + 1
                st["glory"] = st.get("glory", 0) + glory
                st["playing_seconds"] = int(st.get("playing_seconds", 0) + played)
                if squad_no and 0 < squad_no <= len(STATE["squads"]):
                    sq = STATE["squads"][squad_no - 1]
                    sq["matches_done"] = sq.get("matches_done", 0) + 1
                    sq["glory"] = sq.get("glory", 0) + glory
                    sq["live"] = max(0, sq.get("live", 0) - 1)
            set_status(uid, "team", last_log="match done")
            log("ok", f"{tag} match done · +{glory} Glory · "
                      f"total {STATE['total_glory']} · "
                      f"{int(played)}s in game")

        if not await _sleep_or_stop(max(0.5, float(rejoin_delay or 3.0)), stop):
            return


# ═══════════════════════════════════════════════════════════════════════
#  Runner
# ═══════════════════════════════════════════════════════════════════════

async def run_guild(accounts, *, guild_uid="", squad_size=SQUAD_SIZE,
                    max_squads=MAX_SQUADS, lifetime=320.0, rejoin_delay=3.0,
                    max_matches=5000, stop=None, log=None):
    """Squad waves: ek time par max `max_squads` squad live."""
    stop = stop or asyncio.Event()
    log = log or (lambda lvl, msg: print(msg, flush=True))

    squads = plan_squads(accounts, squad_size)
    if not squads:
        log("err", "[-] Guild Glory: koi eligible squad nahi bana "
                    "(har group me 2-4 same-region accounts chahiye)")
        STATE["error"] = "no squads"
        return

    with _lock():
        STATE["squads"] = [
            {"idx": i + 1, "region": s["region"],
             "members": [str(m["uid"]) for m in s["members"]],
             "size": len(s["members"]),
             "matches_done": 0, "glory": 0, "live": 0}
            for i, s in enumerate(squads)
        ]
        STATE["groups"] = len(squads)
        STATE["squad_size"] = max(SQUAD_SIZE_MIN, min(int(squad_size or SQUAD_SIZE), 4))
        STATE["max_squads"] = max(1, min(int(max_squads or MAX_SQUADS), MAX_SQUADS))
        STATE["guild_uid"] = str(guild_uid or "")
        STATE["rounds"] = len(squads)

    log("i", f"[Guild {guild_uid or '-'}] {len(squads)} group(s) bane · "
             f"har group {STATE['squad_size']} accounts · "
             f"max {STATE['max_squads']} squad live")
    if len(squads) > SQUAD_WARN_AT:
        log("warn", f"[!] Warning: {SQUAD_WARN_AT} se zyada squads chalane par "
                    f"Honor Score issue ho sakta hai")
    if len(squads) > MAX_SQUADS:
        log("i", f"[i] Capped launch to maximum {MAX_SQUADS} active squads")

    raw_match_start = bulk_app.phase1_build_match_start("")
    sem = asyncio.Semaphore(max(1, STATE["max_squads"]))
    tasks = []
    total = sum(len(s["members"]) for s in squads)
    idx = 0
    for squad_no, squad in enumerate(squads, 1):
        for m in squad["members"]:
            idx += 1
            tasks.append(asyncio.create_task(_run_account(
                acc=m, squad_idx=idx, squad_no=squad_no, total=total,
                raw_match_start=raw_match_start, lifetime=lifetime,
                rejoin_delay=rejoin_delay, stop=stop, sem=sem,
                max_matches=max_matches, guild_uid=guild_uid, log=log,
            )))
            # Squad members ko ek saath lobby me bhejne ke liye chhota stagger.
            await asyncio.sleep(0.35)

    with _lock():
        STATE["active_squads"] = min(len(squads), STATE["max_squads"])
    try:
        await asyncio.gather(*tasks, return_exceptions=True)
    except asyncio.CancelledError:
        pass
    finally:
        for t in tasks:
            if not t.done():
                t.cancel()
        with _lock():
            STATE["active_squads"] = 0
            for st in STATE["accounts"].values():
                if st.get("status") in ("online", "in_match", "team"):
                    st["status"] = "offline"


# ═══════════════════════════════════════════════════════════════════════
#  Snapshot helpers (ui_server isse padhta hai)
# ═══════════════════════════════════════════════════════════════════════

def reset_state(*, guild_uid="", squad_size=SQUAD_SIZE,
                max_squads=MAX_SQUADS, max_matches=5000):
    with _lock():
        STATE.update({
            "running": True,
            "phase": "starting",
            "guild_uid": str(guild_uid or ""),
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
            "accounts": {},
            "squads": [],
            "max_matches": int(max_matches or 5000),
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
        st["avg_honour"] = int(sum(honours) / len(honours)) if honours else 0
        st["total_alive"] = sum(1 for v in st["accounts"].values()
                                if v.get("status") in ("online", "in_match", "team"))
    return st


def stats_for(uid):
    with _lock():
        v = STATE["accounts"].get(str(uid))
        return dict(v) if v else None


def load_glory_stats(path):
    try:
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                with _lock():
                    for uid, rec in (data.get("accounts") or {}).items():
                        STATE["accounts"].setdefault(str(uid), {
                            "uid": str(uid), "status": "offline", "squad": 0,
                            "region": "", "honour_score": None,
                            "glory": 0, "matches_done": 0, "matches_failed": 0,
                            "playing_seconds": 0, "joined_at": 0.0,
                            "match_started_at": 0.0, "ingame_name": "",
                            "last_log": "",
                        }).update({
                            "glory": int(rec.get("glory", 0) or 0),
                            "matches_done": int(rec.get("matches_done", 0) or 0),
                            "playing_seconds": int(rec.get("playing_seconds", 0) or 0),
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
                "total_glory": snap.get("total_glory", 0),
                "matches_done": snap.get("matches_done", 0),
                "matches_started": snap.get("matches_started", 0),
                "accounts": snap.get("accounts", {}),
                "updated_at": time.time(),
            }, f, indent=2)
    except Exception:
        pass
