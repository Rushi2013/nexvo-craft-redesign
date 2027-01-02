# NEXVO MODS — website (24x7 web panel)

Same engine (Python: `gen.py`, `engine.py`, `protocol.py`, `ui_server.py`) — bas ab
**server par** chalta hai, Android app ke andar nahi. Browser sirf remote control hai.

```
Browser (phone/laptop)  ──HTTPS──▶  server/panel_server.py  ──▶  gen.py / engine.py / protocol.py
   (UI band karo, koi farak nahi)       24x7 chalta hai              accounts.json + logs
```

---

## 1. Sabse pehle: "browser band karne par bhi chale" ka sach

| Tarika | Browser band / tab kill / phone off par chalta rahega? |
|---|---|
| Website (HTML/JS) only | ❌ tab band = code band |
| PWA + Service Worker | ❌ OS background me kill kar deta hai |
| **Cloudflare Workers / Cron Trigger** | ❌ (neeche wajah) |
| **Website + apna server (ye setup)** | ✅ engine server par chalta hai |
| GitHub Actions cron | ⚠️ 6 h/job limit, schedule se chunked kaam |
| Termux (phone) | ✅ par phone on rehna chahiye |

### Cloudflare ke baare me seedhi baat
- **Cloudflare Workers**: V8 isolates hain — **UDP socket nahi khul sakta**, `threads` nahi,
  CPU limit (free 10 ms/request, paid 30 s) aur memory 128 MB. Is engine ko **TCP MATCH-START +
  UDP session + ping/ACK** chahiye → Workers par **nahi chalega**. Cron Trigger bhi sirf ek
  chhota Worker chalata hai, 24x7 process nahi rakhta.
- **Cloudflare Tunnel + Access**: ✅ yahi use karo — tunnel tumhare server/PC/phone par chalta hai
  aur use public HTTPS URL de deta hai. Isse browser kahin se khul jayega, aur process
  server par 24x7 chalta rahega. (Tumhara Telegram bot bhi isi tarah kisi machine par chal raha tha.)
- Cloudflare par **TLS/domain/DDoS protection** free milta hai — engine ke liye machine chahiye.

---

## 2. Local chalao (test)

```bash
pip install -r server/requirements.txt
PORT=8765 python3 server/panel_server.py
# open http://127.0.0.1:8765   (login: admin / craftland123)
```

Env:

| Var | Default | Kaam |
|---|---|---|
| `PORT` | 8765 | listen port |
| `HOST` | 0.0.0.0 | bind address |
| `NEXVO_DATA_DIR` | `./data` | accounts.json + logs |
| `CRAFTLAND_USER` / `CRAFTLAND_PASS` | admin / craftland123 | panel login (**badal lo**) |
| `CRAFTLAND_JWT_AUTOCHECK` | **0** | 1 = purana third-party JWT API (uid+password bahar jata hai — OFF rakho) |

---

## 3. 24x7 kaise chalta rahega

### A) VPS / Oracle Cloud Always-Free VM (recommended, free tier available)
```bash
sudo adduser --system --group nexvo
sudo mkdir -p /opt/nexvo && sudo chown nexvo: /opt/nexvo
# repo /opt/nexvo me clone karo, phir:
sudo -u nexvo pip3 install -r /opt/nexvo/server/requirements.txt
sudo cp /opt/nexvo/deploy/nexvo-panel.service /etc/systemd/system/
sudo nano /etc/systemd/system/nexvo-panel.service   # CRAFTLAND_PASS badlo
sudo systemctl daemon-reload
sudo systemctl enable --now nexvo-panel
sudo systemctl status nexvo-panel     # auto-restart on crash
```
`Restart=always` — crash, reboot, SSH band, browser band: sab par chalta rahega.

### B) Docker
```bash
docker build -t nexvo-panel .
docker run -d --name nexvo -p 8765:8765 \
  -e CRAFTLAND_PASS='StrongPass123' \
  -v nexvo-data:/data --restart unless-stopped nexvo-panel
```

### C) Ghar ke PC / laptop par + Cloudflare Tunnel (free public URL)
```bash
cloudflared tunnel login
cloudflared tunnel create nexvo
cloudflared tunnel route dns nexvo panel.yourdomain.com
cp deploy/cloudflared-config.yml ~/.cloudflared/config.yml   # tunnel id edit karo
sudo cloudflared service install      # PC chalu rehna chahiye
```

