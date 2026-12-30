# APK Analysis — Nexvo Mods (com.nexvo.craftland)

Source archive: `main_src.zip` (extracted to `main/`)
Decompiled with jadx 1.5.6; Python sources extracted from `assets/chaquopy/app.imy`.

## 1. Website

The APK is the **Nexvo Mods** Android app (package `com.nexvo.craftland`, version 5.9).

Primary control-plane website (live, verified):

```
https://nexvo-control-4x9q.web.zaka1.live
```

It serves:
- a small HTML control page (root `/`), and
- JSON API under `/api/collections/...` (Backend-Admin style "collections" API).

Telegram channel (used for licence/expiry/lock messages and the bot ping):

```
https://t.me/NexvoMods01
```

## 2. All endpoints (method + URL + purpose)

### 2.1 Control plane (https://nexvo-control-4x9q.web.zaka1.live)

| # | Method | Endpoint | Purpose | Source |
|---|---|---|---|---|
| 1 | GET | `/api/collections/nexvo_apps/records?perPage=50&sort=-updated&fields=app_key,expiry_date,expiry_title,expiry_msg,tg_link,button_text,lock,lock_title,lock_msg,announcement,active,updated` | Fetch remote app config (key, expiry, lock, announcement, tg link) | `java/com/nexvo/craftland/MainActivity.java` (`APP_CFG_URL`) |
| 2 | GET | `/api/collections/nexvo_config/records?perPage=1&sort=-updated&fields=expiry_date,expiry_title,expiry_msg,tg_link,button_text,lock,lock_title,lock_msg,announcement,updated` | Fetch remote licence config | `MainActivity.java` (`REMOTE_CFG_URL`) |
| 3 | GET | `/api/collections/nexvo_devices/records` | List device records | `MainActivity.java` (`DEV_COLL_URL`) |
| 4 | GET | `/api/collections/nexvo_devices/records?perPage=1&fields=id&filter=<URLEncoded device_id='...'>` | Look up own device record id | `MainActivity.java` |
| 5 | PATCH | `/api/collections/nexvo_devices/records/{id}` | Update device record | `MainActivity.java` |
| 6 | POST | `/api/collections/nexvo_devices/records` | Create device record | `MainActivity.java` |

### 2.2 Misc cloud services

| # | Method | Endpoint | Purpose | Source |
|---|---|---|---|---|
| 7 | GET | `https://api.ipify.org` | device IP lookup (Telegram ping report) | `MainActivity.java` |
| 8 | HEAD | `https://www.google.com/generate_204` | network-time sanity check | `MainActivity.java` (`fetchNetworkTime`) |
| 9 | POST | `https://api.telegram.org/bot<token>/sendMessage` (body: `{"chat_id":"...","text":"..."}`) | Telegram bot ping/report | `MainActivity.java` (`sendTelegramPing`) |
| 10 | GET | `https://ff-jwt-api.lovable.app/api/public/token` | JWT for game login (used by python `ui_server.py`) | `python/ui_server.py` (`JWT_API_URL`) |

### 2.3 Local control server (127.0.0.1:<port>, started by `entry.py`, UI at `http://127.0.0.1:<port>/`)

GET:
| Endpoint | Purpose |
|---|---|
| `/` , `/index.html` | serve web UI |
| `/maps` | serve maps page |
| `/api/license` | licence info |
| `/api/status` | controller status (+ generation state) |
| `/api/accounts` | list accounts |
| `/api/logs` | logs (query `since=`) |
| `/api/progress` | maps progress payload |
| `/api/qualified` | qualified entries |
| `/api/generate-accounts` | generation state |

POST:
| Endpoint | Purpose |
|---|---|
| `/api/login` | login (JSON `{username,password}`) |
| `/api/logout` | logout (header `X-Auth-Token`) |
| `/api/accounts` | set/add accounts (JSON list; `manual`/`skip_jwt` flag) |
| `/api/upload-accounts` | add accounts (JSON list) |
| `/api/workshop-like` | start workshop-like for map code(s) + optional uids/limit |
| `/api/control/start` | start maps runner |
| `/api/control/stop` | stop maps runner |
| `/api/blacklist-scan` | start blacklist scan (body `threads`) |
| `/api/purge-banned` | remove banned accounts |
| `/api/delete-all` | delete all accounts |
| `/api/generate-accounts` | start account generation (body `count`, `region`, `threads`) |
| `/api/generate-accounts/stop` | stop generation |
| `/api/account/start` | start an account (body uid + options) |
| `/api/account/stop` | stop an account |
| `/api/start` | start controller |
| `/api/stop` | stop controller |

### 2.4 Game protocol (third-party game APIs called by python protocol/gen code)

| Endpoint | Purpose |
|---|---|
| `https://loginbp.ppmainecoonghj.com/MajorLogin` | game login (credentials) |
| `https://{GETLOGIN_HOST}/SendWorkshopLike` | workshop-like action |
| `https://{GETLOGIN_HOST}/{path}` | generic login-host request |
| `https://100067.connect.garena.com/oauth/guest/token/grant` | Garena guest token |
| `https://client.ind.freefiremobile.com/SendWorkshopLike` | SendWorkshopLike on IN client |
| CDN update URLs (`.../live/ABHotUpdates/...`) | game client updates |
| `https://clientbp.freefiremobile.com`, `https://loginbp.freefiremobile.com`, `https://ffmconnect.ppmainecoonghj.com`, `https://clientbp.ppmainecoonghj.com` | game client/login hosts (region config) |

## 3. Summary

- Website: **https://nexvo-control-4x9q.web.zaka1.live**
- App's own Telegram: **https://t.me/NexvoMods01**
- The APK is a WebView + Chaquopy Python app: the WebView loads the local server UI (`python/index.html`), while the Android layer calls the control plane above.
