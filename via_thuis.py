"""Stuur een link naar de downloader op de NAS thuis (via Tailscale of je eigen VPN)."""
import json, threading, urllib.parse, urllib.request
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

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


def status(app):
    """Venster met de voortgang van de NAS, ververst elke 2 seconden."""
    try:
        address = json.loads(CFG.read_text(encoding="utf-8"))["adres"].rstrip("/")
    except (OSError, ValueError, KeyError):
        messagebox.showinfo("NAS-status", "Stel eerst het adres in: rechtsklik op Via thuis.", parent=app.root)
        return
    win = tk.Toplevel(app.root)
    win.title("NAS-status")
    win.geometry("520x320")
    head = ttk.Label(win, text="Verbinden...", padding=8)
    head.pack(anchor="w")
    bar = ttk.Progressbar(win, maximum=100)
    bar.pack(fill="x", padx=8)
    text = tk.Text(win, wrap="word", state="disabled")
    text.pack(fill="both", expand=True, padx=8, pady=8)

    def show(jobs, error):
        if not win.winfo_exists():
            return
        busy = next((j for j in jobs if j["status"] == "bezig"), None)
        pct = busy.get("pct", 0) if busy else 0
        bar["value"] = pct
        head["text"] = error or (f"Bezig: {pct:.0f}%" if busy else "Geen download bezig")
        lines = [f"{j['status']}: {j['url']}" + (f"\n   {j['fout']}" if j["status"] == "mislukt" and j.get("fout") else "")
                 for j in reversed(jobs)]
        text["state"] = "normal"
        text.delete("1.0", "end")
        text.insert("end", "\n".join(lines))
        text["state"] = "disabled"
        win.after(2000, poll)

    def fetch():
        try:
            with urllib.request.urlopen(address + "/status", timeout=10) as r:
                jobs, error = json.load(r), ""
        except Exception as e:
            jobs, error = [], f"NAS niet bereikt: {e}"
        app.root.after(0, show, jobs, error)

    def poll():
        if win.winfo_exists():
            threading.Thread(target=fetch, daemon=True).start()

    poll()
