
"""Tek bir videoyu uçtan uca üretir: metin -> ses -> zaman çizelgesi -> kareler + müzik -> MP4 -> doğrulama."""
import json
import os
import random
import subprocess
import wave

import numpy as np
import render
import music
import tts
import verify

from trtext import speak_prep

SR = 44100
FPS = render.FPS

LET = ["a", "be", "ce"]
ORD = ["Birinci", "İkinci", "Üçüncü", "Dördüncü", "Beşinci"]

LVL = {
    "kolay": "kolay",
    "orta": "orta seviye",
    "zor": "zor"
}

CLOSING = (
    "Kaç soruyu doğru bildin? Sonucunu yorumlara yaz "
    "ve yeni sorular için takip etmeyi unutma!"
)

MAX_PREF = 90.0
MAX_HARD = 95.0
COUNTDOWN = 3.0


class DurationTooLong(RuntimeError):
    """Eksiksiz seslendirmeyle 95 saniyeye sığmayan video."""
    def __init__(self, duration):
        self.duration = float(duration)
        super().__init__(
            f"Video {duration:.1f} saniye; "
            f"izin verilen üst sınır {MAX_HARD:.0f} saniye."
        )


def chunk_caption(text, t0, dur):
    words = text.split()
    chunks = []
    cur = []

    for w in words:
        cur.append(w)

        if len(cur) >= 6 or w.endswith(("!", "?", ".")):
            chunks.append(" ".join(cur))
            cur = []

    if cur:
        chunks.append(" ".join(cur))

    tot = sum(len(c) for c in chunks)

    if tot == 0:
        return []

    out = []
    t = t0

    for c in chunks:
        d = dur * len(c) / tot
        out.append((t, t + d, c))
        t += d

    return out


def build_clips(qs, voice, with_fact):
    """Konuşma parçalarını eksiksiz hazırlar."""

    def say(disp, spoken):
        audio = voice.say(speak_prep(spoken))

        if audio is None or len(audio) == 0:
            raise RuntimeError("Ses motoru boş ses üretti.")

        return dict(disp=disp, wav=audio)

    clips = {
        "intro": say(
            "Merhaba! Beş soruluk bilgi yarışması başlıyor. Hazır mısın?",
            "Merhaba! Beş soruluk bilgi yarışması başlıyor. Hazır mısın?"
        )
    }

    for i, q in enumerate(qs):
        qtxt = f"{ORD[i]} soru, {LVL[q['level']]}! "

        clips[f"q{i}"] = say(
            qtxt + q["q"],
            qtxt + q.get("sq", q["q"])
        )

        clips[f"o{i}"] = dict(
            disp=(
                "A: " + q["opts"][0]
                + "   B: " + q["opts"][1]
                + "   C: " + q["opts"][2]
            ),
            wav=np.zeros(1, dtype=np.float32)
        )

        clips[f"c{i}"] = say(
            "Süre başlıyor!",
            "Süre başlıyor!"
        )

        ans = q["opts"][q["ans"]]
        so = q.get("so", q["opts"])
        sa = so[q["ans"]]

        fact = (" " + q["fact"]) if with_fact else ""

        clips[f"r{i}"] = say(
            f"Doğru cevap {'ABC'[q['ans']]}: {ans}!{fact}",
            f"Doğru cevap {LET[q['ans']]}: {sa}!{fact}"
        )

    clips["outro"] = say(CLOSING, CLOSING)

    return clips


def dur(c):
    return len(c["wav"]) / SR


def timeline(qs, clips, cd):
    t = 0.0
    TL = dict(q=[], caps=[], audio=[])

    def place(key, t0, lead=0.1):
        c = clips[key]

        if len(c["wav"]) > 1:
            TL["audio"].append((t0 + lead, c["wav"]))

        TL["caps"] += chunk_caption(
            c["disp"],
            t0 + lead,
            max(dur(c), 0.01)
        )

    d = max(2.8, dur(clips["intro"]) + 0.35)

    TL["intro"] = (0, d)
    place("intro", 0)

    t = d

    for i, q in enumerate(qs):
        Q = dict(data=q)

        a = dur(clips[f"q{i}"]) + 0.4

        Q["tq"] = (t, t + a)
        place(f"q{i}", t)

        t += a

        a = 3.0
        Q["to"] = (t, t + a)

        TL["caps"] += chunk_caption(
            clips[f"o{i}"]["disp"],
            t,
            a
        )

        t += a

        Q["tc"] = (t, t + cd)

        TL["audio"].append(
            (t + 0.05, clips[f"c{i}"]["wav"])
        )

        t += cd

        a = max(2.5, dur(clips[f"r{i}"]) + 0.45)

        Q["tr"] = (t, t + a)
        place(f"r{i}", t)

        t += a

        TL["q"].append(Q)

    d = dur(clips["outro"]) + 0.7

    TL["outro"] = (t, t + d)
    place("outro", t)

    t += d

    TL["dur"] = np.ceil(t * FPS) / FPS

    return TL


