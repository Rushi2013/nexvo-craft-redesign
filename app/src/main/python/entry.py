"""Android entry point for the Nexvo Mods control center web UI.

Starts the project's own HTTP server (ui_server.py) on 127.0.0.1 so the app's
WebView can load it like a normal website.
"""

import threading
import traceback

_state = {"error": "", "port": 0, "started": False}
_lock = threading.Lock()


def start(preferred_port=8765, data_dir="", user_id="", expiry=""):
    import os
    if data_dir:
        try:
            os.makedirs(data_dir, exist_ok=True)
        except Exception:
            pass
        os.environ["NEXVO_DATA_DIR"] = data_dir
    if user_id:
        os.environ["NEXVO_USER_ID"] = str(user_id)
    if expiry:
        os.environ["NEXVO_EXPIRY"] = str(expiry)

    with _lock:
        if _state["started"]:
            return True
        _state["started"] = True

    def _run():
        try:
            import ui_server

            try:
                sys_stdout = ui_server.LogCapture(__import__("sys").stdout, ui_server.CONTROLLER)
                sys_stderr = ui_server.LogCapture(__import__("sys").stderr, ui_server.CONTROLLER)
                __import__("sys").stdout = sys_stdout
                __import__("sys").stderr = sys_stderr
            except Exception:
                pass

            srv = None
            port = int(preferred_port)
            last_err = None
            for _ in range(12):
                try:
                    srv = ui_server.ReusableThreadingHTTPServer(("127.0.0.1", port), ui_server.UIHandler)
                    break
                except OSError as e:
                    last_err = e
                    port += 1
            if srv is None:
                raise last_err if last_err else RuntimeError("no free port")

            _state["port"] = port
            print("[+] Nexvo Mods: http://127.0.0.1:%d" % port, flush=True)
            print("[+] Login: admin / craftland123", flush=True)
            srv.serve_forever()
        except Exception:
            _state["error"] = traceback.format_exc()

    threading.Thread(target=_run, daemon=True, name="nexvo-ui").start()
    return True


def reset():
    """Allow the Android layer to retry a failed start (called before a retry)."""
    with _lock:
        _state["started"] = False
        _state["error"] = ""
        _state["port"] = 0
    return True


def get_error():
    return _state["error"]


def get_port():
    return int(_state["port"])
