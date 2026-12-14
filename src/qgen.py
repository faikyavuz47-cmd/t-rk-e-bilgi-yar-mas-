
"""Soru havuzu: doğrulanmış banka + otomatik hesaplanan matematik ve mantık soruları."""
import json
import os
import random
import hashlib
import itertools

from trtext import num2tr

HERE = os.path.dirname(os.path.abspath(__file__))

CATS = [
    "Genel Kültür", "Tarih", "Coğrafya", "Bilim", "Teknoloji",
    "Uzay", "Matematik", "Doğa ve Hayvanlar",
    "Zekâ ve Mantık", "Dünya Tarihi"
]


def _mk(cat, level, q, correct, wrongs, fact, sq=None, so=None, rng=None):
    rng = rng or random.Random(q)
    opts = [correct] + list(wrongs)
    rng.shuffle(opts)

    d = dict(
        id="g" + hashlib.md5(q.encode()).hexdigest()[:8],
        cat=cat,
        level=level,
        q=q,
        opts=[str(o) for o in opts],
        ans=opts.index(correct),
        fact=fact
    )

    if sq:
        d["sq"] = sq
    if so:
        d["so"] = so

    return d


def generated():
    out = []

    # Çarpma soruları
    for a, b in itertools.product(range(12, 20), range(6, 10)):
        r = a * b
        w = {r + 10, r - 10, r + a, r - b}
        w = [x for x in w if x != r and x > 0]

        rng = random.Random(f"m{a}x{b}")
        out.append(_mk(
            "Matematik",
            "orta" if r < 110 else "zor",
            f"{a} × {b} kaçtır?",
            r,
            rng.sample(sorted(w), 2),
            f"{a} çarpı {b}, {r} eder.",
            sq=f"{num2tr(a)} çarpı {num2tr(b)} kaçtır?"
        ))

    # Yüzde soruları
    for n, p in itertools.product(range(40, 401, 20), (10, 15, 20, 25, 50)):
        r = n * p / 100

        if r != int(r):
            continue

        r = int(r)
        rng = random.Random(f"p{n}{p}")

        wrongs = [
            x for x in {r + 5, r - 5, r * 2, r + 10, max(1, r // 2)}
            if x != r and x > 0
        ]

        out.append(_mk(
            "Matematik",
            "orta",
            f"{n} sayısının %{p}'i kaçtır?",
            r,
            rng.sample(wrongs, 2),
            f"{n} sayısının yüzde {p}'i {r} eder.",
            sq=f"{num2tr(n)} sayısının yüzde {num2tr(p)}'i kaçtır?"
        ))

    # Sayı dizileri
    def seq_q(level, terms, nxt, rule):
        shown = ", ".join(map(str, terms)) + ", ?"
        spoken = ", ".join(num2tr(t) for t in terms)

        rng = random.Random(shown)

        wrongs = [
            x for x in {
                nxt + 1,
                nxt - 1,
                nxt + 2,
                nxt * 2 - terms[-1],
                nxt + 3
            }
            if x != nxt and x > 0
        ]

        return _mk(
            "Zekâ ve Mantık",
            level,
            f"Dizinin sonraki sayısı kaçtır? {shown}",
            nxt,
            rng.sample(wrongs, 2),
            f"Kural: {rule}. Sonraki sayı {nxt}.",
            sq=f"Dizinin sonraki sayısı kaçtır? {spoken}, ve sonrası?"
        )

    # Artan sayılar
    for s, d in itertools.product(range(2, 12), range(2, 9)):
        terms = [s + d * i for i in range(4)]
        out.append(seq_q(
            "kolay", terms, s + 4 * d,
            f"her adımda {d} eklenir"
        ))

    # Çarpılarak ilerleyen diziler
    for s, r in itertools.product(range(1, 6), (2, 3)):
        terms = [s * r ** i for i in range(4)]
        out.append(seq_q(
            "orta", terms, s * r ** 4,
            f"her sayı {r} ile çarpılır"
        ))

    # Kare sayılar
    for k in range(1, 7):
        terms = [(k + i) ** 2 for i in range(4)]
        out.append(seq_q(
            "zor", terms, (k + 4) ** 2,
            "sayıların kareleri"
        ))

    # Üçgensel sayılar
    for k in range(1, 6):
        terms = [
            (k + i) * (k + i + 1) // 2
            for i in range(4)
        ]

        out.append(seq_q(
            "zor", terms,
            (k + 4) * (k + 5) // 2,
            "üçgensel sayılar, farklar birer artar"
        ))

    return out


def bank():
    path = os.path.join(HERE, "..", "data", "bank.json")

    with open(path, encoding="utf-8") as f:
        return json.load(f)


def pool():
    seen = set()
    out = []

    for d in bank() + generated():
        if d["id"] in seen:
            continue

        seen.add(d["id"])
        out.append(d)

    return out


def validate(d):
    assert len(d["opts"]) == 3, d
    assert len(set(d["opts"])) == 3, d
    assert 0 <= d["ans"] < 3, d
    assert d["level"] in ("kolay", "orta", "zor"), d
    assert d["cat"] in CATS, d


def pick_five(used, seed, video_no=1):
    """
    Her videoya 5 soru seçer:
    2 kolay, 2 orta, 1 zor.

    Sadece 5'in katı olan video numaralarında
    tam 1 matematik sorusu seçer.

    Diğer videolarda matematik seçmez.
    Genel kültür kategorilerini önceliklendirir.
    Bir videoda en fazla 1 zekâ ve mantık sorusu
    seçmeye çalışır.
    Kullanılmış soruları tekrar seçmez.
    """

    rng = random.Random(seed)

    P = [
        d for d in pool()
        if d["id"] not in used
    ]

    chosen = []
    category_counts = {}

    levels = [
        ("kolay", 2),
        ("orta", 2),
        ("zor", 1)
    ]

    math_level = None

    # Her beşinci videoda tam bir matematik sorusu.
    if video_no % 5 == 0:
        math_candidates = [
            d for d in P
            if d["cat"] == "Matematik"
        ]

        if not math_candidates:
            print("Bu video için kullanılmamış matematik sorusu kalmadı.")
            return None

        # Öncelik orta, sonra kolay, sonra zor.
        for level in ("orta", "kolay", "zor"):
            candidates = [
                d for d in math_candidates
                if d["level"] == level
            ]

            if candidates:
                math_question = rng.choice(candidates)
                validate(math_question)

                math_level = level
                chosen.append(math_question)
                P.remove(math_question)
                break

    for level, count in levels:

        # Matematik sorusunun bulunduğu seviyeden
        # bir soru eksik seç.
        if level == math_level:
            count -= 1

        for _ in range(count):

            # Öncelikle matematik dışı soruları al.
            candidates = [
                d for d in P
                if d["level"] == level
                and d["cat"] != "Matematik"
                and (
                    d["cat"] != "Zekâ ve Mantık"
                    or category_counts.get("Zekâ ve Mantık", 0) < 1
                )
            ]

            # Başka uygun kategori kalmadıysa
            # mantık sorularına da izin ver.
            if not candidates:
                candidates = [
                    d for d in P
                    if d["level"] == level
                    and d["cat"] != "Matematik"
                ]

            if not candidates:
                print(f"{level} seviyesinde yeterli soru bulunamadı.")
                return None

            # Daha az seçilmiş kategorileri önceliklendir.
            category_counts_available = {}

            for d in candidates:
                category_counts_available[d["cat"]] = (
                    category_counts.get(d["cat"], 0)
                )

            min_count = min(category_counts_available.values())

            preferred_categories = [
                cat for cat, amount in category_counts_available.items()
                if amount == min_count
            ]

            selected_category = rng.choice(
                sorted(preferred_categories)
            )

            category_candidates = [
                d for d in candidates
                if d["cat"] == selected_category
            ]

            question = rng.choice(category_candidates)

            validate(question)

            chosen.append(question)

            category_counts[question["cat"]] = (
                category_counts.get(question["cat"], 0) + 1
            )

            P.remove(question)

    if len(chosen) != 5:
        return None

    return chosen


if __name__ == "__main__":
    from collections import Counter

    questions = pool()

    for question in questions:
        validate(question)

    print("Toplam soru:", len(questions))
    print("Zorluk dağılımı:", Counter(
        q["level"] for q in questions
    ))

    print("\n10 videoluk seçim testi:")

    used = set()

    for i in range(10):
        video_no = i + 1
        selected = pick_five(
            used,
            seed=video_no * 31 + 5,
            video_no=video_no
        )

        if selected is None:
            print(f"{video_no}. video: Yeterli soru yok.")
            break

        used.update(q["id"] for q in selected)

        math_count = sum(
            1 for q in selected
            if q["cat"] == "Matematik"
        )

        print(
            f"{video_no}. video: "
            f"{len(selected)} soru, "
            f"{math_count} matematik sorusu"
        )