def mix_audio(TL, seed, path):
    D = TL["dur"]
    m = music.music(D, seed)

    for Q in TL["q"]:
        music.whoosh(m, Q["tq"][0] - 0.05)

        n = int(round(Q["tc"][1] - Q["tc"][0]))

        for j in range(n):
            music.tick(
                m,
                Q["tc"][0] + j,
                last=(j == n - 1)
            )

        music.ding(m, Q["tr"][0])
        music.whoosh(
            m,
            Q["tr"][0],
            0.4,
            0.25
        )

    music.whoosh(m, TL["outro"][0] - 0.05)

    music.ding(
        m,
        TL["outro"][0] + 0.5,
        (67, 71, 74, 79),
        0.09
    )

    N = m.N
    voice = np.zeros(N, dtype=np.float32)

    for t, w in TL["audio"]:
        i = int(t * SR)

        if i >= N:
            continue

        w = np.asarray(w, dtype=np.float32)
        w = w[:max(0, N - i)]

        voice[i:i + len(w)] += w

    peak = float(np.abs(voice).max())

    if peak < 1e-6:
        raise RuntimeError("Ses miksinde konuşma sesi bulunamadı.")

    voice *= 0.9 / peak

    env = np.abs(voice)
    env = np.convolve(
        env,
        np.ones(2205) / 2205,
        "same"
    )

    from scipy.signal import lfilter

    env = lfilter(
        [0.002],
        [1, -0.998],
        env
    )

    duck = 1 - 0.55 * np.clip(env / 0.15, 0, 1)

    fo = min(int(0.6 * SR), N)

    fade = np.ones(N, dtype=np.float32)

    if fo > 0:
        fade[-fo:] = np.linspace(1, 0, fo)

    fi = min(int(0.03 * SR), N)

    if fi > 0:
        fade[:fi] = np.linspace(0, 1, fi)

    L = (m.L * duck * 0.75 + voice * 0.95) * fade
    R = (m.R * duck * 0.75 + voice * 0.95) * fade

    st = np.stack([L, R], 1)
    st /= max(1, np.abs(st).max() / 0.95)

    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)

        w.writeframes(
            (st * 32767).astype("<i2").tobytes()
        )


def render_video(TL, seed, wav, out):
    render.setup(TL, seed)

    n = int(round(TL["dur"] * FPS))

    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", f"{render.W}x{render.H}",
        "-r", str(FPS),
        "-i", "-",
        "-i", wav,
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "160k",
        "-frames:v", str(n),
        "-t", f"{TL['dur']:.3f}",
        "-movflags", "+faststart",
        out
    ]

    p = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE
    )

    try:
        for i in range(n):
            frame = render.frame(i)
            p.stdin.write(frame.tobytes())

        p.stdin.close()

    except Exception:
        if p.stdin and not p.stdin.closed:
            p.stdin.close()

        p.wait()
        raise

    if p.wait() != 0:
        raise RuntimeError("FFmpeg video oluşturamadı.")


def produce(no, qs, out_path, work_dir, model_dir="models"):
    if len(qs) != 5:
        raise ValueError(
            f"Video tam 5 soru içermeli; gelen soru sayısı: {len(qs)}"
        )

    seed = no * 7919 + 13
    rng = random.Random(seed)

    voice = tts.make_voice(rng, model_dir)

    best = None

    # Önce açıklamalı, sonra açıklamasız dene.
    # Hiçbir konuşma parçası kesilmez.
    for fact in (True, False):
        clips = build_clips(qs, voice, fact)
        TL = timeline(qs, clips, COUNTDOWN)

        best = (TL, clips, fact)

        print(
            f"Süre kontrolü: {TL['dur']:.1f}s "
            f"| açıklama={'var' if fact else 'yok'}"
        )

        if TL["dur"] <= MAX_PREF:
            break

    TL, clips, fact = best

    if TL["dur"] > MAX_HARD:
        raise DurationTooLong(TL["dur"])

    os.makedirs(work_dir, exist_ok=True)

    wav = os.path.join(
        work_dir,
        f"mix_{no}.wav"
    )

    mix_audio(TL, seed, wav)

    render_video(
        TL,
        seed,
        wav,
        out_path
    )

    rep = verify.check(
        out_path,
        expected_dur=TL["dur"]
    )

    meta = dict(
        no=no,
        file=os.path.basename(out_path),
        duration=round(TL["dur"], 2),
        countdown=COUNTDOWN,
        fact=fact,
        voice=voice.label,
        theme=render.TH["brand"],
        questions=[q["id"] for q in qs],
        verify=rep
    )

    cats = [q["cat"] for q in qs]

    title = (
        ", ".join(cats[:3])
        + " | 5 Soruluk Bilgi Yarışması #Shorts"
    )

    meta["youtube"] = dict(
        title=title[:100],
        description=(
            "5 soruluk Türkçe bilgi yarışması! "
            "Kaç tanesini bildin? Yorumlara yaz.\n"
            "#Shorts #bilgiyarışması #genelkültür"
        ),
        tags=[
            "shorts",
            "bilgi yarışması",
            "genel kültür",
            "quiz"
        ]
    )

    return meta
