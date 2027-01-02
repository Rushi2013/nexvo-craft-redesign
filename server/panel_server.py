#!/usr/bin/env python3
"""NEXVO MODS — web panel server (24x7).

Ye wahi engine chalata hai jo Android APK ke andar Chaquopy par chalta tha
(gen.py, engine.py, protocol.py, ui_server.py). Farak sirf itna hai ki ab ye
kisi bhi Linux / Termux / Windows machine par ek **background service** ki
tarah chalta hai:

    browser band  ->  koi farak nahi
    tab minimise  ->  koi farak nahi
    Chrome se hata ->  koi farak nahi
    phone off     ->  koi farak nahi (engine server/PC par chalta hai)

Website sirf remote control hai; asli kaam server par hota hai.

Usage
-----
    python3 server/panel_server.py                # 0.0.0.0:8765
    PORT=9000 python3 server/panel_server.py
    NEXVO_DATA_DIR=/var/lib/nexvo PORT=8765 python3 server/panel_server.py

Env vars
--------
    PORT                     listen port (default 8765)
    HOST                     bind address (default 0.0.0.0)
    NEXVO_DATA_DIR           accounts.json / logs ka folder (default ./data)
    NEXVO_WEB_DIR            website folder (default ./web)
    NEXVO_PY_DIR             engine python folder (default app/src/main/python)
    CRAFTLAND_USER / PASS    panel login (default admin / craftland123)
    CRAFTLAND_JWT_AUTOCHECK  1 = purana third-party JWT API on (default 0 = off)
"""

import os
import signal
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

PY_DIR = os.environ.get("NEXVO_PY_DIR") or os.path.join(ROOT, "app", "src", "main", "python")
WEB_DIR = os.environ.get("NEXVO_WEB_DIR") or os.path.join(ROOT, "web")
DATA_DIR = os.environ.get("NEXVO_DATA_DIR") or os.path.join(ROOT, "data")

# ── env pehle set karo, kyunki ui_server import hote hi controllers ban jaate hain
os.environ.setdefault("NEXVO_DATA_DIR", DATA_DIR)
# Credential leak protection: purana JWT API har account ka uid+password ek
# third-party server (ff-jwt-api.lovable.app) ko bhejta tha. Default OFF.
os.environ.setdefault("CRAFTLAND_JWT_AUTOCHECK", "0")
os.environ.setdefault("CRAFTLAND_USER", "admin")
os.environ.setdefault("CRAFTLAND_PASS", "craftland123")

for _p in (PY_DIR, WEB_DIR):
    if _p and _p not in sys.path:
        sys.path.insert(0, _p)

if not os.path.isdir(PY_DIR):
    sys.exit("[!] engine folder nahi mila: %s" % PY_DIR)
if not os.path.isfile(os.path.join(WEB_DIR, "index.html")):
    sys.exit("[!] website nahi mili: %s/index.html" % WEB_DIR)

os.makedirs(DATA_DIR, exist_ok=True)

import ui_server  # noqa: E402  (engine + HTTP handler + controllers)

# Website isi folder se serve hogi
ui_server.BASE_DIR = WEB_DIR

PORT = int(os.environ.get("PORT") or 8765)
HOST = os.environ.get("HOST") or "0.0.0.0"
USER = os.environ.get("CRAFTLAND_USER") or "admin"
PASS = os.environ.get("CRAFTLAND_PASS") or "craftland123"


def _banner(port: int) -> None:
    line = "=" * 62
    print(line)
    print("  NEXVO MODS — web panel (24x7 engine)")
    print(line)
    print("  Panel   : http://%s:%d" % ("127.0.0.1" if HOST == "0.0.0.0" else HOST, port))
    print("  Data    : %s" % DATA_DIR)
    print("  Engine  : %s" % PY_DIR)
    print("  Login   : %s / %s" % (USER, PASS))
    if PASS == "craftland123":
        print("  [!] Default password hai — public URL par CRAFTLAND_PASS set karo")
    if os.environ.get("CRAFTLAND_JWT_AUTOCHECK", "0") != "1":
        print("  [i] Third-party JWT API OFF (credentials leak band)")
    print("  [i] Browser band karne se engine nahi rukta — ye process server par chalta hai")
    print(line)
    sys.stdout.flush()


import urllib.parse


class PanelHandler(ui_server.UIHandler):
    """UIHandler + website ke extra pages (farm.html) serve karta hai."""

    WEB_PAGES = {"/farm": "farm.html", "/farm.html": "farm.html"}

    def do_GET(self):                      # noqa: N802 (http.server API)
        try:
            path = urllib.parse.urlparse(self.path).path
        except Exception:
            path = self.path
        name = self.WEB_PAGES.get(path)
        if name:
            self._serve_page(name)
            return
        super().do_GET()

    def _serve_page(self, name: str) -> None:
        full = os.path.join(WEB_DIR, name)
        if not os.path.isfile(full):
            self.send_error(404, "Not found")
            return
        try:
            with open(full, "rb") as fh:
                body = fh.read()
        except OSError:
            self.send_error(500, "Read error")
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    srv = None
    port = PORT
    last = None
    for _ in range(20):          # port busy ho to agla try karo
        try:
            srv = ui_server.ReusableThreadingHTTPServer((HOST, port), PanelHandler)
            break
        except OSError as exc:   # pragma: no cover
            last = exc
            port += 1
    if srv is None:
        sys.exit("[!] server start nahi hua: %s" % last)

    _banner(port)

    def _stop(signum, frame):    # systemd / docker stop par clean exit
        print("\n[i] Signal %s — panel band ho raha hai (accounts safe hain)" % signum)
        threading.Thread(target=srv.shutdown, daemon=True).start()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            signal.signal(sig, _stop)
        except Exception:
            pass

    try:
        srv.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            srv.server_close()
        except Exception:
            pass
        print("[i] Panel band. Engine processes exit ho gaye.")


if __name__ == "__main__":
    main()
