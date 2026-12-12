"""Tek bir videoyu uçtan uca üretir: metin -> ses -> zaman çizelgesi -> kareler + müzik -> MP4 -> doğrulama."""
import json, os, random, subprocess, sys, time, wave
import numpy as np
import render, music, tts, verify
from trtext import speak_prep

SR = 44100; FPS = render.FPS
LET = ["a", "be", "ce"]
ORD = ["Birinci", "İkinci", "Son"]
LVL = {"kolay": "kolay", "orta": "orta seviye", "zor": "zor"}
CLOSING = "Kaç soruyu doğru bildin? Sonucunu yorumlara yaz ve yeni sorular için takip etmeyi unutma!"
MAX_PREF = float(os.environ.get("MAX_PREF_SEC", "60"))    # tercih edilen süre
MAX_HARD = float(os.environ.get("MAX_HARD_SEC", "90"))    # bunun üstünde video reddedilir

def chunk_caption(text, t0, dur):
    words = text.split(); chunks = []; cur = []
    for w in words:
        cur.append(w)
        if len(cur) >= 6 or w.endswith(("!", "?", ".")): chunks.append(" ".join(cur)); cur = []
    if cur: chunks.append(" ".join(cur))
    tot = sum(len(c) for c in chunks); out = []; t = t0
    for c in chunks:
        d = dur * len(c) / tot; out.append((t, t + d, c)); t += d
    return out

def build_clips(qs, voice, with_fact):
    """Her konuşma parçasının (görünen metin, okunacak metin, ses dizisi) listesini döndürür."""
    def say(disp, spoken):
        return dict(disp=disp, wav=voice.say(speak_prep(spoken)))
    clips = {"intro": say("Merhaba! Üç soruluk bilgi yarışması başlıyor. Hazır mısın?", "Merhaba! Üç soruluk bilgi yarışması başlıyor. Hazır mısın?")}
    for i, q in enumerate(qs):
        qtxt = f"{ORD[i]} soru, {LVL[q['level']]}! "
        clips[f"q{i}"] = say(qtxt + q["q"], qtxt + q.get("sq", q["q"]))
        so = q.get("so", q["opts"])
        clips[f"o{i}"] = say("A: " + q["opts"][0] + "  B: " + q["opts"][1] + "  C: " + q["opts"][2],
                             f"{LET[0]}, {so[0]}. {LET[1]}, {so[1]}. {LET[2]}, {so[2]}.")
        clips[f"c{i}"] = say("Süre başlıyor!", "Süre başlıyor!")
        ans = q["opts"][q["ans"]]; sa = so[q["ans"]]
        fact = (" " + q["fact"]) if with_fact else ""
        clips[f"r{i}"] = say(f"Doğru cevap {'ABC'[q['ans']]}: {ans}!{fact}", f"Doğru cevap {LET[q['ans']]}: {sa}!{fact}")
    clips["outro"] = say(CLOSING, CLOSING)
    return clips

def dur(c): return len(c["wav"]) / SR

def timeline(qs, clips, cd):
    t = 0.0; TL = dict(q=[], caps=[], audio=[])
    def place(key, t0, lead=0.1):
        c = clips[key]; TL["audio"].append((t0 + lead, c["wav"]))
        TL["caps"] += chunk_caption(c["disp"], t0 + lead, dur(c))
    d = max(2.8, dur(clips["intro"]) + .35); TL["intro"] = (0, d); place("intro", 0); t = d
    for i, q in enumerate(qs):
        Q = dict(data=q); a = dur(clips[f"q{i}"]) + .4; Q["tq"] = (t, t + a); place(f"q{i}", t); t += a
        a = max(2.4, dur(clips[f"o{i}"]) + .35); Q["to"] = (t, t + a); place(f"o{i}", t); t += a
        Q["tc"] = (t, t + cd)
        TL["audio"].append((t + .05, clips[f"c{i}"]["wav"])); t += cd
        a = max(3.0, dur(clips[f"r{i}"]) + .45); Q["tr"] = (t, t + a); place(f"r{i}", t); t += a
        TL["q"].append(Q)
    d = dur(clips["outro"]) + .7; TL["outro"] = (t, t + d); place("outro", t); t += d
    TL["dur"] = np.ceil(t * FPS) / FPS
    return TL

