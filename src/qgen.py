
"""Soru havuzu ve seçim sistemi.
Her videoda 5 soru seçer.
Her 5. videoda tam 1 matematik sorusu bulunur.
Diğer videolarda matematik sorusu bulunmaz.
Kullanılmış sorular tekrar seçilmez.
"""

import hashlib
import json
import os
import random

from trtext import num2tr


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANK_PATH = os.path.join(ROOT, "data", "bank.json")

LEVELS = ("kolay", "orta", "zor")


def _make_id(text):
    return "g" + hashlib.md5(
        text.lower().strip().encode("utf-8")
    ).hexdigest()[:8]


def _mk(cat, level, question, options, answer, fact,
        spoken_question=None, spoken_options=None):
    """Standart soru nesnesi oluşturur."""

    options = list(options)
    answer_text = options[answer]

    return {
        "id": _make_id(question),
        "cat": cat,
        "level": level,
        "q": question,
        "opts": options,
        "ans": answer,
        "fact": fact,
        **({"sq": spoken_question} if spoken_question else {}),
        **({"so": spoken_options} if spoken_options else {}),
    }


def _math_questions():
    questions = []

    for a in range(12, 20):
        for b in range(6, 10):
            result = a * b
            questions.append(_mk(
                "Matematik", "orta",
                f"{a} çarpı {b} kaç eder?",
                [str(result + 2), str(result), str(result - 3)],
                1,
                f"{a} çarpı {b} işleminin sonucu {result} eder."
            ))

    for number in (10, 20, 25, 40, 50, 60, 75, 80):
        value = random.choice((80, 120, 160, 200, 240, 400))
        result = value * number // 100
        questions.append(_mk(
            "Matematik", "orta",
            f"{value} sayısının yüzde {number}'i kaçtır?",
            [str(result + 5), str(result), str(result + 10)],
            1,
            f"{value} sayısının yüzde {number}'i {result} eder."
        ))

    for start, step in (
        (3, 4), (5, 5), (2, 6), (10, 3),
        (7, 7), (4, 8), (12, 2), (6, 9)
    ):
        a, b, c = start, start + step, start + 2 * step
        result = start + 3 * step
        questions.append(_mk(
            "Matematik", "kolay",
            f"{a}, {b}, {c}, ... dizisinde sıradaki sayı kaçtır?",
            [str(result + 2), str(result), str(result - 2)],
            1,
            f"Dizi her adımda {step} artar. Cevap {result} olur."
        ))

    for n in range(6, 16):
        result = n * n
        questions.append(_mk(
            "Matematik", "kolay",
            f"{n} sayısının karesi kaçtır?",
            [str(result + 1), str(result), str(result - 1)],
            1,
            f"{n} sayısının karesi {result} eder."
        ))

    return questions


