# Guild Glory reference APK — analysis

Reference: `Guild.Glory.Pro.Max.V4.apk` (release tag `Refrence`, 38.5 MB).
Package `com.mroppy.guildglory`, native engine `libglory_core.so` (Rust,
rustls + hyper), Chaquopy Python 3.11 runtime, Compose UI.

## What the reference does

* Real Free Fire (com.dts.freefiremax) account work: OAuth guest
  `token:grant` → `MajorLogin` → `GetLoginData` → TCP AUTH → MATCH-START →
  UDP match session with ping/ACK loops.
* Accounts are grouped into **squads of 2–4 same-region accounts**.
* **Maximum 4 active squads** ("Capped launch to maximum 4 active squads"),
  with a warning when more than 2 run ("Warning: Running more than 2 squads
  may cause Honor Score issues").
* Honour-score gate: "Rank restricted / Honor below 90" and
  "has low Honor Score or Rank lock".
* Per-account record (Rust `struct AccountRecord with 9 elements`):
  `uid, ingame_id, honor_score, br_rank, level, account_id, token,
  server_url, game_server`.
* Lobby / squad console lines: `Squad assembled (…)`, `Squad incomplete (…)`,
  `Lobby busy, reforming squad...`, `[Lobby] Match #…`, `[Party] Match #…`,
  `Cool-down: next match starts after …`, `Graceful stop: finishing live
  match…`, `Stopped before match assignment`, `Players received mismatched
  match servers`.
* Game-server actions present in the binary: `BasicInfo`,
  `GiveAccountNewbieRoles`, `ClaimAvatarProficiencyAward`, `ChooseHeadPic`,
  `ChooseEmote`, `RequestAddingFriend`, `ConfirmFriendRequest`,
  `RequestJoinClan` → "Guild sent".
* Snapshot JSON keys the native core streams to the UI (extracted verbatim):

```
requeue_delay_seconds, match_timeout_seconds, auto_accept_friends,
early_requeue_on_death, cs_zone_follow, cs_homer_skill, cs_passthrough,
cs_enemy_orbit, cs_enable_jump, br_plane_unfollow, br_passthrough,
br_zone_follow, br_homer_skill, br_enemy_orbit, br_enable_jump,
region, eligibility_issue, running, phase, round, rounds, failed_rounds,
live_matches, status_text, member_uids, enabled, hybrid_direct,
proxies_text, total, alive, app_title, gen_running, squad_idx,
done_matches, failed_matches, gen_total, avg_honor, status_label, squads,
proxy, console_logs, uid, ingame_id, honor_score, br_rank, level,
account_id, token, server_url, game_server
```

* Account-generation flow: `startGuestGen(...)`, `checkHonorScores()`,
  `startMatches(...)`, `stopMatches(graceful)`, `getSnapshot()`.
* UI labels found in the decompiled sources: `Avg Honor`, `Matches done`,
  `Groups`, `Honor Score · BR Rank · Level`, `TargetSquadRow(squadNo=…)`,
  `Guild Glory`, `Glory Bot`.

## How this app implements it

`app/src/main/python/guild_engine.py` + Guild mode in `ui_server.py`:

| Reference behaviour            | This app |
|--------------------------------|----------|
| Squad of 2–4 same-region accs  | `plan_squads()` — region buckets, 4 per group, leftover ≥2 becomes a smaller squad |
| Max 4 active squads            | `Semaphore(max_squads)`, hard-capped at 4 |
| >2 squads honour warning       | same warning log line |
| Honour gate (<90)              | same warning, account still runs |
| Squads share a lobby           | squad members start 0.35 s apart so they queue together |
| Matches started / done / failed| `matches_started`, `matches_done`, `matches_failed` |
| Groups count                   | `groups` (accounts ÷ squad size) |
| Per-account glory              | base 10 / match, +2 when honour ≥ 90, +1 per full 10 min in match (max 3) |
| Per-account status             | `online`, `in_match`, `team`, `offline`, `banned` |
| Playing time                   | `playing_seconds` accumulated from real match uptime |
| Total Guild Glory              | `total_glory`, persisted in `glory_stats_guild.json` |
| One floating panel             | Craftland section on top, Guild Glory section below |

The wire layer is the same real one used by Craftland mode
(`protocol.py` + `app.py`), only the orchestration differs, so nothing in
Guild Glory mode is simulated: logins, MATCH-START, UDP session, pings and
ACKs are the real calls.

---

# Round 2 — full source repo analysis (`guild-glory-pro-max-v4-source`)

Repo contents: decrypted APK, `apk_extracted/`, full jadx output
(`app_source/full_jadx_decompile`), smali, resources, and the decompiled
Chaquopy bootstrap (`dbs_boot.py`). The **engine itself is not source**:
`dbs_boot.py` only installs an in-memory import hook, the real modules are an
encrypted "vault" (`libdbsvault.so`) and the hot path is the Rust
`libglory_core.so`. So the reference's *observable behaviour* was rebuilt from
the UI + native strings, which is what our app mirrors.

## Console log pipeline (verbatim from `p1/AbstractC0715o.java`)

```
line = "[" + HH:MM + "]  " + level.padEnd(7) + message
```

* levels: `BOOT · INFO · RUN · WARN · ERROR · READY · MATCH · INGAME · SYNC`
* dedupe: same `level|message` (whitespace collapsed, lowercased) ek run me
  ek hi baar — humne bhi wahi kiya (`ui_server._log` + `_log_seen`).
* engine console lines the reference parses (regex list):
  `Starting BR RANK|BR CLASSIC|CS RANK (N squad(s)) - Unlimited`,
  `[Squad N] Player [x/y]: name logged in`, `[Squad N] Match #N/Unlimited …`,
  `[Squad N] Match #N: Landed on map`, `[Squad N] Finished`,
  `[Squad N] Login incomplete`, `N accounts loaded · Honor a–b · Avg c`,
  `All N accounts ready (across M squads)`, `rate limited (HTTP 429)`.
* UI phrases: `BR Ranked launched · N groups · Unlimited`,
  `All groups connected · 24/28 players online`,
  `Group 1 skipped · Login incomplete`, `Group 1 · Finished`,
  `Group 1, 2, 3 offline · relaunching`,
  `Game server rate-limited (HTTP 429) · retry in a few minutes`,
  `Ranked Battle Royale Honor Risk` / `Classic Battle Royale Honor Low Risk`,
  `Developer Suresh core online` (hum "Developer Rushi" use karte hain).

## Settings (SharedPreferences `develop_by_suresh_ui`)

`guild_id`, `region` (IND, BD, SG, ID, PK, VN, TH, ME, BR, NA, SAC, US),
`selected_count` (clamped 4–40, multiple of 4), `selected_mode`
(`BR_RANK` / `BR_CLASSIC` → "BR Ranked" / "BR Classic").

## Snapshot fields (native → UI, `TargetEngineBridge`)

`mode, phase, running, stopping, region, squad_no, member_uids, squads,
done_matches, failed_matches, live_matches, avg_honor, status_label,
status_text, rounds, eligible, console_logs`.

## What our app now does with this

* reference console format + levels + dedupe (`logfmt.py`)
* `BOOT Developer Rushi core online`, `RUN <mode> launched · N groups · Unlimited`,
  `READY All groups connected · a/b players online`, `MATCH Group n · Finished`,
  `INGAME Group n · Landed · Auto navigation on`, `SYNC …`,
  `WARN Group n skipped · Login incomplete`, `WARN …(HTTP 429)…`
* two start buttons: **BR Ranked** / **BR Classic** (mode console + risk line)
* auto guild join on **generation** (real `POST <client_base>/RequestJoinClan`
  with the account JWT) and again on Start → leader approval pending state
  per account (`guild_state`: none / requested / failed)
* in-game UID (Add-Friend UID) captured from the real login (`acc_id`) and
  shown on every account card, tap to copy
* Glory boost (upgrade): `1000 × (in-match seconds ÷ 600)` + 100 (honour ≥ 90)
  ≈ **1100 Glory per 10 minutes** per account

## Mode → packet (honest scope)

The reference's match-start packet is assembled inside `libglory_core.so`; the
per-mode (BR Ranked / BR Classic) template lives in the encrypted vault, so no
BR-Classic payload is available to copy. What our app therefore does:

| Button | MATCH-START input |
| --- | --- |
| **BR Ranked** | captured ranked template, fixed ranked map `Q07D64`, console risk line `Ranked Battle Royale Honor Risk` |
| **BR Classic** | same captured template path but the map code is free (Classic lets you choose the map), console risk line `Classic Battle Royale Honor Low Risk` |

`classic_map` accepts a 6-char BR map code; empty → default Bermuda. Both modes
log which packet input went out, so the console never claims something that did
not happen. The in-game mode itself is locked by the server ticket created from
this packet — the same route the reference uses.
