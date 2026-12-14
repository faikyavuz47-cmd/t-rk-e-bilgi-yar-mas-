
#!/usr/bin/env python3
"""Toplu üretim: kaldığı yerden devam eder, soruları tekrarlamaz."""
import argparse
import json
import os
import shutil
import sys
import time
import traceback

sys.path.insert(
    0,
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
)

import qgen
import produce
import tts

ROOT = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(ROOT, "state.json")

MAX_ATTEMPTS = 20


def load():
    if os.path.exists(STATE):
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)

    return {"next_no": 1, "used": [], "videos": []}


def save(s):
    tmp = STATE + ".tmp"

    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=1)

    os.replace(tmp, STATE)


def main():
    ap = argparse.ArgumentParser()

    ap.add_argument("--max-videos", type=int, default=3)
    ap.add_argument("--time-budget-min", type=float, default=100)
    ap.add_argument("--out", default=os.path.join(ROOT, "out"))
    ap.add_argument("--models", default=os.path.join(ROOT, "models"))

    a = ap.parse_args()

    os.makedirs(os.path.join(a.out, "new"), exist_ok=True)

    t_start = time.time()
    made = 0

    while (
        made < a.max_videos
        and (time.time() - t_start) / 60 < a.time_budget_min * 0.85
    ):
        s = load()
        no = s["next_no"]

        tried = set()
        qs = None
        meta = None
        name = f"Shorts {no}.mp4"
        path = os.path.join(a.out, name)

        print(f"\n--- Video {no} hazırlanıyor ---")

        for attempt in range(MAX_ATTEMPTS):
            available_used = set(s["used"]) | tried

            seed = no * 31 + 5 + attempt * 104729

            candidate = qgen.pick_five(
                available_used,
                seed=seed,
                video_no=no
            )

            if candidate is None:
                print("Kullanılmamış yeterli soru kalmadı.")
                break

            qs = candidate

            print(
                f"Deneme {attempt + 1}/{MAX_ATTEMPTS}: "
                "soru grubu seçildi."
            )

            try:
                meta = produce.produce(
                    no,
                    qs,
                    path,
                    os.path.join(a.out, "work"),
                    a.models
                )

            except produce.DurationTooLong as e:
                print("Süre sınırı aşıldı:", e)
                tried.update(q["id"] for q in qs)
                qs = None
                meta = None
                continue

            except tts.NoVoice as e:
                print(
                    "KALİTELİ SES YOK. "
                    "Video üretilmedi; sonraki çalıştırmada tekrar denenecek:",
                    e
                )
                return

            except Exception:
                traceback.print_exc()
                print("Üretim hatası; state değiştirilmedi.")

                if os.path.exists(path):
                    os.remove(path)

                return

            if not meta["verify"]["ok"]:
                print(
                    "DOĞRULAMA BAŞARISIZ:",
                    meta["verify"]["errors"]
                )

                if os.path.exists(path):
                    os.remove(path)

                return

            break

        if meta is None or qs is None:
            print(
                f"Video {no} üretilemedi. "
                "State değiştirilmedi; sonraki çalıştırmada tekrar denenecek."
            )
            break

        # Yayına hazır kopya
        shutil.copy(
            path,
            os.path.join(a.out, "new", f"Shorts-{no}.mp4")
        )

        with open(
            os.path.join(a.out, "new", f"Shorts-{no}.json"),
            "w",
            encoding="utf-8"
        ) as f:
            json.dump(
                meta,
                f,
                ensure_ascii=False,
                indent=1
            )

        # Yalnızca başarılı video sonrası state güncellenir.
        s["used"] += [q["id"] for q in qs]
        s["next_no"] = no + 1

        s["videos"].append(dict(
            no=no,
            file=name,
            voice=meta["voice"],
            duration=meta["duration"],
            questions=meta["questions"],
            ts=int(time.time())
        ))

        save(s)
        made += 1

        print(
            f"TAMAM {name} | {meta['duration']}s | "
            f"ses={meta['voice']} | "
            f"{meta['verify']['mean_volume_db']} dB"
        )

    print(f"\nBu çalıştırmada üretilen: {made}")


if __name__ == "__main__":
    main()
