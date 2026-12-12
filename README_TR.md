# Türkçe Bilgi Yarışması Shorts Fabrikası

## Bir kerelik kurulum (yaklaşık 5 dakika, ben bu ortamdan GitHub'a erişemediğim için senin yapman gereken kısım)
1. github.com'da ücretsiz hesapla **yeni bir public repo** aç (public: Actions dakikaları sınırsız).
2. Bu klasörün içeriğini o repoya yükle (web arayüzünde "uploading an existing file" ile sürükle-bırak yeterli).
3. Repo → **Settings → Actions → General → Workflow permissions → "Read and write permissions"** seç, kaydet.
4. Repo → **Actions → produce-shorts → Run workflow** ile ilk üretimi başlat. Sonrası her 4 saatte kendiliğinden çalışır.
5. Bilgisayarında bir kez (Python kurulu olmalı): `python sync_local.py --repo KULLANICI/REPO --dir "~/Shorts" --install`
   → Oturum açılışında yeni videolar `Shorts 1.mp4`, `Shorts 2.mp4`… adıyla klasöre iner. (Bilgisayar kapalıyken üretim bulutta sürer.)

## Önemli notlar
- İlk çalıştırmada **Actions günlüğünde** "KALİTELİ_SES_YOK" yazıyorsa edge-tts/Piper o çalıştırmada erişilemedi demektir; robotik sesle video üretilmez, sonraki çalıştırma tekrar dener. Sürekli olursa bana günlüğü yapıştır, çözeriz.
- Yerelde denemek: `pip install -r requirements.txt && python run_batch.py --max-videos 1`
- Süre: önce ≤60 sn hedeflenir (geri sayım 5→4 sn, bilgi cümlesi çıkarma ile sıkıştırılır); en fazla 90 sn.
- Teknik plan ve sınırlar: `PLAN_TR.md`
