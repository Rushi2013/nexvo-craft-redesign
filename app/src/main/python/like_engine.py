"""Like Bots engine — Free Fire profile par real likes bhejta hai.

Kaam kaise hota hai (steps):
  1. User target ka **in-game UID** daalta hai (jaise 8804331104) aur
     likes number chunta hai (10/20/50/100 … ya khud type kare).
  2. App ke **Like section** me apne accounts hote hain (accounts_like.json)
     — Craftland/Guild ke accounts se bilkul alag. Jitne likes chahiye
     utne accounts generate ho jaate hain (gen.py, parallel threads).
  3. Har account pehle login hota hai (JWT cache se — dobara login nahi,
     is liye 429 nahi lagta), phir `protocol.like_profile()` se target
     profile par ek like bhejta hai.
  4. Ek account = ek like (Free Fire niyam). Is liye 25 likes = 25 accounts.
  5. JWT `like_tokens.json` me cache hota hai (~50 min), taaki 400-500
     accounts ke likes me baar-baar login na karna pade — yahi rate-limit
     (HTTP 429) ka asli solution hai.

Rate limit / speed ke knobs (env ya start payload se):
  * LIKE_CONCURRENCY (default 6)  — ek waqt me kitne accounts parallel
  * LIKE_GAP_MIN / LIKE_GAP_MAX   — har like ke beech gap (default 0.08-0.20s)
  * 429 aane par us account ka exponential backoff (2s → 4s → 8s)
"""

from __future__ import annotations

import asyncio
import json
import os
import random
import threading
import time

import protocol

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("NEXVO_DATA_DIR") or BASE_DIR
TOKENS_PATH = os.path.join(DATA_DIR, "like_tokens.json")

# Speed: 500 likes ~2 minute me. 16 parallel calls + chhota gap.
# (Garena 429 de to LIKE_CONCURRENCY kam karo — 8-10 safe hai.)
CONCURRENCY = int(os.environ.get("LIKE_CONCURRENCY", "16") or 16)
GAP_MIN = float(os.environ.get("LIKE_GAP_MIN", "0.08") or 0.08)
GAP_MAX = float(os.environ.get("LIKE_GAP_MAX", "0.20") or 0.20)
MAX_WORKERS = 24
TOKEN_TTL = 50 * 60          # JWT ~1 hour; 50 min safe

_LOCK = threading.RLock()
_STOP = threading.Event()
_THREAD: threading.Thread | None = None
_TASK = None
_LOOP = None

STATE: dict = {
    "running": False,
    "target_uid": "",
    "region": "IND",
    "requested": 0,          # kitne likes maange gaye
    "done": 0,               # kitne accounts try hue
    "ok": 0,                 # kitne likes asli me gaye
    "fail": 0,
    "skipped": 0,
    "started_at": 0.0,
    "finished_at": 0.0,
    "last_error": "",
    "last_note": "",
    "likes_before": None,
    "likes_after": None,
    "verified": 0,          # profile counter se confirm hua
    "sent": 0,              # server ne 200 diya
    "per_account": {},       # uid -> "ok" | "fail: <reason>"
    "accounts_total": 0,
}

# ── JWT cache (rate-limit killer) ───────────────────────────────────────
_tokens: dict = {}
_tokens_loaded = False


