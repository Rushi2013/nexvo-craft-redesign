#!/usr/bin/env python3
"""NEXVO MODS — chunk runner (GitHub Actions / cron 24x7 ke liye).

Yahan koi UI nahi chahiye. Ye ek "chunk" ke liye:
  1. panel server 127.0.0.1 par boot karta hai (engine isi se chalta hai)
  2. chahe to naye accounts generate karta hai (GEN_COUNT)
  3. `runner.py` (craftland map farm) baar-baar chalata hai
  4. CHUNK_SECONDS poore hone par sab kuch clean band karke exit

GitHub Actions me har scheduled run ek chunk chalata hai; state (accounts.json)
runs ke beech artifact/machine par rehta hai — is liye process "band" hone ka
sawaal hi nahi aata, agla run wahin se continue karta hai.

Env
---
  CHUNK_SECONDS   kitni der chalna hai (default 19800 = 5h30m)
  PORT            panel port (default 8765, localhost only)
  NEXVO_DATA_DIR  accounts + logs (default ../data)
  GEN_COUNT       shuru me itne accounts generate karo (0 = nahi)
  GEN_REGION      IND / BD / ... (default IND)
  MAP_ROUNDS      runner.py kitni baar repeat ho (0 = jab tak time bache)
"""

import os
import signal
import subprocess
import sys
import threading
import time
import json
import urllib.request
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY_DIR = os.environ.get("NEXVO_PY_DIR") or os.path.join(ROOT, "app", "src", "main", "python")
WEB_DIR = os.environ.get("NEXVO_WEB_DIR") or os.path.join(ROOT, "web")
DATA_DIR = os.environ.get("NEXVO_DATA_DIR") or os.path.join(ROOT, "data")

os.environ.setdefault("NEXVO_DATA_DIR", DATA_DIR)
os.environ.setdefault("CRAFTLAND_JWT_AUTOCHECK", "0")
os.environ.setdefault("CRAFTLAND_USER", "admin")
os.environ.setdefault("CRAFTLAND_PASS", "craftland123")

sys.path.insert(0, PY_DIR)

CHUNK_SECONDS = int(os.environ.get("CHUNK_SECONDS") or 19800)
PORT = int(os.environ.get("PORT") or 8765)
GEN_COUNT = int(os.environ.get("GEN_COUNT") or 0)
GEN_REGION = os.environ.get("GEN_REGION") or "IND"
MAP_ROUNDS = int(os.environ.get("MAP_ROUNDS") or 0)
BASE = "http://127.0.0.1:%d" % PORT
USER = os.environ.get("CRAFTLAND_USER") or "admin"
PASS = os.environ.get("CRAFTLAND_PASS") or "craftland123"

_stop = threading.Event()
_runner = {"proc": None}


def log(*a):
    print(time.strftime("[%H:%M:%S]"), *a, flush=True)