def _extra_questions():
    """Bankadaki sorulara ek, sabit ve doğrulanabilir sorular."""

    raw = [
        ("Coğrafya", "kolay", "Japonya'nın başkenti neresidir?",
         ["Seul", "Tokyo", "Pekin"], 1,
         "Japonya'nın başkenti Tokyo'dur."),
        ("Coğrafya", "kolay", "Mısır hangi kıtada yer alır?",
         ["Afrika", "Avrupa", "Güney Amerika"], 0,
         "Mısır'ın büyük bölümü Afrika kıtasındadır."),
        ("Coğrafya", "orta", "Dünyanın en büyük sıcak çölü hangisidir?",
         ["Gobi", "Sahra", "Kalahari"], 1,
         "Sahra, dünyanın en büyük sıcak çölüdür."),
        ("Coğrafya", "kolay", "İtalya'nın başkenti neresidir?",
         ["Madrid", "Roma", "Atina"], 1,
         "İtalya'nın başkenti Roma'dır."),
        ("Coğrafya", "orta", "Amazon Nehri hangi kıtadadır?",
         ["Afrika", "Asya", "Güney Amerika"], 2,
         "Amazon Nehri Güney Amerika'dadır."),
        ("Coğrafya", "kolay", "Kanada'nın başkenti neresidir?",
         ["Toronto", "Ottawa", "Vancouver"], 1,
         "Kanada'nın başkenti Ottawa'dır."),
        ("Coğrafya", "orta", "Dünyanın en büyük adası hangisidir?",
         ["Madagaskar", "Grönland", "Borneo"], 1,
         "Grönland, dünyanın en büyük adasıdır."),
        ("Coğrafya", "kolay", "İspanya'nın başkenti neresidir?",
         ["Lizbon", "Barselona", "Madrid"], 2,
         "İspanya'nın başkenti Madrid'dir."),
        ("Coğrafya", "orta", "Everest Dağı hangi sıradağlarda bulunur?",
         ["Alpler", "Himalayalar", "And Dağları"], 1,
         "Everest Dağı Himalayalar üzerinde bulunur."),
        ("Coğrafya", "kolay", "Brezilya'nın resmî dili hangisidir?",
         ["İspanyolca", "Portekizce", "İngilizce"], 1,
         "Brezilya'nın resmî dili Portekizcedir."),

        ("Bilim", "kolay", "Bitkiler fotosentez sırasında hangi gazı alır?",
         ["Oksijen", "Karbondioksit", "Hidrojen"], 1,
         "Bitkiler fotosentez sırasında karbondioksit alır."),
        ("Bilim", "orta", "İnsan vücudundaki en büyük organ hangisidir?",
         ["Karaciğer", "Deri", "Akciğer"], 1,
         "İnsan vücudunun en büyük organı deridir."),
        ("Bilim", "kolay", "Suyun donma noktası kaç santigrat derecedir?",
         ["Sıfır", "On", "Yüz"], 0,
         "Normal atmosfer basıncında su sıfır derecede donar."),
        ("Bilim", "orta", "Kanı vücuda pompalayan organ hangisidir?",
         ["Böbrek", "Kalp", "Mide"], 1,
         "Kalp kanı vücuda pompalar."),
        ("Bilim", "kolay", "Ses boşlukta yayılabilir mi?",
         ["Evet", "Hayır", "Yalnızca geceleri"], 1,
         "Sesin yayılması için maddesel bir ortama ihtiyaç vardır."),
        ("Bilim", "orta", "İnsan vücudunda kaç çift kaburga bulunur?",
         ["10", "12", "14"], 1,
         "İnsanlarda genellikle 12 çift kaburga bulunur."),
        ("Bilim", "kolay", "Kan hücrelerinin üretiminde temel görevli yapı hangisidir?",
         ["Kemik iliği", "Mide", "Safra kesesi"], 0,
         "Kan hücrelerinin büyük bölümü kemik iliğinde üretilir."),
        ("Bilim", "orta", "Bir maddenin gaz hâlinden sıvı hâline geçmesine ne denir?",
         ["Buharlaşma", "Yoğunlaşma", "Erime"], 1,
         "Gazın sıvıya dönüşmesine yoğunlaşma denir."),
        ("Bilim", "kolay", "Dünya'nın doğal ısı ve ışık kaynağı olan yıldız hangisidir?",
         ["Sirius", "Güneş", "Vega"], 1,
         "Dünya'ya en yakın yıldız Güneş'tir."),
        ("Bilim", "orta", "İnsan vücudunda oksijen taşıyan kan hücreleri hangileridir?",
         ["Alyuvarlar", "Akyuvarlar", "Trombositler"], 0,
         "Alyuvarlar hemoglobin sayesinde oksijen taşır."),

        ("Teknoloji", "kolay", "Bilgisayarda verileri geçici olarak tutan bellek hangisidir?",
         ["RAM", "SSD", "DVD"], 0,
         "RAM, bilgisayarın geçici çalışma belleğidir."),
        ("Teknoloji", "orta", "İnternet sitelerinin adresini belirleyen sistemin kısaltması nedir?",
         ["DNS", "CPU", "USB"], 0,
         "DNS, alan adlarını IP adreslerine dönüştürür."),
        ("Teknoloji", "kolay", "USB'nin temel kullanım amacı nedir?",
         ["Bağlantı ve veri aktarımı", "Görüntü sıkıştırma", "Ses üretme"], 0,
         "USB, cihaz bağlantısı ve veri aktarımı için kullanılır."),
        ("Teknoloji", "orta", "Bilgisayarın merkezi işlem birimi hangi kısaltmayla bilinir?",
         ["GPU", "CPU", "RAM"], 1,
         "CPU, merkezi işlem birimidir."),
        ("Teknoloji", "kolay", "PDF dosyaları en çok hangi amaçla kullanılır?",
         ["Belge paylaşımı", "Video düzenleme", "Oyun çalıştırma"], 0,
         "PDF, biçimi korunan belgeleri paylaşmak için kullanılır."),
        ("Teknoloji", "orta", "Kablosuz ağ bağlantısının yaygın adı nedir?",
         ["Wi-Fi", "HDMI", "VGA"], 0,
         "Wi-Fi, kablosuz ağ bağlantısı teknolojisidir."),
        ("Teknoloji", "kolay", "Bir internet tarayıcısı hangisidir?",
         ["Chrome", "Excel", "Photoshop"], 0,
         "Chrome bir internet tarayıcısıdır."),
        ("Teknoloji", "orta", "Bilgisayarda ekran görüntüsü yakalamaya ne denir?",
         ["Ekran görüntüsü", "Biçimlendirme", "Sıkıştırma"], 0,
         "Ekran görüntüsü, ekrandaki görüntünün kaydedilmesidir."),

        ("Uzay", "kolay", "Satürn'ün en belirgin özelliği nedir?",
         ["Halkaları", "Mavi rengi", "İki Güneşi"], 0,
         "Satürn, belirgin halka sistemiyle tanınır."),
        ("Uzay", "orta", "Güneş Sistemi'nde kaç gezegen vardır?",
         ["Yedi", "Sekiz", "Dokuz"], 1,
         "Güneş Sistemi'nde sekiz gezegen bulunur."),
        ("Uzay", "kolay", "Ay kendi ışığını üretir mi?",
         ["Evet", "Hayır", "Yalnızca dolunayda"], 1,
         "Ay, Güneş'ten gelen ışığı yansıtır."),
        ("Uzay", "orta", "Güneş Sistemi'ndeki en büyük uydu hangisidir?",
         ["Titan", "Ganymede", "Europa"], 1,
         "Jüpiter'in uydusu Ganymede, Güneş Sistemi'nin en büyük uydusudur."),
        ("Uzay", "kolay", "Dünya hangi galakside bulunur?",
         ["Andromeda", "Samanyolu", "Üçgen"], 1,
         "Dünya, Samanyolu Galaksisi'nde bulunur."),
        ("Uzay", "orta", "Güneş Sistemi'nde kırmızı gezegen olarak bilinen gezegen hangisidir?",
         ["Mars", "Venüs", "Merkür"], 0,
         "Mars, yüzeyindeki demir oksit nedeniyle kızıl görünür."),

        ("Doğa ve Hayvanlar", "kolay", "Penguenler uçabilir mi?",
         ["Evet", "Hayır", "Yalnızca yavruları"], 1,
         "Penguenler uçamayan kuşlardır."),
        ("Doğa ve Hayvanlar", "orta", "Bir örümceğin kaç bacağı vardır?",
         ["Altı", "Sekiz", "On"], 1,
         "Örümceklerin sekiz bacağı bulunur."),
        ("Doğa ve Hayvanlar", "kolay", "Koalaların doğal yaşam alanı hangi ülkedir?",
         ["Avustralya", "Kanada", "Mısır"], 0,
         "Koalalar Avustralya'ya özgüdür."),
        ("Doğa ve Hayvanlar", "orta", "Yarasalar hangi hayvan grubuna girer?",
         ["Kuşlar", "Memeliler", "Sürüngenler"], 1,
         "Yarasalar uçabilen memelilerdir."),
        ("Doğa ve Hayvanlar", "kolay", "Bir tırtıl hangi canlıya dönüşür?",
         ["Kelebek", "Kurbağa", "Arı"], 0,
         "Birçok tırtıl gelişimini tamamlayınca kelebeğe dönüşür."),
        ("Doğa ve Hayvanlar", "orta", "Kutup ayıları doğal olarak hangi bölgede yaşar?",
         ["Antarktika", "Arktik", "Sahra"], 1,
         "Kutup ayıları Kuzey Kutbu çevresindeki Arktik bölgede yaşar."),
        ("Doğa ve Hayvanlar", "kolay", "Kurbağalar hangi hayvan sınıfına girer?",
         ["Amfibiler", "Memeliler", "Kuşlar"], 0,
         "Kurbağalar iki yaşamlılar olarak da bilinen amfibidir."),
        ("Doğa ve Hayvanlar", "orta", "Arıların çiçekler arasında polen taşımasına ne denir?",
         ["Tozlaşma", "Solunum", "Çimlenme"], 0,
         "Arılar polen taşıyarak tozlaşmaya yardımcı olur."),

        ("Genel Kültür", "kolay", "Olimpiyat halkalarının sayısı kaçtır?",
         ["Dört", "Beş", "Altı"], 1,
         "Olimpiyat sembolünde beş halka bulunur."),
        ("Genel Kültür", "orta", "Bir yıl artık yıl değilse kaç gündür?",
         ["364", "365", "366"], 1,
         "Normal bir yıl 365 gündür."),
        ("Genel Kültür", "kolay", "Satrançta oyuna ilk hangi renk başlar?",
         ["Siyah", "Beyaz", "Kırmızı"], 1,
         "Satrançta ilk hamleyi beyaz taşlar yapar."),
        ("Genel Kültür", "orta", "Bir düzine kaç adettir?",
         ["10", "12", "15"], 1,
         "Bir düzine 12 adettir."),
        ("Genel Kültür", "kolay", "Gökkuşağında genellikle kaç ana renk sayılır?",
         ["Beş", "Yedi", "Dokuz"], 1,
         "Gökkuşağı geleneksel olarak yedi renkle anlatılır."),
        ("Genel Kültür", "orta", "Dünya Sağlık Örgütünün kısaltması nedir?",
         ["WHO", "UNESCO", "NATO"], 0,
         "Dünya Sağlık Örgütünün İngilizce kısaltması WHO'dur."),
        ("Genel Kültür", "kolay", "Bir saatte kaç dakika vardır?",
         ["30", "60", "100"], 1,
         "Bir saat 60 dakikadır."),
        ("Genel Kültür", "orta", "Birleşmiş Milletler hangi yıl kurulmuştur?",
         ["1945", "1918", "1960"], 0,
         "Birleşmiş Milletler 1945 yılında kurulmuştur."),

        ("Tarih", "kolay", "Türkiye'nin ilk cumhurbaşkanı kimdir?",
         ["İsmet İnönü", "Mustafa Kemal Atatürk", "Celal Bayar"], 1,
         "Türkiye Cumhuriyeti'nin ilk cumhurbaşkanı Mustafa Kemal Atatürk'tür."),
        ("Tarih", "orta", "Fransız İhtilali hangi yılda başlamıştır?",
         ["1789", "1815", "1848"], 0,
         "Fransız İhtilali 1789 yılında başlamıştır."),
        ("Tarih", "kolay", "Mısır piramitleri hangi uygarlıkla ilişkilidir?",
         ["Antik Mısır", "Roma", "Vikingler"], 0,
         "Gize piramitleri Antik Mısır döneminde inşa edilmiştir."),
        ("Tarih", "orta", "Rönesans ilk olarak hangi ülkede başlamıştır?",
         ["İtalya", "İngiltere", "Rusya"], 0,
         "Rönesans hareketi ilk olarak İtalya'da gelişmiştir."),
    ]

    return [
        _mk(cat, level, question, options, answer, fact)
        for cat, level, question, options, answer, fact in raw
    ]


