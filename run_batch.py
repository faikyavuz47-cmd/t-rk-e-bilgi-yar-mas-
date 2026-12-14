
#!/usr/bin/env python3
"""Toplu üretim: state.json'dan kaldığı yerden devam eder, kullanılmış soruları tekrar etmez.
Kaliteli ses yoksa (NoVoice) ya da soru havuzu bittiyse hata vermeden çıkar; bir sonraki zamanlanmış çalıştırma tekrar dener."""
import argparse, json, os, shutil, sys, time, traceback
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
import qgen, produce, tts

ROOT = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(ROOT, "state.json")

def load():
    if os.path.exists(STATE):
        return json.load(open(STATE, encoding="utf-8"))
    return {"next_no": 1, "used": [], "videos": []}

def save(s):
    tmp = STATE + ".tmp"
    json.dump(s, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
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

    while made < a.max_videos and (time.time() - t_start) / 60 < a.time_budget_min * 0.85:
        s = load()
        no = s["next_no"]

        qs = qgen.pick_five(
            set(s["used"]),
            seed=no * 31 + 5,
            video_no=no
        )

        if qs is None:
            print("SORU_HAVUZU_BİTTİ: yeni soru eklenene kadar bekleniyor.")
            break

        name = f"Shorts {no}.mp4"
        path = os.path.join(a.out, name)

        try:
            meta = produce.produce(no, qs, path, os.path.join(a.out, "work"), a.models)
        except tts.NoVoice as e:
            print("KALİTELİ_SES_YOK (video üretilmedi, sonra tekrar denenecek):", e)
            break
        except Exception:
            traceback.print_exc()
            print("Üretim hatası; state değişmedi.")
            break

        if not meta["verify"]["ok"]:
            print("DOĞRULAMA BAŞARISIZ:", meta["verify"]["errors"])
            os.remove(path)
            break

        # Yayına hazır kopya
        shutil.copy(path, os.path.join(a.out, "new", f"Shorts-{no}.mp4"))
        json.dump(
            meta,
            open(os.path.join(a.out, "new", f"Shorts-{no}.json"), "w", encoding="utf-8"),
            ensure_ascii=False,
            indent=1
        )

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
            f"ses={meta['voice']} | {meta['verify']['mean_volume_db']} dB"
        )

    print(f"Bu çalıştırmada üretilen: {made}")

if __name__ == "__main__":
    main()
