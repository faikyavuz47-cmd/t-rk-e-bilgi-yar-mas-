# Teknik plan ve ücretsiz çalışma koşulları

## Mimari
GitHub Actions (zamanlayıcı, her 4 saatte) → `run_batch.py` → her video için:
soru seç (`qgen.py`) → Türkçe ses (`tts.py`) → zaman çizelgesi (sesin gerçek süresine göre, `produce.py`)
→ kareler (`render.py`, PIL) + müzik/efekt (`music.py`) → FFmpeg ile MP4 → **doğrulama** (`verify.py`)
→ GitHub Release (`shorts-videos`) → `state.json` commit. Bilgisayarında `sync_local.py` yeni dosyaları `Shorts N.mp4` olarak indirir.

## Her aşama neden ücretsiz
| Parça | Araç | Ücretsiz mi? | Sınır / risk |
|---|---|---|---|
| Çalıştırma | GitHub Actions | Public repo: ücretsiz. Private repo: ayda 2000 dk | Zamanlayıcı gecikebilir; public repoda 60 gün hareketsizlikte zamanlanmış iş kapanır (state commit'leri hareket sayılır ama garanti değil) |
| Depolama | GitHub Releases | Ücretsiz, dosya başına 2 GB | Kota aşımı olursa eski videolar silinebilir |
| Ses 1 | `edge-tts` (Microsoft Edge okuma servisi) | Ücretsiz, anahtar/kart yok | **Resmî olmayan** servis; bulut IP'lerini engelleyebilir ya da değişebilir |
| Ses 2 | Piper + `tr_TR` modeli | Açık kaynak, çevrimdışı | Ses kalitesi edge-tts'ten daha düşük; model adları/URL'leri bu ortamda doğrulanamadı |
| Ses 3 | formant (kendi yazdığım) | Ücretsiz | Robotik. **Bulutta kapalı**: kaliteli ses yoksa video üretilmez, sonraki çalıştırma yeniden dener |
| Video/Müzik | FFmpeg, PIL, numpy | Ücretsiz | — |
| Sorular | `data/bank.json` (57 elle doğrulanmış) + hesapla üretilen ~220 matematik/mantık | Ücretsiz | Havuz sonlu (aşağıya bak) |

## Kota / bekleme mantığı
- Günlük sabit sınır yok. Her çalıştırma en fazla `max_videos` (varsayılan 3) video üretir; kota/ses/soru yoksa **hata vermeden çıkar**, sonraki zamanlanmış çalıştırma devam eder.
- Aynı soru/aynı numara tekrar kullanılmaz (`state.json`: `next_no`, `used`). Çalıştırma yarıda kesilirse state yazılmadığı için video numarası atlanmaz.
- Ücretli hizmete geçiş yok; ücretli API anahtarı hiçbir yerde kullanılmaz.

## Doğruluk
- Elle yazılan 57 soru bende bilinen, kolay doğrulanabilir bilgilerdir; yayından önce kendi gözünden geçirmeni öneririm.
- Matematik/mantık soruları kodla hesaplanır, doğru cevap hesaplamayla garantidir (testi `python src/qgen.py`).
- Kendi başına soru icat eden bir LLM **bağlanmadı**: ücretsiz Claude kotası API gibi kullanılamaz, ücretsiz başka LLM'ler anahtar/hesap ister ve yanlış bilgi riski taşır.

## Soru havuzu sınırı (dürüst rakamlar)
Şu an ~275 soru; videolar kolay/orta/zor ayrı kategorilerden 3'lü seçildiği için zor soru azlığı yüzünden **yaklaşık 45–50 video** sonra havuz biter ve sistem "bekliyor" durumuna geçer. `data/bank.json`'a yeni soru eklemek yeterli (aynı biçimde); istersen bunu birlikte genişletiriz.
