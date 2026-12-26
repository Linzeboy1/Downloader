"""Stuur een link naar de downloader op de NAS thuis (via Tailscale of je eigen VPN)."""
import json, threading, urllib.parse, urllib.request
from pathlib import Path
from tkinter import messagebox, simpledialog

CFG = Path.home() / "downloader_thuis.json"


def send(app, pick=False):
    link = app.url.get().strip()
    try:
        address = json.loads(CFG.read_text(encoding="utf-8"))["adres"]
    except (OSError, ValueError, KeyError):
        address = ""
    if pick or not address:
        address = simpledialog.askstring(
            "Via thuis", "Adres van je NAS-downloader\n(http://100.x.x.x:8765/wachtwoord):",
            initialvalue=address, parent=app.root)
        if not address or not address.strip().startswith("http"):
            return
        address = address.strip()
        CFG.write_text(json.dumps({"adres": address}), encoding="utf-8")
    if not link.startswith(("http://", "https://")):
        messagebox.showwarning("Via thuis", "Plak eerst een link.", parent=app.root)
        return
    data = urllib.parse.urlencode({"url": link, "fmt": app.fmt.get()}).encode()

    def work():
        try:
            urllib.request.urlopen(address, data, timeout=15).read()
            text = "Verstuurd! Je NAS thuis downloadt nu."
        except Exception as e:
            text = f"NAS niet bereikt. Staat je VPN aan?\n{e}"
        app.root.after(0, lambda: messagebox.showinfo("Via thuis", text, parent=app.root))

    threading.Thread(target=work, daemon=True).start()
