"""Website ke extra pages (jaise /farm.html) serve karne wala handler.

ui_server.UIHandler sirf "/" aur "/static/*" deta hai; ye wrapper uske upar
/farm page add karta hai. Dono entry points (panel_server.py aur
chunk_runner.py) isi ko use karte hain — behaviour ek jaisa rahe.
"""
import os
import urllib.parse

WEB_PAGES = {"/farm": "farm.html", "/farm.html": "farm.html"}


def make_handler(ui_handler_cls, web_dir):
    class SiteHandler(ui_handler_cls):
        WEB_DIR = web_dir

        def do_GET(self):                       # noqa: N802 (http.server API)
            try:
                path = urllib.parse.urlparse(self.path).path
            except Exception:
                path = self.path
            name = WEB_PAGES.get(path)
            if name:
                self._serve_page(name)
                return
            super().do_GET()

        def _serve_page(self, name):
            full = os.path.join(self.WEB_DIR, name)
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

    return SiteHandler
