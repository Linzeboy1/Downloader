"""Bediening vanaf je telefoon (zelfde wifi): downloaden naar de PC of de NAS."""
import html, json, secrets, socket, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

CFG = Path.home() / "downloader_telefoon.json"
PORT = 8765


def settings():
    try:
        c = json.loads(CFG.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        c = {"code": secrets.token_hex(4), "nas_map": r"\\openmediavault\downloads"}
        CFG.write_text(json.dumps(c, indent=2), encoding="utf-8")
    return c


def my_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def start(app, mp3_q, mp4_q, ranges_playlist):
    cfg = settings()
    base = "/" + cfg["code"]

    def add(url, fmt, folder):
        playlist = ranges_playlist(url)
        app.enqueue({
            "id": next(app._job_ids), "url": url, "folder": folder, "fmt": fmt,
            "quality": (mp3_q[1] if fmt == "mp3" else mp4_q[0])[1],
            "qlabel": (mp3_q[1] if fmt == "mp3" else mp4_q[0])[0],
            "merge": False, "playlist": playlist, "simulate": False, "verbose": False,
            "items": "", "trim": None, "tags": bool(app.cfg.get("tags", True)),
            "cookies": app.cfg.get("cookies_browser", ""), "title": url, "size": "",
            "status": "wait", "partial": False,
        })

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def page(self, msg=""):
            names = {"wait": "wacht", "busy": "bezig", "done": "klaar", "fail": "mislukt", "cancel": "gestopt"}
            rows = "".join(
                f"<li>{names.get(j['status'], j['status'])}: {html.escape(j['title'])}</li>"
                for j in list(app.queue)[-8:])
            body = f"""<!doctype html><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Downloader</title>
<style>body{{font:18px system-ui;margin:16px;color-scheme:light dark}}
input,select,button{{font:inherit;width:100%;box-sizing:border-box;padding:14px;margin:6px 0}}
li{{word-break:break-all}}</style>
<h2>Downloader</h2><p>{html.escape(msg)}</p>
<form method="post" action="{base}">
<input name="url" type="url" placeholder="Plak hier je link" required>
<select name="fmt"><option value="mp3">MP3</option><option value="mp4">MP4</option></select>
<button name="to" value="nas">Naar NAS</button>
<button name="to" value="pc">Naar PC</button>
</form><ul>{rows}</ul><a href="{base}">Vernieuwen</a>"""
            data = body.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if urlparse(self.path).path != base:
                return self.send_error(404)
            self.page()

        def do_POST(self):
            if self.path != base:
                return self.send_error(404)
            n = min(int(self.headers.get("Content-Length", 0)), 10000)
            f = parse_qs(self.rfile.read(n).decode("utf-8", "replace"))
            url = f.get("url", [""])[0].strip()
            fmt = "mp4" if f.get("fmt") == ["mp4"] else "mp3"
            if not url.startswith(("http://", "https://")):
                return self.page("Dat is geen geldige link.")
            to_nas = f.get("to") == ["nas"]
            folder = settings()["nas_map"] if to_nas else app.cfg["folder"]
            if not Path(folder).is_dir():
                return self.page(f"Map niet bereikbaar: {folder}")
            app.root.after(0, add, url, fmt, folder)
            self.page("Toegevoegd! Tik op Vernieuwen voor de status.")

    try:
        server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    except OSError as e:
        app.log(f"Telefoonbediening niet gestart: {e}", "info")
        return
    threading.Thread(target=server.serve_forever, daemon=True).start()
    address = f"http://{my_ip()}:{PORT}{base}"
    (Path.home() / "downloader_telefoon_adres.txt").write_text(address, encoding="utf-8")
    app.log(f"Telefoon: {address}")
