#!/data/data/com.termux/files/usr/bin/bash
# Termux (Android phone) par 24x7 panel — phone band hone tak chalta hai.
set -e
pkg update -y && pkg install -y python git
pip install --upgrade pip
pip install -r server/requirements.txt
export NEXVO_DATA_DIR="$HOME/nexvo-data"
export PORT=8765
export CRAFTLAND_JWT_AUTOCHECK=0
mkdir -p "$NEXVO_DATA_DIR"
termux-wake-lock 2>/dev/null || true
while true; do
  python server/panel_server.py || true
  echo "[i] crash — 5s baad restart"
  sleep 5
done