def bank():
    if not os.path.exists(BANK_PATH):
        return []

    with open(BANK_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, list):
        raise ValueError("data/bank.json bir soru listesi olmalı.")

    return data


def pool():
    return bank() + _extra_questions() + _math_questions()


def validate(q):
    required = ("id", "cat", "level", "q", "opts", "ans", "fact")

    if not isinstance(q, dict):
        return False

    if any(key not in q for key in required):
        return False

    if not isinstance(q["opts"], list) or len(q["opts"]) != 3:
        return False

    if not all(isinstance(x, str) and x.strip() for x in q["opts"]):
        return False

    if not isinstance(q["ans"], int) or not 0 <= q["ans"] < 3:
        return False

    if q["level"] not in LEVELS:
        return False

    if not all(isinstance(q[k], str) and q[k].strip()
               for k in ("id", "cat", "q", "fact")):
        return False

    return True


def pick_five(used, seed, video_no=1):
    """Beş yeni soru seçer; seçim başarısızsa None döndürür."""

    rng = random.Random(seed)
    used = set(used)

    all_questions = pool()
    valid = [q for q in all_questions if validate(q)]

    # Aynı kimliğe sahip kayıtları tekilleştir.
    unique = {}
    for q in valid:
        unique.setdefault(q["id"], q)

    available = [
        q for qid, q in unique.items()
        if qid not in used
    ]

    math_video = video_no % 5 == 0

    math_pool = [q for q in available if q["cat"] == "Matematik"]
    other_pool = [q for q in available if q["cat"] != "Matematik"]

    if math_video:
        if not math_pool or len(other_pool) < 4:
            return None
        math_question = rng.choice(math_pool)
        candidates = rng.sample(other_pool, 4)
        candidates.append(math_question)
    else:
        if len(other_pool) < 5:
            return None
        candidates = rng.sample(other_pool, 5)

    # Kolay, orta ve zor seviyeleri mümkün olduğunca dengeli seç.
    rng.shuffle(candidates)

    # Kategori çeşitliliğini artır.
    selected = []
    remaining = candidates[:]

    while remaining:
        chosen = None
        for q in remaining:
            if sum(x["cat"] == q["cat"] for x in selected) < 2:
                chosen = q
                break

        if chosen is None:
            chosen = remaining[0]

        selected.append(chosen)
        remaining.remove(chosen)

    rng.shuffle(selected)

    # Matematik kuralını son kez doğrula.
    math_count = sum(q["cat"] == "Matematik" for q in selected)

    if len(selected) != 5:
        return None

    if math_video and math_count != 1:
        return None

    if not math_video and math_count != 0:
        return None

    return selected


if __name__ == "__main__":
    for number in range(1, 11):
        questions = pick_five(set(), number * 31 + 5, number)
        if questions is None:
            print(number, "SORU HAVUZU YETERSİZ")
        else:
            print(
                number,
                len(questions),
                "matematik:",
                sum(q["cat"] == "Matematik" for q in questions)
            )
