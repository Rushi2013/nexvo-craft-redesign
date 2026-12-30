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
