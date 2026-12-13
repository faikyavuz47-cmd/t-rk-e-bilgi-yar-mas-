
"""Zaman çizelgesine (TL) göre kare üretir. Her video için tema/arka plan/şekil seçimi tohumludur."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
GR = (40, 255, 120); RD = (255, 70, 90); YLW = (255, 214, 0); WH = (255, 255, 255)
LEVEL_COL = {"kolay": GR, "orta": YLW, "zor": RD}
THEMES = [
    dict(a=(0, 229, 255), b=(255, 45, 200), c=(255, 214, 0), bg=((8, 6, 28), (22, 8, 48)), g1=(255, 45, 200), g2=(0, 229, 255), brand="ZİHİN ARENASI"),
    dict(a=(60, 255, 170), b=(160, 100, 255), c=(255, 230, 90), bg=((4, 14, 22), (10, 30, 50)), g1=(160, 100, 255), g2=(60, 255, 170), brand="BİLGİ STÜDYOSU"),
    dict(a=(255, 160, 60), b=(255, 60, 110), c=(255, 235, 130), bg=((24, 6, 22), (48, 10, 40)), g1=(255, 60, 110), g2=(255, 160, 60), brand="KAFA KAFAYA"),
    dict(a=(110, 190, 255), b=(120, 120, 255), c=(255, 255, 255), bg=((4, 10, 30), (8, 26, 62)), g1=(120, 120, 255), g2=(110, 190, 255), brand="SON SORU ARENASI"),
]
BG_STYLES = ["grid", "rings", "diag"]
OPT_SHAPES = ["round", "pill", "sharp"]
GLYPH = {"Genel Kültür": "★", "Tarih": "♜", "Coğrafya": "⚑", "Bilim": "⚛", "Teknoloji": "⚙", "Uzay": "☾",
         "Matematik": "∑", "Doğa ve Hayvanlar": "☘", "Zekâ ve Mantık": "♞", "Dünya Tarihi": "♛"}

_f = {}

def font(s):
    s = max(8, int(s))
    if s not in _f:
        _f[s] = ImageFont.truetype(FB, s)
    return _f[s]


def clamp(x):
    return min(max(x, 0.0), 1.0)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_back(x):
    x = clamp(x)
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


TL = None
TH = None
BASE = None
BGS = "grid"
SHAPE = "round"
PARTS = []
CONF = []


def setup(timeline, seed):
    global TL, TH, BASE, BGS, SHAPE, PARTS, CONF

    TL = timeline
    rng = random.Random(seed)

    TH = THEMES[seed % len(THEMES)]
    BGS = BG_STYLES[(seed // 2) % 3]
    SHAPE = OPT_SHAPES[(seed // 3) % 3]

    PARTS = [
        (
            rng.uniform(0, W),
            rng.uniform(0, H),
            rng.uniform(20, 70),
            rng.uniform(3, 8),
            rng.choice([TH["a"], TH["b"], TH["c"]])
        )
        for _ in range(34)
    ]

    rc = random.Random(seed + 100)
    CONF = [
        (
            rc.uniform(-420, 420),
            rc.uniform(-1500, -500),
            rc.uniform(12, 26),
            rc.choice([TH["a"], TH["b"], TH["c"], GR, WH])
        )
        for _ in range(80)
    ]

    y = np.linspace(0, 1, H)[:, None]
    x = np.linspace(-1, 1, W)[None, :]
    (r0, g0, b0), (r1, g1, b1) = TH["bg"]

    arr = np.stack([
        (r0 + (r1 - r0) * y + 0 * x),
        (g0 + (g1 - g0) * y + 0 * x),
        (b0 + (b1 - b0) * y + 0 * x)
    ], -1) * (1 - .35 * x[..., None] ** 2)

    yy, xx = np.mgrid[0:H, 0:W]

    for cx, cy, col, rad, k in [
        (150, 300, TH["g1"], 600, .22),
        (950, 1500, TH["g2"], 700, .2)
    ]:
        m = np.clip(
            1 - np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / rad,
            0, 1
        ) ** 2 * k

        for c in range(3):
            arr[:, :, c] += m * col[c] * .5

    BASE = Image.fromarray(
        np.clip(arr, 0, 255).astype(np.uint8),
        "RGB"
    ).convert("RGBA")


def bg_fx(d, T):
    A = TH["a"]

    if BGS == "grid":
        off = (T * 90) % 120

        for k in range(-1, 18):
            d.line(
                [(0, int(H - 120 * k - off)),
                 (W, int(H - 120 * k - off))],
                fill=A + (20,),
                width=2
            )

        for k in range(10):
            d.line(
                [(k * 120, 0), (k * 120, H)],
                fill=A + (14,),
                width=2
            )

    elif BGS == "rings":
        for k in range(8):
            r = ((T * 110 + k * 160) % 1300) + 20
            d.ellipse(
                [W // 2 - r, 960 - r, W // 2 + r, 960 + r],
                outline=A + (int(40 * (1 - r / 1320)),),
                width=3
            )

    else:
        off = (T * 70) % 140

        for k in range(-14, 22):
            x = k * 140 + off
            d.line(
                [(x, H), (x + 900, 0)],
                fill=A + (18,),
                width=3
            )

    for x0, y0, sp, r, col in PARTS:
        y = (y0 - T * sp) % H
        x = x0 + 18 * math.sin(T * .8 + y0)
        d.ellipse(
            [x - r, y - r, x + r, y + r],
            fill=col + (70,)
        )


def gtext(d, xy, s, size, fill, glow=None, anchor="mm"):
    f = font(size)

    if glow:
        for sw, a in ((12, 28), (7, 55)):
            d.text(
                xy, s,
                font=f,
                fill=glow + (a,),
                anchor=anchor,
                stroke_width=sw,
                stroke_fill=glow + (a,)
            )

    d.text(
        xy,
        s,
        font=f,
        fill=tuple(fill) + (255,) if len(fill) == 3 else fill,
        anchor=anchor
    )


def box_shape(d, box, r, **kw):
    x0, y0, x1, y1 = box

    if SHAPE == "pill":
        d.rounded_rectangle(box, int((y1 - y0) / 2), **kw)

    elif SHAPE == "sharp":
        c = 26
        pts = [
            (x0 + c, y0), (x1, y0), (x1, y1 - c),
            (x1 - c, y1), (x0, y1), (x0, y0 + c)
        ]

        if "fill" in kw and kw["fill"] is not None:
            d.polygon(pts, fill=kw["fill"])

        if "outline" in kw:
            d.line(
                pts + [pts[0]],
                fill=kw["outline"],
                width=kw.get("width", 4),
                joint="curve"
            )

    else:
        d.rounded_rectangle(box, r, **kw)


def neon_box(d, box, r, col, fill=None, width=5, glow=True, shaped=False):
    x0, y0, x1, y1 = box

    fn = box_shape if shaped else (
        lambda dd, b, rr, **k: dd.rounded_rectangle(b, rr, **k)
    )

    if fill is not None:
        fn(d, box, r, fill=fill)

    if glow:
        for g, a in ((16, 26), (10, 48)):
            fn(
                d,
                [x0 - g // 2, y0 - g // 2, x1 + g // 2, y1 + g // 2],
                r + g // 2,
                outline=col + (a,),
                width=g
            )

    fn(d, box, r, outline=col + (255,), width=width)


def wrap(text, f, maxw):
    lines = []
    cur = ""

    for w in text.split():
        t = (cur + " " + w).strip()

        if f.getlength(t) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w

    if cur:
        lines.append(cur)

    return lines


# ÜST SORU İLERLEME BALONCUKLARI
# Soru sayısı artık sabit 3 değil, zaman çizelgesinden alınır.
def header(d, T, qi, total):
    gtext(d, (W // 2, 90), TH["brand"], 54, WH, glow=TH["b"])

    spacing = min(100, 400 / max(total - 1, 1))

    for k in range(total):
        cx = W // 2 + (k - (total - 1) / 2) * spacing
        cy = 165

        if qi > k:
            d.ellipse(
                [cx - 22, cy - 22, cx + 22, cy + 22],
                fill=GR + (255,)
            )
            d.text(
                (cx, cy), "✓",
                font=font(28),
                fill=(10, 30, 20, 255),
                anchor="mm"
            )

        elif qi == k:
            rr = 24 * (1 + .08 * math.sin(T * 8))

            d.ellipse(
                [cx - rr - 8, cy - rr - 8, cx + rr + 8, cy + rr + 8],
                fill=TH["a"] + (60,)
            )
            d.ellipse(
                [cx - rr, cy - rr, cx + rr, cy + rr],
                fill=TH["a"] + (255,)
            )
            d.text(
                (cx, cy), str(k + 1),
                font=font(28),
                fill=(5, 10, 30, 255),
                anchor="mm"
            )

        else:
            d.ellipse(
                [cx - 22, cy - 22, cx + 22, cy + 22],
                outline=(120, 120, 160, 255),
                width=4
            )
            d.text(
                (cx, cy), str(k + 1),
                font=font(26),
                fill=(120, 120, 160, 255),
                anchor="mm"
            )


def captions(d, T):
    for s, e, txt in TL["caps"]:
        if s <= T < e:
            f = font(54)
            lines = wrap(txt, f, 900)
            lh = 72
            bh = lh * len(lines) + 40
            top = 1610 - bh // 2

            d.rounded_rectangle(
                [60, top, W - 60, top + bh],
                30,
                fill=(5, 5, 20, 215)
            )
            d.rounded_rectangle(
                [60, top, W - 60, top + bh],
                30,
                outline=TH["a"] + (140,),
                width=3
            )

            for i, ln in enumerate(lines):
                d.text(
                    (W // 2, top + 20 + lh * i + lh // 2),
                    ln,
                    font=f,
                    fill=(255, 255, 255, 255),
                    anchor="mm"
                )

            return


def sweep(d, t):
    if 0 <= t < .45:
        x = -400 + (W + 800) * ease_out(t / .45)

        d.polygon(
            [(x - 180, 0), (x + 120, 0),
             (x - 20, H), (x - 320, H)],
            fill=TH["b"] + (110,)
        )
        d.polygon(
            [(x - 60, 0), (x + 20, 0),
             (x - 100, H), (x - 180, H)],
            fill=(255, 255, 255, 170)
        )


def flash(d, t):
    if 0 <= t < .35:
        d.rectangle(
            [0, 0, W, H],
            fill=(255, 255, 255, int(150 * (1 - t / .35)))
        )


# AÇILIŞ ANİMASYONU
# Soru sayısı otomatik gösterilir.
def scene_intro(d, T):
    t0, t1 = TL["intro"]
    total = len(TL["q"])
    half = t0 + (t1 - t0) * .45

    if T < half:
        gtext(
            d,
            (W // 2, 820),
            "HAZIR MISIN?",
            118 * max(ease_back((T - t0) / .5), .01),
            WH,
            glow=TH["b"]
        )
        gtext(
            d,
            (W // 2, 990),
            "BİLGİ YARIŞMASI BAŞLIYOR",
            52,
            TH["a"],
            glow=TH["a"]
        )

    else:
        t = T - half

        gtext(
            d,
            (W // 2, 700),
            f"{total} SORU",
            230 * max(ease_back(t / .5), .01),
            TH["a"],
            glow=TH["a"]
        )

        if ease_out((t - .3) / .4) > 0:
            gtext(d, (W // 2, 930), "KOLAY", 80, GR, glow=GR)
            gtext(d, (W // 2, 1030), "ORTA", 80, YLW, glow=YLW)
            gtext(d, (W // 2, 1130), "ZOR", 80, RD, glow=RD)

        gtext(
            d,
            (W // 2, 1260),
            "Kaç tanesini bilebilirsin?",
            54,
            WH
        )


def fit_text(txt, maxw, maxh, s0, s1, lh_k=1.3):
    for s in range(s0, s1 - 1, -2):
        f = font(s)
        lines = wrap(txt, f, maxw)

        if len(lines) * s * lh_k <= maxh:
            return s, lines

    return s1, wrap(txt, font(s1), maxw)


def scene_q(d, T, i):
    Q = TL["q"][i]
    q = Q["data"]

    tq0 = Q["tq"][0]
    to0 = Q["to"][0]
    tc0, tc1 = Q["tc"]
    tr0 = Q["tr"][0]

    t = T - tq0
    lc = LEVEL_COL[q["level"]]
    reveal = T >= tr0

    if ease_out((t - .05) / .3) > 0:
        gtext(
            d,
            (W // 2 + 30, 245),
            f"SORU {i + 1}  •  {q['level'].upper()}  •  {q['cat'].upper()}",
            36,
            lc,
            glow=lc
        )

        d.text(
            (70, 245),
            GLYPH.get(q["cat"], "●"),
            font=font(52),
            fill=lc + (255,),
            anchor="mm"
        )

    pc = ease_back((t - .15) / .5)

    if pc > 0:
        yo = int((1 - clamp(pc)) * -250)
        box = (60, 295 + yo, W - 60, 585 + yo)

        neon_box(
            d,
            box,
            36,
            TH["a"],
            fill=(14, 10, 46, 235),
            width=6
        )

        s, lines = fit_text(q["q"], 880, 250, 60, 36)
        lh = int(s * 1.3)
        y0 = (box[1] + box[3]) // 2 - lh * (len(lines) - 1) / 2

        for k, ln in enumerate(lines):
            d.text(
                (W // 2, y0 + lh * k),
                ln,
                font=font(s),
                fill=(255, 255, 255, 255),
                anchor="mm"
            )

    cols = [TH["b"], TH["a"], TH["c"]]

    for k, o in enumerate(q["opts"]):
        pt = ease_back((T - (to0 + .25 * k)) / .5)

        if pt <= 0:
            continue

        xo = int((1 - min(pt, 1.0)) * 1300)
        top = 640 + k * 190
        box = [80 + xo, top, W - 80 + xo, top + 160]

        fill = (18, 14, 52, 230)
        tcol = (255, 255, 255, 255)
        bcol = cols[k]
        glow = True

        if reveal:
            if k == q["ans"]:
                g = int(6 + 4 * (1 + .5 * math.sin((T - tr0) * 10)))
                box = [
                    80 - g, top - g,
                    W - 80 + g, top + 160 + g
                ]
                fill = (8, 74, 40, 245)
                bcol = GR
            else:
                fill = (20, 20, 34, 200)
                tcol = (100, 100, 120, 255)
                bcol = (80, 80, 100)
                glow = False

        neon_box(
            d,
            box,
            34,
            bcol,
            fill=fill,
            width=6,
            glow=glow,
            shaped=True
        )

        cx, cy = box[0] + 90, top + 80

        d.ellipse(
            [cx - 52, cy - 52, cx + 52, cy + 52],
            fill=bcol + (255,)
        )
        d.text(
            (cx, cy),
            "ABC"[k],
            font=font(62),
            fill=(5, 8, 25, 255),
            anchor="mm"
        )

        s, lines = fit_text(o, 600, 140, 58, 34)

        for j, ln in enumerate(lines):
            d.text(
                (
                    box[0] + 175,
                    cy + (j - (len(lines) - 1) / 2) * s * 1.2
                ),
                ln,
                font=font(s),
                fill=tcol,
                anchor="lm"
            )

        if reveal and k == q["ans"]:
            d.text(
                (box[2] - 70, cy),
                "✓",
                font=font(80),
                fill=GR + (255,),
                anchor="mm"
            )

    cx, cy = W // 2, 1345

    if tc0 <= T < tc1:
        N = tc1 - tc0
        rem = tc1 - T
        n = math.ceil(rem - 1e-6)
        frac = 1 - (n - rem)
        punch = 1 + .45 * (1 - frac) ** 3

        col = TH["a"] if n >= 4 else (YLW if n >= 3 else RD)
        r = 105

        d.ellipse(
            [cx - r, cy - r, cx + r, cy + r],
            fill=(10, 8, 36, 230)
        )
        d.ellipse(
            [cx - r, cy - r, cx + r, cy + r],
            outline=(70, 70, 110, 255),
            width=12
        )

        a0 = -90
        a1 = -90 + 360 * (rem / N)

        for g, al in ((24, 40), (16, 80)):
            d.arc(
                [cx - r - g // 4, cy - r - g // 4,
                 cx + r + g // 4, cy + r + g // 4],
                a0, a1,
                fill=col + (al,),
                width=g
            )

        d.arc(
            [cx - r, cy - r, cx + r, cy + r],
            a0, a1,
            fill=col + (255,),
            width=14
        )

        gtext(
            d,
            (cx, cy + 4),
            str(n),
            120 * punch,
            WH,
            glow=col
        )

    elif reveal:
        lt = T - tr0
        p = ease_back(lt / .5)

        gtext(
            d,
            (cx, cy),
            "DOĞRU CEVAP",
            52 * max(p, .01),
            WH,
            glow=GR
        )
        gtext(
            d,
            (cx, cy + 90),
            "ABC"[q["ans"]] + "  ✓",
            110 * max(p, .01),
            GR,
            glow=GR
        )

        for vx, vy, sz, col in CONF:
            x = 540 + vx * lt
            y = 1000 + vy * lt + 1500 * lt * lt / 2

            if -50 < x < W + 50 and y < H + 50 and lt < 2.8:
                d.rectangle(
                    [x, y, x + sz, y + sz * .6],
                    fill=col + (230,)
                )

    sweep(d, t)

    if reveal and T - tr0 < .35:
        flash(d, T - tr0)


# KAPANIŞ SKOR DAİRELERİ
# Beş soruluk yarışmaya göre beş daire gösterilir.
def scene_outro(d, T):
    t = T - TL["outro"][0]
    total = len(TL["q"])

    gtext(
        d,
        (W // 2, 520),
        "SKORUN KAÇ?",
        112 * max(ease_back(t / .5), .01),
        WH,
        glow=TH["b"]
    )

    spacing = min(180, 760 / max(total - 1, 1))

    for k in range(total):
        pk = ease_back((t - .4 - .15 * k) / .4)

        if pk > 0:
            cx = W // 2 + (k - (total - 1) / 2) * spacing
            r = 68 * max(pk, .01)

            d.ellipse(
                [cx - r, 800 - r, cx + r, 800 + r],
                outline=TH["a"] + (255,),
                width=8
            )

            d.text(
                (cx, 800),
                str(k + 1),
                font=font(76 * max(pk, .01)),
                fill=(255, 255, 255, 255),
                anchor="mm"
            )

    gtext(
        d,
        (W // 2, 1000),
        "↓ YORUMLARA YAZ ↓",
        62,
        TH["c"],
        glow=TH["c"]
    )

    if t > 1.6:
        pul = 1 + .05 * math.sin((t - 1.6) * 9)
        w2, h2 = 300 * pul, 85 * pul

        neon_box(
            d,
            (W // 2 - w2, 1130 - h2,
             W // 2 + w2, 1130 + h2),
            50,
            TH["b"],
            fill=tuple(int(c * .6) for c in TH["b"]) + (255,),
            width=6
        )

        gtext(d, (W // 2, 1130), "TAKİP ET", 78, WH)

    sweep(d, t)


def frame(i):
    T = i / FPS
    total = len(TL["q"])

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    bg_fx(d, T)

    if T < TL["intro"][1]:
        header(d, T, -1, total)
        scene_intro(d, T)

        if T < .35:
            flash(d, T)

    elif T >= TL["outro"][0]:
        header(d, T, total, total)
        scene_outro(d, T)

    else:
        qi = 0

        for k, Q in enumerate(TL["q"]):
            if T >= Q["tq"][0]:
                qi = k

        header(d, T, qi, total)
        scene_q(d, T, qi)

    captions(d, T)

    return Image.alpha_composite(BASE, ov).convert("RGB")
