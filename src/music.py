"""Her video için tohumlu (seed) farklı müzik + efektler. Tamamen sentez, telifsiz."""
import numpy as np
SR = 44100
PROGS = [  # kök nota (MIDI) + akor
    [(57,[57,60,64]),(53,[53,57,60]),(48,[48,52,55]),(55,[55,59,62])],   # Am F C G
    [(50,[50,53,57]),(46,[46,50,53]),(53,[53,57,60]),(48,[48,52,55])],   # Dm Bb F C
    [(52,[52,55,59]),(48,[48,52,55]),(55,[55,59,62]),(50,[50,54,57])],   # Em C G D
    [(55,[55,58,62]),(51,[51,55,58]),(46,[46,50,53]),(53,[53,57,60])],   # Gm Eb Bb F
]

def mtof(m): return 440 * 2 ** ((m - 69) / 12)

class Mix:
    def __init__(self, dur, seed):
        self.N = int(round(dur * SR)); self.L = np.zeros(self.N); self.R = np.zeros(self.N)
        self.rng = np.random.default_rng(seed)
    def put(self, sig, t, pan=0.0, gain=1.0):
        i = int(t * SR)
        if i >= self.N or i < 0: return
        s = sig[: self.N - i] * gain
        self.L[i:i + len(s)] += s * (1 - max(pan, 0)); self.R[i:i + len(s)] += s * (1 + min(pan, 0))

def _env(n, a, rel, curve): t = np.arange(n) / SR; return np.minimum(t / a, 1) * np.exp(-curve * t / rel)
def _saw(f, dur, h=7):
    t = np.arange(int(dur * SR)) / SR; return sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, h + 1)) * 0.5
def _sq(f, dur):
    t = np.arange(int(dur * SR)) / SR; return sum(np.sin(2 * np.pi * f * k * t) / k for k in (1, 3, 5)) * 0.6

def music(dur, seed):
    m = Mix(dur, seed); rng = m.rng
    bpm = int(rng.integers(112, 134)); beat = 60 / bpm
    prog = PROGS[int(rng.integers(len(PROGS)))]
    shift = int(rng.integers(-2, 3))
    arp_pat = [[0, 1, 2, 1], [0, 2, 1, 2], [2, 1, 0, 1]][int(rng.integers(3))]
    def kick():
        n = int(.28 * SR); t = np.arange(n) / SR
        return np.sin(2 * np.pi * np.cumsum(45 + 95 * np.exp(-t * 30)) / SR) * np.exp(-t * 11)
    def hat(o=False):
        n = int((.14 if o else .05) * SR); x = np.diff(rng.standard_normal(n), prepend=0)
        return x * np.exp(-np.arange(n) / SR * (25 if o else 70))
    def clap():
        n = int(.16 * SR); return rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 28)
    bars = int(dur / (beat * 4)) + 1
    for bar in range(bars):
        root, ch = prog[bar % 4]; t0 = bar * beat * 4
        for b in range(16):
            t = t0 + b * beat / 4
            if t >= dur: break
            note = ch[arp_pat[b % 4]] + shift + 12 * (1 + (b // 8) % 2)
            m.put(_saw(mtof(note), .16) * _env(int(.16 * SR), .003, .12, 4), t, pan=(-.4 if b % 2 else .4), gain=.11)
        for b in range(8):
            t = t0 + b * beat / 2
            if t >= dur: break
            m.put(_sq(mtof(root + shift - 12 + (0 if b % 4 != 3 else 7)), .22) * _env(int(.22 * SR), .004, .18, 3), t, gain=.22)
        for b in range(4):
            t = t0 + b * beat
            if t >= dur: break
            m.put(kick(), t, gain=.55); m.put(hat(), t + beat / 2, gain=.10)
            m.put(hat(), t + beat / 4, gain=.04); m.put(hat(), t + 3 * beat / 4, gain=.04)
            if b % 2 == 1: m.put(clap(), t, gain=.16)
        for nt in ch:
            n = int(beat * 4 * SR); pad = np.sin(2 * np.pi * mtof(nt + shift) * np.arange(n) / SR)
            e = np.minimum(np.arange(n) / SR / .3, 1) * np.minimum((n - np.arange(n)) / SR / .3, 1)
            m.put(pad * e, t0, gain=.05)
    return m

def whoosh(m, t, dur=.5, gain=.35):
    n = int(dur * SR); x = np.diff(m.rng.standard_normal(n), prepend=0) * .4
    k = np.clip(1 - np.abs(np.arange(n) / SR / dur * 2 - 1), 0, 1); m.put(x * k ** 2, t, gain=gain)

def tick(m, t, last=False):
    f = 2000 if last else 1400; dur = .25 if last else .09
    n = int(dur * SR); tt = np.arange(n) / SR; m.put(np.sin(2 * np.pi * f * tt) * np.exp(-tt * 45), t, gain=.6 if last else .45)

def ding(m, t, notes=(72, 76, 79, 84), gap=.07):
    for i, nt in enumerate(notes):
        n = int(.9 * SR); tt = np.arange(n) / SR; f = mtof(nt)
        s = (np.sin(2 * np.pi * f * tt) + .4 * np.sin(2 * np.pi * f * 2 * tt)) * np.exp(-tt * 4)
        m.put(s, t + i * gap, gain=.22)
