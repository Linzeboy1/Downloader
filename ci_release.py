"""
Hulpscript voor de GitHub-workflow .github/workflows/auto-release.yml.
De workflow bouwt elke week automatisch een nieuwe versie van Downloader met de nieuwste yt-dlp
en publiceert die als GitHub-release; de app haalt hem daarna zelf op via de updater.

Gebruik (door de workflow):
    python ci_release.py check            bepaalt of er gebouwd moet worden en met welk versienummer
    python ci_release.py patch 2.6.1      zet APP_VERSION in youtube_downloader.py
    python ci_release.py notes 2.6.1 2026.12.10   maakt release_notes.md (met sha256-regel)
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

SOURCE = Path("youtube_downloader.py")


def parse_ver(v):
    nums = [int(x) for x in re.findall(r"\d+", v or "")][:3]
    return tuple(nums + [0] * (3 - len(nums)))


def fmt_ver(t):
    return ".".join(str(x) for x in t)


def pypi_version(pkg="yt-dlp"):
    with urllib.request.urlopen(f"https://pypi.org/pypi/{pkg}/json", timeout=30) as r:
        return json.load(r)["info"]["version"]


def last_release():
    """(tag zonder v, yt-dlp-versie waarmee die release is gebouwd) of (None, None) als er nog geen release is."""
    r = subprocess.run(["gh", "release", "view", "--json", "tagName,body"], capture_output=True, text=True)
    if r.returncode != 0:
        return None, None
    d = json.loads(r.stdout)
    m = re.search(r"(?im)^yt-dlp:\s*([\w.]+)\s*$", d.get("body") or "")
    return str(d["tagName"]).lstrip("vV"), (m.group(1) if m else None)


def decide(file_ver, last_tag, last_ytdlp, latest_ytdlp, force=False):
    """Geeft (moet er gebouwd worden, nieuw versienummer) terug."""
    fv = parse_ver(file_ver)
    lv = parse_ver(last_tag) if last_tag else None
    if lv is None or fv > lv:
        new = fv  # er is nog geen release, of je hebt in de broncode zelf een hoger nummer gezet
    else:
        new = (lv[0], lv[1], lv[2] + 1)
    need = bool(force) or lv is None or fv > lv or last_ytdlp != latest_ytdlp
    return need, fmt_ver(new)


def write_output(**kv):
    line = "".join(f"{k}={v}\n" for k, v in kv.items())
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(line)
    print(line.strip())


def cmd_check():
    file_ver = re.search(r'APP_VERSION\s*=\s*"([0-9.]+)"', SOURCE.read_text(encoding="utf-8")).group(1)
    latest = pypi_version()
    tag, last_ytdlp = last_release()
    need, new = decide(file_ver, tag, last_ytdlp, latest, os.environ.get("FORCE", "").lower() == "true")
    print(f"bestand: {file_ver} | laatste release: {tag} (yt-dlp {last_ytdlp}) | nieuwste yt-dlp: {latest}")
    write_output(build=str(need).lower(), version=new, ytdlp=latest)


def cmd_patch(version):
    s = SOURCE.read_text(encoding="utf-8")
    s2, n = re.subn(r'(APP_VERSION\s*=\s*")[0-9.]+(")', rf"\g<1>{version}\g<2>", s, count=1)
    if n != 1:
        raise SystemExit("APP_VERSION niet gevonden")
    SOURCE.write_text(s2, encoding="utf-8")
    print("APP_VERSION =", version)


def cmd_notes(version, ytdlp, exe="Downloader-Setup.exe"):
    own = Path(f"RELEASE_NOTES_v{version}.md")
    if own.exists():
        body = own.read_text(encoding="utf-8-sig").strip()
    else:
        body = (f"Automatische update met de nieuwste yt-dlp ({ytdlp}), zodat downloaden weer werkt "
                f"als YouTube of een andere site iets heeft veranderd.\n\n---\n\n"
                f"Automatic update with the latest yt-dlp ({ytdlp}), so downloading keeps working "
                f"when YouTube or another site changes something.")
    sha = hashlib.sha256(Path(exe).read_bytes()).hexdigest()
    Path("release_notes.md").write_text(f"{body}\n\nyt-dlp: {ytdlp}\nsha256: {sha}\n", encoding="utf-8")
    print("release_notes.md gemaakt, sha256:", sha)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "check":
        cmd_check()
    elif cmd == "patch" and len(sys.argv) > 2:
        cmd_patch(sys.argv[2])
    elif cmd == "notes" and len(sys.argv) > 3:
        cmd_notes(sys.argv[2], sys.argv[3])
    else:
        raise SystemExit(__doc__)
