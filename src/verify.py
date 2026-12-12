"""Bitmiş MP4'ü gerçekten kontrol eder: açılıyor mu, ses var mı, boyut/süre doğru mu, tam çözülüyor mu, kareler boş değil mi."""
import json, re, subprocess

def _run(cmd, binary=False):
    return subprocess.run(cmd, capture_output=True, text=not binary)

def check(path, expected_dur=None):
    r = {"ok": False, "errors": []}
    p = _run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", path])
    if p.returncode: r["errors"].append("ffprobe açamadı"); return r
    j = json.loads(p.stdout); vs = [s for s in j["streams"] if s["codec_type"] == "video"]; au = [s for s in j["streams"] if s["codec_type"] == "audio"]
    if not vs: r["errors"].append("video akışı yok")
    if not au: r["errors"].append("ses akışı yok")
    dur = float(j["format"]["duration"]); r["duration"] = round(dur, 3)
    if vs:
        v = vs[0]; r["size"] = f"{v['width']}x{v['height']}"; r["vcodec"] = v["codec_name"]
        if (v["width"], v["height"]) != (1080, 1920): r["errors"].append("çözünürlük 1080x1920 değil")
        if v["codec_name"] != "h264": r["errors"].append("video codec h264 değil")
    if au:
        r["acodec"] = au[0]["codec_name"]
        if abs(float(au[0].get("duration", dur)) - dur) > 0.15: r["errors"].append("ses/görüntü süresi uyuşmuyor")
    if not 8 <= dur <= 180: r["errors"].append("süre aralık dışı")
    if expected_dur and abs(dur - expected_dur) > 0.1: r["errors"].append(f"süre beklenenden farklı ({dur} vs {expected_dur})")
    # tam çözme
    d = _run(["ffmpeg", "-v", "error", "-i", path, "-f", "null", "-"])
    if d.stderr.strip(): r["errors"].append("çözme hatası: " + d.stderr.strip()[:120])
    # ses seviyesi
    vd = _run(["ffmpeg", "-i", path, "-vn", "-af", "volumedetect", "-f", "null", "-"]).stderr
    mm = re.search(r"mean_volume: (-?[\d.]+) dB", vd); mx = re.search(r"max_volume: (-?[\d.]+) dB", vd)
    if mm:
        r["mean_volume_db"] = float(mm[1]); r["max_volume_db"] = float(mx[1]) if mx else None
        if float(mm[1]) < -40: r["errors"].append("ses neredeyse sessiz")
        if mx and float(mx[1]) > -0.05: r["errors"].append("ses kırpılıyor")
    else: r["errors"].append("ses seviyesi ölçülemedi")
    # kare parlaklığı (3 nokta)
    lum = []
    for f in (0.15, 0.5, 0.85):
        o = _run(["ffmpeg", "-v", "error", "-ss", f"{dur * f:.2f}", "-i", path, "-frames:v", "1", "-vf", "scale=64:112,format=gray", "-f", "rawvideo", "-"], binary=True)
        b = o.stdout
        lum.append(sum(b) / max(len(b), 1))
    r["frame_luma"] = [round(x, 1) for x in lum]
    if min(lum) < 6: r["errors"].append("kareler neredeyse siyah")
    r["ok"] = not r["errors"]
    return r

if __name__ == "__main__":
    import sys; print(json.dumps(check(sys.argv[1]), ensure_ascii=False, indent=1))
