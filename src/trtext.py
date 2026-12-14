
"""Türkçe metin hazırlama ve sayıları yazıyla okuma."""

import re


ONES = [
    "", "bir", "iki", "üç", "dört",
    "beş", "altı", "yedi", "sekiz", "dokuz"
]

TENS = [
    "", "on", "yirmi", "otuz", "kırk",
    "elli", "altmış", "yetmiş", "seksen", "doksan"
]


def _lt1000(n):
    if not 0 <= n < 1000:
        raise ValueError("Sayı 0 ile 999 arasında olmalı.")

    parts = []

    hundreds, remainder = divmod(n, 100)

    if hundreds:
        if hundreds > 1:
            parts.append(ONES[hundreds])
        parts.append("yüz")

    tens, ones = divmod(remainder, 10)

    if tens:
        parts.append(TENS[tens])

    if ones:
        parts.append(ONES[ones])

    return " ".join(parts)


def num2tr(number):
    """Tam sayıyı Türkçe yazıyla ifade eder."""

    n = int(number)

    if n == 0:
        return "sıfır"

    if n < 0:
        return "eksi " + num2tr(-n)

    if n >= 1_000_000_000_000:
        raise ValueError("Bir trilyondan büyük sayı desteklenmiyor.")

    parts = []

    billions, n = divmod(n, 1_000_000_000)
    millions, n = divmod(n, 1_000_000)
    thousands, remainder = divmod(n, 1000)

    if billions:
        parts.extend([_lt1000(billions), "milyar"])

    if millions:
        parts.extend([_lt1000(millions), "milyon"])

    if thousands:
        if thousands != 1:
            parts.append(_lt1000(thousands))
        parts.append("bin")

    if remainder:
        parts.append(_lt1000(remainder))

    return " ".join(parts)


def speak_prep(text):
    """Sayıları ve özel işaretleri Türkçe seslendirmeye hazırlar."""

    text = str(text)

    # Birimler ve özel karakterler.
    replacements = {
        "−": " eksi ",
        "–": " ",
        "°C": " santigrat derece ",
        "°": " derece ",
        "×": " çarpı ",
        "÷": " bölü ",
        "+": " artı ",
        "=": " eşittir ",
        "≤": " küçük veya eşittir ",
        "≥": " büyük veya eşittir ",
        "≠": " eşit değildir ",
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    text = re.sub(
        r"\bkm\b",
        "kilometre",
        text,
        flags=re.IGNORECASE
    )

    text = re.sub(
        r"\bcm\b",
        "santimetre",
        text,
        flags=re.IGNORECASE
    )

    text = re.sub(
        r"\bkg\b",
        "kilogram",
        text,
        flags=re.IGNORECASE
    )

    # Yüzde ifadeleri.
    text = re.sub(
        r"%\s*(\d+)",
        r" yüzde \1 ",
        text
    )

    # Binlik ayırıcı noktaları kaldır.
    text = re.sub(
        r"(?<=\d)\.(?=\d{3}(?:\D|$))",
        "",
        text
    )

    # Ondalık virgüller.
    def decimal_to_words(match):
        whole = num2tr(int(match.group(1)))
        fraction = num2tr(int(match.group(2)))
        return whole + " virgül " + fraction

    text = re.sub(
        r"(-?\d+),(\d+)",
        decimal_to_words,
        text
    )

    # Kalan tam sayılar.
    text = re.sub(
        r"-?\d+",
        lambda match: num2tr(int(match.group(0))),
        text
    )

    # Türkçe eklerdeki kesme işaretlerini kaldır.
    text = text.replace("'", "").replace("’", "")

    # Fazla boşlukları temizle.
    text = re.sub(r"\s+", " ", text)

    return text.strip()


if __name__ == "__main__":
    examples = [
        "1453'te fethedildi",
        "300.000 km",
        "−273,15 °C",
        "%15'i",
        "12 × 17",
        "Apollo 11",
        "5137 metre",
        "1.000.000 kişi",
    ]

    for example in examples:
        print(example, "->", speak_prep(example))