def mix_audio(TL, seed, path):
    D = TL["dur"]; m = music.music(D, seed)
    for Q in TL["q"]:
        music.whoosh(m, Q["tq"][0] - .05)
        n = int(round(Q["tc"][1] - Q["tc"][0]))
        for j in range(n): music.tick(m, Q["tc"][0] + j, last=(j == n - 1))
        music.ding(m, Q["tr"][0]); music.whoosh(m, Q["tr"][0], .4, .25)
    music.whoosh(m, TL["outro"][0] - .05); music.ding(m, TL["outro"][0] + .5, (67, 71, 74, 79), .09)
    N = m.N; voice = np.zeros(N)
    for t, w in TL["audio"]:
        i = int(t * SR); w = w[: max(0, N - i)]; voice[i:i + len(w)] += w
    voice /= max(np.abs(voice).max(), 1e-6) / 0.9
    env = np.abs(voice); env = np.convolve(env, np.ones(2205) / 2205, "same")
    from scipy.signal import lfilter
    env = lfilter([0.002], [1, -0.998], env); duck = 1 - .55 * np.clip(env / .15, 0, 1)
    fo = int(.6 * SR); fade = np.ones(N); fade[-fo:] = np.linspace(1, 0, fo); fade[:int(.03 * SR)] = np.linspace(0, 1, int(.03 * SR))
    L = (m.L * duck * .75 + voice * .95) * fade; R = (m.R * duck * .75 + voice * .95) * fade
    st = np.stack([L, R], 1); st /= max(1, np.abs(st).max() / .95)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype("<i2").tobytes())

def render_video(TL, seed, wav, out):
    render.setup(TL, seed); n = int(round(TL["dur"] * FPS))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{render.W}x{render.H}", "-r", str(FPS), "-i", "-",
           "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
           "-frames:v", str(n), "-t", f"{TL['dur']:.3f}", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n): p.stdin.write(render.frame(i).tobytes())
    p.stdin.close()
    if p.wait() != 0: raise RuntimeError("ffmpeg başarısız")

def produce(no, qs, out_path, work_dir, model_dir="models"):
    seed = no * 7919 + 13; rng = random.Random(seed)
    voice = tts.make_voice(rng, model_dir)   # NoVoice fırlatabilir
    best = None
    for cd, fact in ((5, True), (4, True), (4, False)):
        clips = build_clips(qs, voice, fact); TL = timeline(qs, clips, cd); best = (TL, clips, cd, fact)
        if TL["dur"] <= MAX_PREF: break
    TL, clips, cd, fact = best
    if TL["dur"] > MAX_HARD: raise RuntimeError(f"video çok uzun: {TL['dur']:.1f}s")
    os.makedirs(work_dir, exist_ok=True); wav = os.path.join(work_dir, f"mix_{no}.wav")
    mix_audio(TL, seed, wav); render_video(TL, seed, wav, out_path)
    rep = verify.check(out_path, expected_dur=TL["dur"])
    meta = dict(no=no, file=os.path.basename(out_path), duration=round(TL["dur"], 2), countdown=cd, fact=fact, voice=voice.label,
                theme=render.TH["brand"], questions=[q["id"] for q in qs], verify=rep)
    title = f"{qs[0]['cat']}, {qs[1]['cat']} ve {qs[2]['cat']} | 3 Soruluk Bilgi Yarışması #Shorts"
    meta["youtube"] = dict(title=title[:100], description="3 soruluk Türkçe bilgi yarışması! Kaç tanesini bildin? Yorumlara yaz.\n#Shorts #bilgiyarışması #genelkültür",
                           tags=["shorts", "bilgi yarışması", "genel kültür", "quiz"])
    return meta
