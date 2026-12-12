"""Türkçe TTS katmanı. Sıra: edge-tts (nöral, ücretsiz) -> Piper (çevrimdışı, ücretsiz) -> formant (robotik yedek).
Bir video boyunca tek motor + tek ses kullanılır. Robotik yedek yalnızca ALLOW_FALLBACK_TTS=1 ise kullanılır;
bulutta varsayılan KAPALI: kaliteli ses yoksa video üretilmez, sonraki çalıştırmada tekrar denenir."""
import asyncio, os, subprocess, tempfile, wave, shutil
import numpy as np

SR = 44100
EDGE_VOICES = {"kadın": "tr-TR-EmelNeural", "erkek": "tr-TR-AhmetNeural"}
PIPER_MODELS = ["tr_TR-dfki-medium", "tr_TR-fettah-medium"]

class NoVoice(RuntimeError): pass

def _to_wav_np(path):
    out = path + ".conv.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-ac", "1", "-ar", str(SR), out], check=True)
    with wave.open(out) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
    os.remove(out)
    return x

def _trim(x, thr=0.01, pad=0.04):
    idx = np.nonzero(np.abs(x) > thr)[0]
    if not len(idx): return x
    a = max(0, idx[0] - int(pad * SR)); b = min(len(x), idx[-1] + int(pad * SR))
    return x[a:b]

class EdgeVoice:
    name = "edge-tts"
    def __init__(self, gender):
        import edge_tts  # noqa
        self.voice = EDGE_VOICES[gender]; self.label = f"edge:{self.voice}"
    def say(self, text):
        import edge_tts
        async def go(p):
            await edge_tts.Communicate(text, self.voice, rate="+8%", pitch="+0Hz").save(p)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.mp3")
            asyncio.run(asyncio.wait_for(go(p), 40))
            return _trim(_to_wav_np(p))

class PiperVoice:
    name = "piper"
    def __init__(self, model_dir):
        exe = shutil.which("piper")
        if not exe: raise NoVoice("piper yok")
        self.exe = exe
        self.model = None
        for m in PIPER_MODELS:
            p = os.path.join(model_dir, m + ".onnx")
            if os.path.exists(p): self.model = p; break
        if not self.model: raise NoVoice("piper Türkçe modeli yok")
        self.label = "piper:" + os.path.basename(self.model)
    def say(self, text):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.wav")
            subprocess.run([self.exe, "--model", self.model, "--output_file", p], input=text.encode(), check=True, timeout=60,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            x = _to_wav_np(p)
        return _trim(x)

class FormantVoice:
    name = "formant"; label = "formant:robotik-yedek"
    def say(self, text):
        import formant
        segs, nat, _, _ = formant.build(text)
        y, _, _ = formant.synth(text, nat * 0.85)
        return _trim(y.astype(np.float32), 0.005)

def make_voice(rng, model_dir="models"):
    order = [s.strip() for s in os.environ.get("TTS_ENGINES", "edge,piper,formant").split(",")]
    gender = rng.choice(["kadın", "erkek"])
    errors = []
    for eng in order:
        try:
            if eng == "edge":
                v = EdgeVoice(gender)
            elif eng == "piper":
                v = PiperVoice(model_dir)
            elif eng == "formant":
                if os.environ.get("ALLOW_FALLBACK_TTS", "0") != "1":
                    raise NoVoice("robotik yedek kapalı (ALLOW_FALLBACK_TTS=0)")
                v = FormantVoice()
            else:
                continue
            v.say("Merhaba.")  # canlılık testi
            return v
        except Exception as e:  # noqa
            errors.append(f"{eng}: {type(e).__name__}: {e}")
    raise NoVoice("; ".join(errors))
