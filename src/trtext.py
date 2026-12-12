"""Türkçe metin hazırlama: sayıları yazıya çevirir, TTS'in zorlandığı simgeleri düzeltir."""
import re
ONES = ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
TENS = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]

def _lt1000(n):
    p = []
    h, r = divmod(n, 100)
    if h:
        if h > 1: p.append(ONES[h])
        p.append("yüz")
    t, o = divmod(r, 10)
    if t: p.append(TENS[t])
    if o: p.append(ONES[o])
    return " ".join(p)

def num2tr(n):
    if n == 0: return "sıfır"
    neg = n < 0; n = abs(n); p = []
    if n >= 1_000_000:
        m, n = divmod(n, 1_000_000); p += [num2tr(m), "milyon"]
    if n >= 1000:
        k, n = divmod(n, 1000)
        if k != 1: p.append(_lt1000(k))
        p.append("bin")
    if n: p.append(_lt1000(n))
    return ("eksi " if neg else "") + " ".join(x for x in p if x)

def speak_prep(t):
    t = t.replace("−", " eksi ").replace("°C", " santigrat derece").replace(" km", " kilometre")
    t = t.replace("×", " çarpı ").replace("÷", " bölü ").replace("+", " artı ").replace("=", " eşittir ")
    t = re.sub(r"%\s*(\d+)", r"yüzde \1", t)
    t = re.sub(r"(\d{1,3})(?:\.(\d{3}))+", lambda m: m.group(0).replace(".", ""), t)
    t = re.sub(r"(\d+),(\d+)", lambda m: num2tr(int(m.group(1))) + " virgül " + num2tr(int(m.group(2))), t)
    t = re.sub(r"\d+", lambda m: num2tr(int(m.group(0))), t)
    t = t.replace("'", "").replace("’", "")
    return re.sub(r"\s+", " ", t).strip()

if __name__ == "__main__":
    for s in ["1453'te fethedildi", "300.000 km", "−273,15 °C", "%15'i", "12 × 17", "Apollo 11", "5137 metre"]:
        print(s, "->", speak_prep(s))
