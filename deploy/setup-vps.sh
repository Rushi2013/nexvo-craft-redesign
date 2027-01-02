#!/usr/bin/env bash
# NEXVO MODS — VPS par 24x7 panel (Ubuntu/Debian) — ek command me
#
#   sudo bash deploy/setup-vps.sh
#
# Ye karta hai: python venv + deps, /opt/nexvo me copy, systemd service
# (Restart=always -> crash/reboot/SSH band par bhi khud chalta rahega),
# aur ek random panel password generate karke print karta hai.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP_DIR=/opt/nexvo
DATA_DIR="$APP_DIR/data"
SVC=/etc/systemd/system/nexvo-panel.service

if [ "$(id -u)" != "0" ]; then echo "root se chalao: sudo bash $0"; exit 1; fi

command -v python3 >/dev/null || { apt-get update -y; apt-get install -y python3 python3-venv python3-pip; }
command -v rsync  >/dev/null || apt-get install -y rsync
command -v curl   >/dev/null || apt-get install -y curl

id nexvo >/dev/null 2>&1 || useradd --system --create-home --shell /usr/sbin/nologin nexvo

mkdir -p "$APP_DIR"
rsync -a --delete \
  --exclude '.git' --exclude 'data' --exclude '__pycache__' \
  "$REPO_DIR"/ "$APP_DIR"/

python3 -m venv "$APP_DIR/.venv"
"$APP_DIR/.venv/bin/pip" install --upgrade pip >/dev/null
"$APP_DIR/.venv/bin/pip" install -r "$APP_DIR/server/requirements.txt" >/dev/null

mkdir -p "$DATA_DIR"
chown -R nexvo:nexvo "$APP_DIR"

PANEL_PASS="${PANEL_PASS:-$(head -c 18 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 16)}"

cat > "$SVC" <<UNIT
[Unit]
Description=NEXVO MODS web panel (24x7 engine)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=nexvo
WorkingDirectory=$APP_DIR
Environment=PORT=8765
Environment=HOST=127.0.0.1
Environment=NEXVO_DATA_DIR=$DATA_DIR
Environment=CRAFTLAND_USER=admin
Environment=CRAFTLAND_PASS=$PANEL_PASS
Environment=CRAFTLAND_JWT_AUTOCHECK=0
Environment=PYTHONUNBUFFERED=1
ExecStart=$APP_DIR/.venv/bin/python $APP_DIR/server/panel_server.py
Restart=always
RestartSec=5
LimitNOFILE=65535

[Install]
WantedBy=multi-user.target
UNIT

systemctl daemon-reload
systemctl enable --now nexvo-panel
sleep 3
systemctl --no-pager --lines=0 status nexvo-panel || true

echo
echo "================================================================"
echo " NEXVO panel 24x7 chal raha hai (systemd: nexvo-panel)"
echo " Local test : curl -s -o /dev/null -w '%{http_code}\\n' http://127.0.0.1:8765/"
echo " Login      : admin / $PANEL_PASS"
echo " Data       : $DATA_DIR"
echo
echo " Public HTTPS URL (Cloudflare Tunnel):"
echo "   cloudflared tunnel login"
echo "   cloudflared tunnel create nexvo"
echo "   cloudflared tunnel route dns nexvo panel.yourdomain.com"
echo "   sudo cloudflared service install"
echo "================================================================"