def api(path, data=None, token=None, timeout=60):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(data).encode() if data is not None else None,
        method="POST" if data is not None else "GET",
        headers={"Content-Type": "application/json",
                 **({"X-Auth-Token": token} if token else {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "ignore") or "{}")


_tunnel = {"proc": None, "url": "", "log": None}


def start_tunnel():
    """Cloudflare quick tunnel — BINA account public HTTPS URL.

    `cloudflared tunnel --url http://127.0.0.1:PORT` ek random
    https://xxxx.trycloudflare.com URL deta hai. Isse panel internet se khul
    jata hai (GitHub runner ke andar se), koi Cloudflare login nahi chahiye.
    """
    if os.environ.get("TUNNEL", "1").strip().lower() in ("0", "false", "no", "off"):
        return ""
    import re
    import urllib.request
    binary = os.path.join(DATA_DIR, "cloudflared")
    try:
        if not os.path.exists(binary):
            log("cloudflared download...")
            urllib.request.urlretrieve(
                "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64",
                binary)
            os.chmod(binary, 0o755)
    except Exception as exc:
        log("cloudflared download fail:", str(exc)[:90])
        return ""
    try:
        fh = open(os.path.join(DATA_DIR, "tunnel.log"), "w+", encoding="utf-8")
        proc = subprocess.Popen([binary, "tunnel", "--no-autoupdate", "--url", BASE],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, bufsize=1)
    except Exception as exc:
        log("tunnel start fail:", str(exc)[:90])
        return ""
    _tunnel["proc"] = proc
    _tunnel["log"] = fh
    pat = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")
    t0 = time.time()
    while time.time() - t0 < 90 and not _stop.is_set():
        line = proc.stdout.readline() if proc.stdout else ""
        if not line:
            if proc.poll() is not None:
                break
            time.sleep(0.2)
            continue
        try:
            fh.write(line)
            fh.flush()
        except Exception:
            pass
        m = pat.search(line)
        if m:
            _tunnel["url"] = m.group(0)
            return m.group(0)
    return ""


def stop_tunnel():
    proc = _tunnel.get("proc")
    if proc and proc.poll() is None:
        try:
            proc.terminate()
            proc.wait(timeout=10)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
    _tunnel["proc"] = None


def publish_to_repo(url: str) -> None:
    """URL + login ko repo me PANEL_URL.txt par commit karo (Actions se).

    Isse URL kahin bhi se padha ja sakta hai (GitHub file) — log download ki
    zarurat nahi. Sirf Actions ke andar chalta hai (GITHUB_WORKSPACE set ho).
    """
    if os.environ.get("PUBLISH_URL_REPO", "1").strip().lower() in ("0", "false", "no", "off"):
        return
    root = os.environ.get("GITHUB_WORKSPACE") or ""
    if not root or not os.path.isdir(os.path.join(root, ".git")):
        return
    try:
        path = os.path.join(root, "PANEL_URL.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write("%s\n" % url)
            f.write("LOGIN: %s / %s\n" % (USER, PASS))
            f.write("AT: %s UTC\n" % time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()))
            f.write("NOTE: ye URL sirf is run ke chalne tak live hai.\n")
        run = lambda *a: subprocess.run(a, cwd=root, capture_output=True, timeout=60)
        run("git", "add", "PANEL_URL.txt")
        run("git", "-c", "user.name=nexvo-bot", "-c", "user.email=bot@users.noreply.github.com",
            "commit", "-m", "panel: live URL + login")
        run("git", "pull", "--rebase", "--quiet")
        out = run("git", "push", "--quiet")
        print("[i] PANEL_URL.txt push:", "ok" if out.returncode == 0 else out.stderr[-120:], flush=True)
    except Exception as exc:
        print("[i] PANEL_URL.txt push fail:", str(exc)[:100], flush=True)


def publish(url: str) -> None:
    """URL + login ko GitHub job summary me likho (user wahin se khol sakta hai)."""
    if not url:
        return
    lines = ["## NEXVO panel live", "", f"- URL: {url}", f"- Login: `{USER}` / `{PASS}`",
             "", "Panel sirf is chunk ke chalne tak live rahega (next run = naya URL)."]
    text = "\n".join(lines) + "\n"
    try:
        path = os.environ.get("GITHUB_STEP_SUMMARY")
        if path:
            with open(path, "a", encoding="utf-8") as f:
                f.write(text)
    except Exception:
        pass
    print("\n" + "=" * 60)
    print("  PANEL URL : " + url)
    print("  LOGIN     : " + USER + " / " + PASS)
    print("=" * 60, flush=True)


def login():
    for _ in range(40):
        try:
            j = api("/api/login", {"username": USER, "password": PASS}, timeout=10)
            if j.get("token"):
                return j["token"]
        except Exception:
            pass
        time.sleep(1.0)
    return ""


def generation(token):
    if GEN_COUNT <= 0:
        return
    try:
        j = api("/api/generate-accounts", {"count": GEN_COUNT, "region": GEN_REGION}, token)
        log("generate:", j.get("message"))
    except Exception as exc:
        log("generate fail:", str(exc)[:100])
        return
    t0 = time.time()
    while time.time() - t0 < 900 and not _stop.is_set():
        try:
            st = api("/api/progress", token=token)
        except Exception:
            st = {}
        gen = (st.get("gen") or st.get("generate") or {})
        done = int(gen.get("done") or 0)
        req = int(gen.get("requested") or 0)
        if req and done >= req and not gen.get("running"):
            log("generate done: %d/%d" % (done, req))
            return
        time.sleep(5)
    log("generate: time up (chunk continue)")


def start_runner():
    env = dict(os.environ)
    env["NEXVO_PANEL_BASE"] = BASE
    env["CRAFTLAND_USER"] = USER
    env["CRAFTLAND_PASS"] = PASS
    path = os.path.join(PY_DIR, "runner.py")
    fh = open(os.path.join(DATA_DIR, "maps_run.log"), "a", encoding="utf-8")
    proc = subprocess.Popen([sys.executable, path], cwd=PY_DIR, env=env,
                            stdout=fh, stderr=subprocess.STDOUT)
    _runner["proc"] = proc
    return proc


def stop_runner():
    proc = _runner.get("proc")
    if proc and proc.poll() is None:
        try:
            proc.terminate()
            proc.wait(timeout=20)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
    _runner["proc"] = None


def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    added = 0
    try:
        if os.path.exists(os.path.join(DATA_DIR, "accounts.json")):
            with open(os.path.join(DATA_DIR, "accounts.json"), "r", encoding="utf-8") as f:
                added = len(json.load(f) or [])
    except Exception:
        added = 0
    log("chunk start | accounts=%d | %d min | port %d" % (added, CHUNK_SECONDS // 60, PORT))

    import ui_server
    ui_server.BASE_DIR = WEB_DIR
    srv, port = None, PORT
    for _ in range(12):
        try:
            srv = ui_server.ReusableThreadingHTTPServer(("127.0.0.1", port),
                                                       ui_server.UIHandler)
            break
        except OSError:
            port += 1
    if srv is None:
        log("server start fail")
        return 2
    globals()["BASE"] = "http://127.0.0.1:%d" % port
    globals()["BASE"] = globals()["BASE"]
    threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.5},
                     daemon=True, name="chunk-http").start()
    log("panel:", BASE)

    def _sig(signum, frame):
        log("signal", signum, "-> clean stop")
        _stop.set()

    for s in (signal.SIGINT, signal.SIGTERM):
        try:
            signal.signal(s, _sig)
        except Exception:
            pass

    token = login()
    log("login:", "ok" if token else "FAIL")

    url = start_tunnel()
    if url:
        publish(url)
        publish_to_repo(url)
        log("tunnel:", url)
    else:
        log("tunnel: nahi bana (panel local 127.0.0.1:%d par hai)" % port)
    generation(token)

    t_start = time.time()
    rounds = 0
    while not _stop.is_set() and (time.time() - t_start) < CHUNK_SECONDS:
        if MAP_ROUNDS and rounds >= MAP_ROUNDS:
            log("map rounds complete:", rounds)
            break
        proc = start_runner()
        log("runner start pid=%d round=%d" % (proc.pid, rounds + 1))
        while proc.poll() is None and not _stop.is_set():
            if (time.time() - t_start) >= CHUNK_SECONDS:
                break
            proc.wait(timeout=5) if False else time.sleep(5)
        stop_runner()
        rounds += 1
        left = CHUNK_SECONDS - (time.time() - t_start)
        if left > 60 and not _stop.is_set():
            time.sleep(min(30, left))

    stop_runner()
    stop_tunnel()
    try:
        srv.shutdown()
        srv.server_close()
    except Exception:
        pass
    log("chunk end | rounds=%d | ran %d min" % (rounds, int((time.time() - t_start) // 60)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