def _load_tokens() -> None:
    global _tokens, _tokens_loaded
    if _tokens_loaded:
        return
    _tokens_loaded = True
    try:
        if os.path.exists(TOKENS_PATH):
            with open(TOKENS_PATH, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                _tokens = data
    except Exception:
        _tokens = {}


def _save_tokens() -> None:
    try:
        tmp = TOKENS_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(_tokens, f)
        os.replace(tmp, TOKENS_PATH)
    except Exception:
        pass


def cached_token(uid: str):
    _load_tokens()
    ent = _tokens.get(str(uid)) or {}
    jwt = str(ent.get("jwt") or "")
    ts = float(ent.get("ts") or 0)
    if jwt and (time.time() - ts) < TOKEN_TTL:
        return jwt, str(ent.get("region") or "")
    return "", ""


def put_token(uid: str, jwt: str, region: str = "") -> None:
    _load_tokens()
    _tokens[str(uid)] = {"jwt": jwt, "region": region, "ts": time.time()}
    _save_tokens()


def drop_token(uid: str) -> None:
    _load_tokens()
    if _tokens.pop(str(uid), None) is not None:
        _save_tokens()


# ── helpers ─────────────────────────────────────────────────────────────
def snapshot() -> dict:
    with _LOCK:
        out = dict(STATE)
        out["per_account"] = dict(STATE["per_account"])
        out["queued"] = max(0, STATE["requested"] - STATE["done"])
        return out


def _set(**kw) -> None:
    with _LOCK:
        STATE.update(kw)


def reset(target_uid: str = "", requested: int = 0, region: str = "IND") -> None:
    with _LOCK:
        STATE.update({
            "running": False, "target_uid": str(target_uid or ""),
            "region": str(region or "IND").upper(),
            "requested": int(requested or 0), "done": 0, "ok": 0, "fail": 0,
            "skipped": 0, "started_at": 0.0, "finished_at": 0.0,
            "last_error": "", "last_note": "", "per_account": {},
            "likes_before": None, "likes_after": None,
            "verified": 0, "sent": 0,
        })


def start(controller, target_uid: str, likes: int, region: str = "IND",
          concurrency: int = None, log=None, extra=None) -> tuple[bool, str]:
    """Like batch shuru karo. Return (ok, message)."""
    global _THREAD
    uid_t = str(target_uid or "").strip()
    if not uid_t.isdigit():
        return False, "Target UID sirf digits hona chahiye (in-game UID)"
    try:
        likes = int(likes or 0)
    except Exception:
        likes = 0
    if likes <= 0:
        return False, "Kitne likes chahiye wo select karo (10/20/50…)"
    with controller.lock:
        accs = list(controller.accounts)
    if extra:
        _seen = {str(a.get("uid") or "") for a in accs}
        for a in extra:
            u = str(a.get("uid") or "")
            if u and u not in _seen:
                _seen.add(u)
                accs.append(a)
    if not accs:
        return False, ("Like section me ek bhi account nahi — pehle accounts "
                       "generate karo (jitne likes, utne accounts)")
    if likes > len(accs):
        likes = len(accs)
    with _LOCK:
        if STATE["running"]:
            return False, "Like run pehle se chal raha hai — Stop karo pehle"
    reset(uid_t, likes, region)
    _set(running=True, started_at=time.time(), accounts_total=len(accs),
         last_note=f"{likes} likes → {likes} accounts")
    _STOP.clear()
    _THREAD = threading.Thread(
        target=_thread_main,
        args=(accs, uid_t, likes, region, int(concurrency or CONCURRENCY), log),
        daemon=True, name="like-runner")
    _THREAD.start()
    return True, f"Likes shuru — {likes} accounts target {uid_t} ko like karenge"


def stop() -> bool:
    try:
        _STOP.set()
        if _LOOP is not None and _TASK is not None:
            _LOOP.call_soon_threadsafe(_TASK.cancel)
        return True
    except Exception:
        return False


def _thread_main(accs, target_uid, likes, region, concurrency, log) -> None:
    global _LOOP, _TASK
    def _log(lvl, msg):
        try:
            if log:
                log(lvl, msg)
        except Exception:
            pass

    loop = asyncio.new_event_loop()
    _LOOP = loop
    try:
        asyncio.set_event_loop(loop)
        _TASK = loop.create_task(_run_with_verify(
            accs, target_uid, likes, region, concurrency, _log))
        loop.run_until_complete(_TASK)
    except asyncio.CancelledError:
        pass
    except Exception as exc:
        _set(last_error=str(exc)[:120])
        _log("ERROR", f"like runner error · {str(exc)[:90]}")
    finally:
        _set(running=False, finished_at=time.time())
        snap = snapshot()
        b, a2 = snap.get("likes_before"), snap.get("likes_after")
        if b is not None and a2 is not None:
            _log("SYNC", f"Likes band · {snap['ok']} requests server-200 · "
                         f"{snap['fail']} fail · profile counter "
                         f"{b} → {a2} (+{max(0, a2 - b)} verified)")
        else:
            _log("SYNC", f"Likes band · {snap['ok']} requests bheje · "
                         f"{snap['fail']} fail · verify nahi hua "
                         f"(profile counter nahi mila)")
        try:
            loop.close()
        except Exception:
            pass
        _LOOP = None
        _TASK = None


async def _like_one(acc: dict, target_uid: str, region: str) -> tuple[bool, str]:
    """Ek account se ek like. (ok, note)."""
    uid = str(acc.get("uid") or "").strip()
    pwd = str(acc.get("password") or "")
    reg = str(acc.get("region") or region or "IND").upper()
    jwt, tok_reg = cached_token(uid)
    if jwt:
        reg = tok_reg or reg
    if not jwt:
        try:
            s = await asyncio.to_thread(protocol.login, uid, pwd, reg)
        except Exception as exc:
            em = str(exc).lower()
            if "429" in em or "too many" in em:
                return False, "login 429 (rate limit) · thodi der me retry"
            if ("connection" in em or "ssl" in em or "timeout" in em
                    or "pool" in em or "resolve" in em):
                return False, "net problem · Garena reach nahi (VPN/proxy?)"
            if "majorlogin" in em or "invalid" in em:
                return False, "account dead · login reject (MajorLogin)"
            return False, f"login fail · {str(exc)[:50]}"
        if not s:
            return False, "login fail (empty)"
        jwt = str(s.get("jwt") or "")
        reg = str(s.get("region") or reg)
        if jwt:
            put_token(uid, jwt, reg)
    for attempt in (1, 2):
        res = await asyncio.to_thread(protocol.like_profile, jwt, target_uid, reg, uid)
        if res.get("ok"):
            return True, f"{res.get('endpoint')} 200"
        if res.get("http") in (401, 403) and attempt == 1:
            # JWT purana — dobara login karke ek aur try
            drop_token(uid)
            try:
                s = await asyncio.to_thread(protocol.login, uid, pwd, reg)
                jwt = str((s or {}).get("jwt") or "")
                if jwt:
                    put_token(uid, jwt, reg)
                    continue
            except Exception:
                pass
            return False, "JWT reject · re-login fail"
        note = str(res.get("note") or "")
        if "429" in note:
            await asyncio.sleep(random.uniform(2.0, 4.0))
            return False, note
        return False, note or "like fail"
    return False, "like fail"


async def _token_for(acc: dict, region: str) -> tuple:
    """(jwt, region) — cache se, warna login karke (verify ke liye)."""
    uid = str(acc.get("uid") or "")
    jwt, tok_reg = cached_token(uid)
    reg = tok_reg or str(acc.get("region") or region or "IND").upper()
    if jwt:
        return jwt, reg
    try:
        s = await asyncio.to_thread(protocol.login, uid,
                                    str(acc.get("password") or ""), reg)
    except Exception:
        return "", reg
    if not s:
        return "", reg
    jwt = str(s.get("jwt") or "")
    reg = str(s.get("region") or reg)
    if jwt:
        put_token(uid, jwt, reg)
    return jwt, reg


async def _target_likes(acc: dict, target_uid: str, region: str):
    """Target profile ka asli likes counter (basicinfo.liked)."""
    jwt, reg = await _token_for(acc, region)
    if not jwt:
        return None
    try:
        return await asyncio.to_thread(protocol.profile_likes, jwt,
                                       target_uid, reg, str(acc.get("uid") or ""))
    except Exception:
        return None


async def _bot_liked_target(acc: dict, target_uid: str, region: str):
    """Bot ke `/GetLikedRecord` me target hai? (server-side proof)"""
    jwt, reg = await _token_for(acc, region)
    if not jwt:
        return None
    try:
        ids = await asyncio.to_thread(protocol.get_liked_record, jwt, reg,
                                      str(acc.get("uid") or ""))
    except Exception:
        return None
    try:
        return int(str(target_uid)) in [int(x) for x in (ids or [])]
    except Exception:
        return None


async def _run_with_verify(accs, target_uid: str, likes: int, region: str,
                          concurrency: int, log) -> None:
    """Batch se pehle/baad ASLI likes counter — sirf tab "likes aaye" bolna."""
    before = await _target_likes(accs[0], target_uid, region) if accs else None
    if before is None:
        log("WARN", "target profile ka likes counter nahi mila · likes "
                    "verify nahi ho payega (sirf server 200 count hoga)")
    else:
        _set(likes_before=before)
        log("INFO", f"target {target_uid} ke likes abhi: {before}")
    await _run(accs, target_uid, likes, region, concurrency, log)
    after = await _target_likes(accs[-1] if accs else {}, target_uid, region)
    if before is not None and after is not None:
        _set(likes_after=after, verified=max(0, after - before))
        delta = after - before
        if delta > 0:
            log("READY", f"LIKES VERIFIED · {before} → {after} (+{delta})")
        else:
            rec = await _bot_liked_target(accs[0], target_uid, region)
            if rec is True:
                log("WARN", "server ne like RECORD kar liya (GetLikedRecord me "
                            "target hai) par profile counter thodi der me "
                            "update hota hai — 1-2 min baad profile refresh karo")
            elif rec is False:
                log("ERROR", "server ne like record bhi nahi kiya (GetLikedRecord "
                            "khali) · in accounts ke paas like quota nahi — "
                            "Progress Accounts ON karke Craftland/Guild pool "
                            "use karo")
            log("ERROR", f"likes nahi badhe ({before} → {after}) · server ne "
                         f"200 diya par profile me kuch nahi aaya — is account "
                         f"pool me like quota nahi (guest level-1) ya match "
                         f"context chahiye")
            _set(last_error="likes profile me nahi aaye (server 200 only)")
    elif after is not None:
        _set(likes_after=after)


async def _run(accs, target_uid: str, likes: int, region: str,
               concurrency: int, log) -> None:
    conc = max(1, min(int(concurrency or CONCURRENCY), MAX_WORKERS))
    sem = asyncio.Semaphore(conc)
    tokens_cache = {}          # account index marker (avoid double use)
    idx_lock = asyncio.Lock()
    next_idx = {"i": 0}

    async def worker():
        while not _STOP.is_set():
            async with idx_lock:
                i = next_idx["i"]
                if i >= len(accs):
                    return
                next_idx["i"] = i + 1
            with _LOCK:
                if STATE["ok"] >= likes or STATE["done"] >= likes:
                    return
            acc = accs[i]
            uid = str(acc.get("uid") or "")
            if uid in tokens_cache:
                continue
            tokens_cache[uid] = True
            async with sem:
                if _STOP.is_set():
                    return
                ok, note = await _like_one(acc, target_uid, region)
            with _LOCK:
                STATE["done"] += 1
                if ok:
                    STATE["ok"] += 1
                    STATE["sent"] = STATE.get("sent", 0) + 1
                    STATE["per_account"][uid] = "ok"
                else:
                    STATE["fail"] += 1
                    STATE["per_account"][uid] = "fail: " + note
                STATE["last_note"] = note
                n_ok = STATE["ok"]
                n_done = STATE["done"]
            log("MATCH" if ok else "WARN",
                f"bot {uid} · target {target_uid} · "
                f"{'LIKE bheja' if ok else 'fail'} · {note} "
                f"· {n_ok}/{likes} requests ({n_done} tried)")
            await asyncio.sleep(random.uniform(GAP_MIN, GAP_MAX))

    log("RUN", f"Like batch start · target {target_uid} · {likes} likes · "
               f"{len(accs)} accounts · {conc} parallel")
    async def heartbeat():
        last = -1
        while not _STOP.is_set():
            await asyncio.sleep(10)
            with _LOCK:
                okn, done = STATE["ok"], STATE["done"]
            if okn != last:
                last = okn
                log("SYNC", f"likes {okn}/{likes} · {done} accounts tried")

    hb = asyncio.create_task(heartbeat())
    workers = [asyncio.create_task(worker()) for _ in range(conc)]
    try:
        await asyncio.gather(*workers, return_exceptions=True)
    finally:
        for t in workers + [hb]:
            if not t.done():
                t.cancel()
