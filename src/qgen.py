
"""Soru havuzu: elle doğrulanmış banka + hesaplanarak üretilen (doğruluğu garanti) matematik/mantık soruları."""
import json, os, random, hashlib, itertools
from trtext import num2tr

HERE = os.path.dirname(os.path.abspath(__file__))
CATS = ["Genel Kültür", "Tarih", "Coğrafya", "Bilim", "Teknoloji", "Uzay", "Matematik",
        "Doğa ve Hayvanlar", "Zekâ ve Mantık", "Dünya Tarihi"]

def _mk(cat, level, q, correct, wrongs, fact, sq=None, so=None, rng=None):
    rng = rng or random.Random(q)
    opts = [correct] + list(wrongs)
    rng.shuffle(opts)
    d = dict(id="g" + hashlib.md5(q.encode()).hexdigest()[:8], cat=cat, level=level, q=q,
             opts=[str(o) for o in opts], ans=opts.index(correct), fact=fact)
    if sq: d["sq"] = sq
    if so: d["so"] = so
    return d

def generated():
    out = []
    # çarpma
    for a, b in itertools.product(range(12, 20), range(6, 10)):
        r = a * b
        w = {r + 10, r - 10, r + a, r - b}
        w = [x for x in w if x != r and x > 0]
        rng = random.Random(f"m{a}x{b}")
        out.append(_mk("Matematik", "orta" if r < 110 else "zor", f"{a} × {b} kaçtır?", r, rng.sample(sorted(w), 2),
                       f"{a} çarpı {b}, {r} eder.", sq=f"{num2tr(a)} çarpı {num2tr(b)} kaçtır?"))
    # yüzde
    for n, p in itertools.product(range(40, 401, 20), (10, 15, 20, 25, 50)):
        r = n * p / 100
        if r != int(r): continue
        r = int(r)
        rng = random.Random(f"p{n}{p}")
        w = rng.sample([x for x in {r + 5, r - 5, r * 2, r + 10, max(1, r // 2)} if x != r and x > 0], 2)
        out.append(_mk("Matematik", "orta", f"{n} sayısının %{p}'i kaçtır?", r, w,
                       f"{n} sayısının yüzde {p}'i {r} eder.", sq=f"{num2tr(n)} sayısının yüzde {num2tr(p)}'i kaçtır?"))
    # diziler
    def seq_q(level, terms, nxt, rule):
        shown = ", ".join(map(str, terms)) + ", ?"
        spoken = ", ".join(num2tr(t) for t in terms)
        rng = random.Random(shown)
        w = rng.sample([x for x in {nxt + 1, nxt - 1, nxt + 2, nxt * 2 - terms[-1], nxt + 3} if x != nxt and x > 0], 2)
        return _mk("Zekâ ve Mantık", level, f"Dizinin sonraki sayısı kaçtır? {shown}", nxt, w,
                   f"Kural: {rule}. Sonraki sayı {nxt}.",
                   sq=f"Dizinin sonraki sayısı kaçtır? {spoken}, ve sonrası?")
    for s, d in itertools.product(range(2, 12), range(2, 9)):
        t = [s + d * i for i in range(4)]
        out.append(seq_q("kolay", t, s + 4 * d, f"her adımda {d} eklenir"))
    for s, r in itertools.product(range(1, 6), (2, 3)):
        t = [s * r ** i for i in range(4)]
        out.append(seq_q("orta", t, s * r ** 4, f"her sayı {r} ile çarpılır"))
    for k in range(1, 7):
        out.append(seq_q("zor", [(k + i) ** 2 for i in range(4)], (k + 4) ** 2, "sayıların kareleri"))
    for k in range(1, 6):
        t = [(k + i) * (k + i + 1) // 2 for i in range(4)]
        out.append(seq_q("zor", t, (k + 4) * (k + 5) // 2, "üçgensel sayılar, farklar birer artar"))
    return out

def bank():
    return json.load(open(os.path.join(HERE, "..", "data", "bank.json"), encoding="utf-8"))

def pool():
    seen, out = set(), []
    for d in bank() + generated():
        if d["id"] in seen: continue
        seen.add(d["id"]); out.append(d)
    return out

def validate(d):
    assert len(d["opts"]) == 3 and len(set(d["opts"])) == 3 and 0 <= d["ans"] < 3, d
    assert d["level"] in ("kolay", "orta", "zor") and d["cat"] in CATS, d

def pick_five(used, seed):
    """2 kolay, 2 orta, 1 zor – farklı kategorilerden, daha önce kullanılmamış sorular."""
    rng = random.Random(seed)
    P = [d for d in pool() if d["id"] not in used]
    chosen, cats = [], set()

    for lvl, count in (("kolay", 2), ("orta", 2), ("zor", 1)):
        for _ in range(count):
            cand = [d for d in P if d["level"] == lvl and d["cat"] not in cats]
            if not cand:
                return None
            cat = rng.choice(sorted({d["cat"] for d in cand}))
            d = rng.choice([x for x in cand if x["cat"] == cat])
            validate(d)
            chosen.append(d)
            cats.add(cat)
            P.remove(d)

    return chosen

if __name__ == "__main__":
    p = pool()
    for d in p:
        validate(d)
    from collections import Counter
    print("toplam soru:", len(p), Counter(d["level"] for d in p))
    q = pick_five(set(), 1)
    for d in q:
        print(d["level"], d["cat"], d["q"], d["opts"], d["ans"])
    import re
    bad = 0
    for d in p:
        m = re.match(r"(\d+) × (\d+) kaçtır", d["q"])
        if m and int(d["opts"][d["ans"]]) != int(m[1]) * int(m[2]):
            bad += 1
        m = re.match(r"(\d+) sayısının %(\d+)'i", d["q"])
        if m and int(d["opts"][d["ans"]]) * 100 != int(m[1]) * int(m[2]):
            bad += 1
    print("hatalı üretilmiş soru:", bad)
