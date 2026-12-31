# Like Bots — Free Fire profile likes (naya section)

Teesra section: **Craftland · Guild Glory · Like Bots** — teeno ke apne
accounts (`accounts.json`, `accounts_guild.json`, `accounts_like.json`),
apne logs aur apna console.

## User flow (app me)

1. Home → **Select Section** → **Like Bots**
2. **Target in-game UID** daalo (jaise `8804331104`)
3. **Kitne likes**: 10/20/30/50/100/200/500 chips ya khud number
   (10 ke multiples)
4. **Generate Accounts** → utne hi accounts usi section me ban jaate hain
5. **Send Likes** → har account target profile par ek like bhejta hai
6. **LIKE LOGS** me har bot ka result + profile verify line

> Ek account = ek like (Free Fire niyam). 25 likes = 25 accounts.

## Backend kaise kaam karta hai

```
Like Bots section (Kotlin)
   → POST /api/like/start {target_uid, likes, region}
       → like_engine.start()
           → asyncio workers (LIKE_CONCURRENCY = 6)
               → protocol.login()            (JWT cache hit ho to skip)
               → protocol.like_profile()     (client API /LikeProfile)
               → 401 par JWT refresh + 1 retry
           → har like ke baad 0.25-0.7s gap (jitter)
           → batch ke pehle/baad profile snapshot diff (verify)
```

* `protocol.like_profile()` — `LikeProfile` / `LikePlayerProfile` /
  `SendProfileLike` teeno candidate endpoints try karta hai, jo HTTP 200
  deta hai wahi chalta hai (version ke saath endpoint naam badalte hain).
* `protocol.profile_int_map()` — `GetPlayerPersonalShow` se target profile
  ke saare integer fields ka map. Batch se pehle/baad compare karke app
  khud batata hai ki **like counter badha ya nahi** (guess nahi, diff).

## Rate limit (429) ka solution — jo app me laga hua hai

| Problem | Solution |
|---|---|
| Har like par naya login → 429 | JWT `like_tokens.json` me 50 min cache; dobara login nahi |
| Ek saath 100 logins → block | `LIKE_CONCURRENCY = 6` (max 12), har like ke baad 0.25-0.7s gap |
| 429 aaya to poora batch fail | Us account ko sirf skip + 2-4s backoff, baaki chalte rehte hain |
| Account generation slow | `gen.py` parallel (threads 32-64, 400+ accounts par 64) — ek waqt me 64 register calls |
| Account generate hone ke baad likes bhi 429 | Likes JWT cache se chalte hain (login hi nahi hota) |

Tuning (env):
```
LIKE_CONCURRENCY=6     # 4 slow/normal, 8 tez (zyada 429 risk)
LIKE_GAP_MIN=0.25
LIKE_GAP_MAX=0.70
```

## API

| Method | Path | Body | Kaam |
|---|---|---|---|
| GET | `/api/like?mode=like` | — | live state (ok/fail/done/need_accounts) |
| POST | `/api/like/start` | `{target_uid, likes, region}` | batch shuru |
| POST | `/api/like/stop` | — | batch stop |
| POST | `/api/like/reset` | — | counters reset |
| POST | `/api/generate-accounts` | `{count, region, mode:"like"}` | accounts generate (like section) |
| GET | `/api/accounts?mode=like` | — | like section ke accounts |
| GET | `/api/logs?mode=like` | — | like section ke logs |

## Files

* `app/src/main/python/like_engine.py` — naya engine (batch, JWT cache, verify)
* `app/src/main/python/protocol.py` — `like_profile()`, `profile_int_map()`
* `app/src/main/python/ui_server.py` — `LIKE_CONTROLLER`, like routes
* `app/src/main/java/com/rushiapp/guild/LikeScreen.kt` — naya UI
* `MainActivity.kt` / `Prefs.kt` / `Api.kt` / `HomeScreen.kt` — section wiring

## Honest note

* Likes endpoint version ke saath badal sakta hai — app 3 candidate
  endpoints try karta hai aur log me kaunsa chala wo dikhata hai.
* FF likes counter profile par thodi der me update hota hai; verify line
  "profile me like counter badha" ya "abhi koi number nahi badha" bata deti hai.
* Guild join ki tarah yahan koi approval nahi hota — like seedha jaata hai.