### D) Termux (Android phone)
```bash
bash deploy/start-termux.sh           # wake-lock + auto-restart loop
```
Phone off = band; isliye 24x7 ke liye VPS better.

---

## 4. Panel me kya hai
- **Auto Account Generator** — count (10/25/50/100/500), region, map code, threads
- **Accounts** — cards, search, per-account start/stop, delete, import/export JSON (`uid`+`password`)
- **Start / Control** — map code, bot count, match time, start/stop
- **Logs** — live (`/api/logs?since=`)
- **Settings** — theme, region, proxy file
- **Like Bots** — target in-game UID + 10-multiples chips (`/api/like/*`)

## 5. Security (zaroor padho)
- `data/accounts.json` me plain credentials hote hain → **git me kabhi commit nahi** (`.gitignore` me `data/` added).
- Public URL par **strong password** + Cloudflare Access lagao.
- `CRAFTLAND_JWT_AUTOCHECK=0` default hai — purana API tumhare accounts ke uid+password
  `ff-jwt-api.lovable.app` ko bhejta tha, ab band.

---

## 6. 24x7 ke 3 pakke raaste (jo repo me already hain)

| Raasta | Kitna 24x7 | Kharcha | File |
|---|---|---|---|
| **VPS / Oracle Always-Free + systemd** | 100% (crash/reboot par auto-restart) | ₹0–500/mo | `deploy/setup-vps.sh` |
| **GitHub Actions chunk runner** | ~lagbhag continuous (5h25m chunk, har 5 ghante) | ₹0 (public repo) | `.github/workflows/panel-24x7.yml` + `server/chunk_runner.py` |
| **Cloudflare Worker cron watchdog** | engine nahi chalata; panel ko jagata hai + Telegram alert + GitHub dispatch | ₹0 | `deploy/cloudflare/worker.js` |

### 6.1 VPS (recommended — asli 24x7)
```bash
sudo bash deploy/setup-vps.sh
# output me random panel password aata hai; phir Cloudflare Tunnel se public URL
```

### 6.2 GitHub Actions chunk runner
1. Repo **public** karo (free unlimited minutes; private = 2000 min/mo).
2. `Settings → Secrets → Actions` me: `STATE_KEY` (lamba random), `CRAFTLAND_PASS` (optional).
3. Chalu ho jayega: `cron "0 */5 * * *"` → job ~5h25m chalti hai → agla run resume karta hai.
4. Accounts `data/` me rehte hain, har run ke baad **AES-256 encrypted artifact** me save hote hain
   (public repo me plain credentials kabhi nahi jaate).
5. Manual start: `Actions → panel-24x7 → Run workflow`.

Limit: GitHub scheduled cron kabhi 5–20 min late ho sakta hai; concurrency group ki wajah se
do jobs overlap nahi karte, is liye beech me chhota gap aa sakta hai — "lagbhag 24x7".
Bilkul zero-gap chahiye to VPS.

### 6.3 Cloudflare Worker (cron) — tumhare Telegram bot wala pattern
- Worker `cron "*\/5 * * * *"` par: panel ko **ping** (free host sleep se bachao),
  **down ho to Telegram alert**, aur chahe to **GitHub workflow dispatch** (GitHub ke
  cron se zyada time-punctual).
- Worker ke andar engine **nahi** chalega: V8 isolate me **UDP socket, threads, 128 MB+ RAM**
  nahi milti. Isi liye Telegram bot chal gaya tha (stateless HTTP polling) par ye bot nahi chalega.
- Deploy: `deploy/cloudflare/worker.js` paste + variables (`PANEL_URL`, optional `TG_TOKEN`,
  `TG_CHAT`, `GH_TOKEN`, `GH_REPO`, `GH_WORKFLOW`) + Cron Trigger.

### 6.4 Free-host sleep se bachao
Render/Fly/Railway free plan 15 min idle par sleep karte hain — Worker cron ka ping
(`*\/5 * * * *`) unhe jagaye rakhta hai; phir bhi cold start possible hai. Pakka 24x7 = VPS.
