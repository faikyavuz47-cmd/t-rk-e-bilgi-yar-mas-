#!/usr/bin/env python3
"""Bilgisayar açıldığında yeni videoları GitHub Release'ten indirip 'Shorts N.mp4' adıyla yerel klasöre koyar.
Yalnızca standart kütüphane kullanır.
  python sync_local.py --repo KULLANICI/REPO --dir "~/Shorts"            # bir kez eşitle
  python sync_local.py --repo KULLANICI/REPO --dir "~/Shorts" --install  # her oturum açılışında otomatik çalıştır
Özel (private) repo ise GITHUB_TOKEN ortam değişkenine 'repo' okuma yetkili bir token koy."""
import argparse, json, os, re, shutil, subprocess, sys, urllib.request

def api(url, token):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "shorts-sync", **({"Authorization": f"Bearer {token}"} if token else {})})
    return urllib.request.urlopen(req, timeout=60)

def sync(repo, dest, token):
    dest = os.path.expanduser(dest); os.makedirs(dest, exist_ok=True)
    rel = json.load(api(f"https://api.github.com/repos/{repo}/releases/tags/shorts-videos", token))
    got = 0
    for a in rel["assets"]:
        m = re.fullmatch(r"Shorts-(\d+)\.(mp4|json)", a["name"])
        if not m: continue
        name = f"Shorts {m[1]}.{m[2]}" if m[2] == "mp4" else f"Shorts {m[1]}.meta.json"
        target = os.path.join(dest, name)
        if os.path.exists(target) and os.path.getsize(target) == a["size"]: continue
        req = urllib.request.Request(a["url"], headers={"Accept": "application/octet-stream", "User-Agent": "shorts-sync", **({"Authorization": f"Bearer {token}"} if token else {})})
        tmp = target + ".part"
        with urllib.request.urlopen(req, timeout=300) as r, open(tmp, "wb") as f: shutil.copyfileobj(r, f)
        os.replace(tmp, target); got += 1; print("indirildi:", name)
    print(f"Eşitleme bitti, yeni dosya: {got}")

def install(repo, dest):
    cmd = [sys.executable, os.path.abspath(__file__), "--repo", repo, "--dir", dest]
    if sys.platform.startswith("win"):
        subprocess.run(["schtasks", "/Create", "/F", "/SC", "ONLOGON", "/TN", "ShortsSync", "/TR", " ".join(f'"{c}"' for c in cmd)], check=True)
    elif sys.platform == "darwin":
        p = os.path.expanduser("~/Library/LaunchAgents/com.shorts.sync.plist")
        args = "".join(f"<string>{c}</string>" for c in cmd)
        open(p, "w").write(f'<?xml version="1.0"?><plist version="1.0"><dict><key>Label</key><string>com.shorts.sync</string><key>ProgramArguments</key><array>{args}</array><key>RunAtLoad</key><true/><key>StartInterval</key><integer>7200</integer></dict></plist>')
        subprocess.run(["launchctl", "load", p], check=True)
    else:
        line = "@reboot " + " ".join(cmd) + "\n0 */2 * * * " + " ".join(cmd) + "\n"
        cur = subprocess.run(["crontab", "-l"], capture_output=True, text=True).stdout
        subprocess.run(["crontab", "-"], input=cur + line, text=True, check=True)
    print("Otomatik eşitleme kuruldu.")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--repo", required=True); ap.add_argument("--dir", default="~/Shorts"); ap.add_argument("--install", action="store_true")
    a = ap.parse_args()
    if a.install: install(a.repo, a.dir)
    try: sync(a.repo, a.dir, os.environ.get("GITHUB_TOKEN"))
    except Exception as e: print("Eşitleme yapılamadı (internet/izin?):", e); sys.exit(0)
