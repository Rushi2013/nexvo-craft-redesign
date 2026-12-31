# Guild Glory: bots Craftland me kyun land kar rahe the (vc 47 fix)

## 1. Reference repo me BR match kaise start hota hai

Reference farm (`shababjkj-ctrl/Shababbababbabababbababbab`, `master.py`) me
do alag cheezein hain:

| Kaam | Function | Packet |
|---|---|---|
| BR (Battle Royale) search | `start_game_battle_royale()` (~line 1006) | `MainTeam.StartMatch`, outer **field 1 = 1** |
| Lone Wolf search | `start_game_lone_wolf()` (~line 983) | same schema, `main.field1=11`, `main.field2=43` |
| UDP match join | `build_match_startup_packets()` | `sv_frame(0x5A …)` with `mode_id, map_id` |

Packet ka decoded structure (hamare `parse_proto` se):

```
field 1            = 1                 -> match type = BATTLE ROYALE
field 2 (main)
  ├ 1  = map_id    (BR: 1, Lone Wolf: 11)
  ├ 2  = mode_id   (BR: 1, Lone Wolf: 43)
  ├ 7  = region_list[ {1: region, 2: code, 3: "EUROPE"}, … ]
  ├ 8  = 1
  ├ 12 = client_version { 8: "1.130.22" , … }
  └ 20 = repeated {1: id, 2: value} (match pool params)
```

Bhejne ka tarika: `AES(packet, key, iv)` → frame
`03 <region_byte> 00 <6 ASCII hex length> <cipher>`
(`region_byte`: BD = `0x19`, IND = `0x14`, baaki = `0x15`) — matlab **type
`0x03` = search**. Login/keepalive same hota hai jo hum already kar rahe hain
(`0214` heartbeat har ~8s).

Reference me **koi custom-room fallback nahi** hai — sirf yahi search packet.

## 2. Hamare app ka bug

Purana "BR ticket" ek **custom room (Craftland) capture** tha:

* outer field 1 = **51** → match type = *custom room / 1v1 one-tap*
* andar `map = "Q07D64"` (6-char room code)

Isi liye bots match me ghus to rahe the, lekin **Craftland / Creative 1v1
room** me — real BR me nahi. vc 46 me map field strip kiya tha, lekin
custom-room packet ko strip karne se matchmaking packet nahi banta: server
usko phir bhi "room join" hi padhta hai. Is liye **poora naya StartMatch
generate karna zaroori tha**, purana template patch karna kaafi nahi.

## 3. vc 47 me kya badla

1. `protocol.py` me real BR search template (`BR_SEARCH_HEX`) + patch helpers:
   * `br_search_payload(region, version)` — region_list ke region + client
     version (`1.135.2`) runtime par set hote hain (jaise real client karta hai)
   * `br_search_frame(payload, region, key, iv)` — `03 <region> 00 <hex len>`
     framing
2. `app.phase2_send_and_wait(...)` ab BR modes me pehle **search packet**
   bhejta hai (real matchmaking), `search_wait` (default 20s) tak response ka
   wait karta hai; tab bhi match na mile to hi purana custom-room ticket
   last-resort fallback ke roop me jaata hai (log me साफ likha aata hai).
3. Craftland section is code ko **chhoota bhi nahi** — wahan abhi bhi purana
   Craftland flow chalega (dono sections fully isolated).
4. Log/UX fixes: HTTP 0 (network/TLS), HTTP 429 (rate limit), "already in
   other clan", Honor Score estimate — sab honest Hinglish messages; join ke
   baad 10 min ka cooldown taaki 429 na lage.

## 4. Ranked vs Classic

Do modes ek hi BR search queue use karte hain (`mode_id = 1`), kyunki server
side ranked/classic allotment account ke rank/season se hota hai — packet me
alag "ranked" flag publicly verified nahi hai. Dono cases me **official BR
match** hi milta hai, Craftland/1v1 nahi. Farq sirf app ke label aur log
section ka hai.
