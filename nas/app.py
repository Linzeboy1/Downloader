import html, json, os, queue, re, shutil, subprocess, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

PASSWORD = os.environ.get("PASSWORD", "")
if len(PASSWORD) < 8 or PASSWORD == "verander-dit":
    raise SystemExit("Stel een eigen PASSWORD in van minstens 8 tekens.")
BASE = "/" + PASSWORD
jobs, todo = [], queue.Queue()


def worker():
    while True:
        job = todo.get()
        job["status"] = "bezig"
        cmd = ["yt-dlp", "--newline", "--embed-metadata", "-o", "/downloads/%(title).150B [%(id)s].%(ext)s"]
        if job["fmt"] == "mp3":
            cmd += ["-x", "--audio-format", "mp3", "--audio-quality", "192K"]
        else:
            cmd += ["-f", "bv*+ba/b", "--merge-output-format", "mp4"]
        try:
            if os.path.isfile("/config/youtube_cookies.txt"):
                # kopie, want yt-dlp schrijft in het cookiebestand
                shutil.copy("/config/youtube_cookies.txt", "/tmp/cookies.txt")
                cmd += ["--cookies", "/tmp/cookies.txt"]
            p = subprocess.Popen(cmd + ["--", job["url"]], stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, text=True, errors="replace")
            for line in p.stdout:
                m = re.match(r"\[download\]\s+([\d.]+)%", line)
                if m:
                    job["pct"] = float(m.group(1))
                else:
                    print(line, end="")
                    if line.startswith("ERROR:"):
                        job["fout"] = line.strip()[:200]
            ok = p.wait() == 0
        except Exception as e:
            print(e)
            ok = False
        job["status"] = "klaar" if ok else "mislukt"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def page(self):
        rows = "".join(f"<li>{j['status']}: {html.escape(j['url'])}</li>" for j in jobs[-10:])
        data = f"""<!doctype html><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Downloader</title>
<style>body{{font:18px system-ui;margin:16px;color-scheme:light dark}}
input,select,button{{font:inherit;width:100%;box-sizing:border-box;padding:14px;margin:6px 0}}
li{{word-break:break-all}}</style>
<h2>Downloader</h2><form method="post" action="{html.escape(BASE)}">
<input name="url" type="url" placeholder="Plak hier je link" required>
<select name="fmt"><option value="mp3">MP3</option><option value="mp4">MP4</option></select>
<button>Download naar NAS</button></form><ul>{rows}</ul>
<a href="{html.escape(BASE)}">Vernieuwen</a>""".encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == BASE + "/status":
            data = json.dumps(jobs[-10:]).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            return self.wfile.write(data)
        if self.path.split("?")[0] != BASE:
            return self.send_error(404)
        self.page()

    def do_POST(self):
        if self.path != BASE:
            return self.send_error(404)
        n = min(int(self.headers.get("Content-Length", 0)), 10000)
        f = parse_qs(self.rfile.read(n).decode("utf-8", "replace"))
        url = f.get("url", [""])[0].strip()
        if url.startswith(("http://", "https://")):
            job = {"url": url, "fmt": f.get("fmt", ["mp3"])[0], "status": "wacht"}
            jobs.append(job)
            todo.put(job)
        self.send_response(303)
        self.send_header("Location", BASE)
        self.end_headers()


threading.Thread(target=worker, daemon=True).start()
ThreadingHTTPServer(("0.0.0.0", 8765), Handler).serve_forever()
