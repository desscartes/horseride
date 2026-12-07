# Ganyan Zekâsı — proje özeti, devir ve sunucu gereksinimleri

**Son gözden geçirme:** 7 Aralık 2026
**Kaynak depo:** `https://github.com/desscartes/horseride` (`main`)
**Üretim klasörü:** `D:\Apps\HorseRide`
**Bu belge:** Projenin başka bir geliştirici veya ajana devri için başlangıç noktasıdır. Güncel çalışma durumunu değiştirebilecek her işlemden önce Git geçmişi, günlük işletim raporları ve Windows görevleri ayrıca denetlenmelidir.

## 1. Projenin amacı ve bileşenleri

Ganyan Zekâsı, Türkiye ve yabancı at yarışı programlarını toplayan, geçmiş performans verilerini saklayan, yerel modellerle koşu sıralaması üreten ve sonuçları web/Android uygulamasında sunan bir sistemdir. Buna kanıta bağlı Türkçe koşu yorumları ve Instagram için yarış/hikâye içerik hazırlama araçları eklenmiştir. Model sırası olasılık veya kazanma garantisi değildir; eksik kaynak verisi tahmin edilmez.

- **Web arayüzü:** React 19 ve Vite 8; kaynaklar `src/`, üretim arayüz tabanı `production-ui/bootstrap/` altındadır.
- **API ve iş akışları:** Node.js 24, `server/`; HTTP API varsayılan olarak `8788` portundadır. Ev sunucusu dokümanında kısıtlı yerel ağ geçidi `8790` portunda tariflidir.
- **Android:** Capacitor 8. Android paketini kurmak için Java 21, Android SDK ve yerel imza anahtarı gerekir. İmza anahtarı kaynak depoda tutulmaz.
- **Veri:** Yarış programları ve sonuçlar resmî/izinli kaynaklardan alınır. SQLite ve tarihsel arşivler `data/` altındadır; Git dışında tutulur.
- **Sayısal model:** CatBoost tabanlı ülke sıralamaları. Eğitim Python ile, sunucu tahmin servisi Node.js ile çalışır. Aday model, ileri dönem karşılaştırması ve canlı/eğitim eşitliği koşulları geçmeden etkin model yapılmamalıdır.
- **Yapay zekâ açıklaması:** Yerel sağlayıcı `Ollama` ve varsayılan `qwen3:4b-instruct` modelidir. `.env.example` içinde isteğe bağlı bir dış sağlayıcı ayarı da vardır; anahtar boş bırakılır ve ücretli kullanım ayrıca yapılandırılmadıkça devreye girmez.
- **Sosyal medya ve video:** `server/instagram-news/` ile `server/` içindeki üretim, kaynak doğrulama ve yayın araçları; FFmpeg, Python `imageio-ffmpeg` ve Windows görevleri kullanır. Instagram erişimi Windows kullanıcısına bağlı şifreli kimlik bilgisi gerektirebilir.

## 2. Depoda yapılanlar

- Web istemcisi, Node API, Android sarmalayıcı, veri toplama, tahmin/yorum ve yerel yayın araçları kaynak depoya alınmıştır.
- Model eğitimi, değerlendirme, güvenli terfi kuralları, veri zamanı ve sonuç sızıntısını önleme kontrolleri kod ve proje belgelerinde açıklanmıştır.
- Windows hizmeti, bakım, program yenileme, veri toplama, eğitim ve sosyal yayın için kurulum/çalıştırma betikleri eklenmiştir. Bu betiklerin repoda bulunması, bu tarih itibarıyla ilgili Windows görevlerinin tamamının sağlıklı çalıştığını tek başına kanıtlamaz.
- Otomatik test ve CI tanımlıdır (`npm test`, GitHub Actions Windows/Node 24). Android imzalı üretim derlemesi için yerel araçlar ve sırlar gerekir.
- Kaynak kopyası `main` dalında tutulur. Son devir işleminde çalışma ağacındaki lisans/atıf kaydı bulunan Wolverhampton tarih görselleri ile bu belge de yedek kapsamına eklenmelidir.

## 3. Açık işler ve devralan ajanın ilk kontrol listesi

1. **Yedek kurtarma:** GitHub klonundan temiz checkout kur; sonra veri/model arşivi ve sırları ayrı güvenli yedekten geri yükle. SQLite `quick_check`, model dosyası hash'i ve uygulama sağlık uçlarını doğrula.
2. **Windows görevleri:** Görev Zamanlayıcı'da görev adlarını, tetikleyici/hesap/son çalışma/sonuç kodlarını ve logları kaydet. Kopya görev oluşturma. Bilgisayar yeniden başladıktan ve kullanıcı oturumu açılmadan önceki davranışı ayrı doğrula; kullanıcı oturumuna bağlı DPAPI/Instagram erişimini sistem göreviyle karıştırma.
3. **Günlük program:** Ülkeler ve hipodromlar için günün kapsamını, erken başlayan toplantıları, program kaynak tarihini, çekilenleri ve at eşleşmelerini kontrol et. Eski günün programını bugünün programı olarak sunma.
4. **Model:** Son eğitilmiş tarihi ve örnek sayısını doğrula; yeni adayı mevcut etkin modelle aynı yarışlar ve bağımsız ileri dönem üzerinde karşılaştır. Eşikler geçmiyorsa canlı modeli koru.
5. **Yorumlar ve yayın:** Yorumların her koşu için üretildiğini, Türkçe/at adı doğruluğunu, gönderi manifesti ve Instagram API yayın sonucunu kontrol et. Taslak/yerel dosyayı yayınlanmış sayma. Yurt içi, yurt dışı ve video için ayrı yayın kanıtı tut.
6. **Video kalite kontrolü:** Her hikâyede iddia/kaynak/lisans eşleşmesini, anlatımın akıcılık ve telaffuzunu, tekrar eden/bozuk kareleri, altyazıyı, ses-görüntü senkronunu ve doğru dikey formatı izle. Kalite denetimi başarısızsa otomatik yayınlama; hatayı ve kurtarma durumunu logla.
7. **Eksik devir:** Instagram tokenı, DPAPI sırrı, Azure Speech anahtarı, `.env`, veritabanı ve model ağırlıkları Git'te değildir. Bunların şifreli, erişim kontrollü kurtarma prosedürünü oluştur ve geri yükleme denemesiyle doğrula.

## 4. Sunucu gereksinimleri

### Gerekli yazılım

| Bileşen | Gereksinim | Kullanım |
|---|---|---|
| İşletim sistemi | Windows 11 Pro, Windows PowerShell 5.1 ve Görev Zamanlayıcı; mevcut otomasyon Windows'a göre yazılmıştır. Linux taşıması mümkündür ancak Windows görev/DPAPI/Android betikleri için ayrıca uyarlama gerekir. | Sürekli servis ve zamanlanmış işler |
| Node.js | `>=24 <25`; mevcut üretim sunucusunda gözlenen sürüm `v24.15.0`. Kurulum için `npm ci`. | API, web derlemesi ve otomasyon |
| Python | 3.12; mevcut üretim sunucusunda gözlenen `3.12.10`. `requirements-model.txt`: `numpy`, `catboost`, `pdfplumber`. | Model eğitimi ve bazı yerel raporlar |
| Yerel açıklama modeli | Ollama ve `qwen3:4b-instruct` (varsayılan). Model ağırlıkları Git'te değildir; ayrıca çekilir. | İsteğe bağlı yerel Türkçe yorum |
| Video araçları | Python `imageio-ffmpeg` ve FFmpeg; Windows görevleri/betikleri. Kullanılan sürüm ve paket kurulumu üretim klasöründeki kurulum belgelerinden doğrulanmalı. | Yerel video oluşturma/encode |
| Mobil derleme (isteğe bağlı) | Java 21, Android SDK; betik `build-tools 36.0.0` bekler. Android imza anahtarı ve parolası güvenli yerel kurulumla eklenir. | Android APK |

### Donanım ve ağ

- **Belgelenmiş mevcut sunucu:** Windows 11 Pro, Intel Core i5-8300H (4 fiziksel çekirdek), 16 GB RAM. Bu proje dosyalarındaki mevcut kurulum bilgisidir; daha yeni bir makineye taşındıysa gerçek donanımı tekrar ölç.
- **Pratik başlangıç hedefi:** En az 4 CPU çekirdeği, 16 GB RAM, SSD ve uygulama/veri/video geçici dosyaları için en az 50 GB boş alan. Bu değer bir performans garantisi değil, yeni kurulum için önerilen taban payıdır. Büyük tarihsel arşiv ve video/model deneyleri daha fazla disk isteyebilir.
- **GPU:** Yarış API'si, CatBoost eğitim düzeni ve FFmpeg tabanlı mevcut video iş akışı için zorunlu değil. `qwen3:4b-instruct` CPU'da çalıştırılabilir; GPU yalnız desteklenen yerel hızlandırma için isteğe bağlıdır. Büyük video üretim modellerini çalıştırabilecek GPU varsayılmamalı; her modelin VRAM ihtiyacı ayrıca kontrol edilmeli.
- **Ağ:** Veri sağlayıcılarına ve istenen entegrasyonlara giden HTTPS çıkışı gerekir. API `8788`; mevcut dokümanda yerel ağ geçidi `8790` olarak geçer. Dış erişim için HTTPS ve erişim denetimli bir ters vekil/tünel kur; `8788` portunu doğrudan internete açma.
- **Sürekli çalışma:** Sunucu açık ve internete bağlı olmalı. Windows uykusu/hibernasyonu görevleri durdurabilir. Bilgisayar kapalıyken yerel zamanlanmış iş çalışmaz.

### Kurulum ve başlatma

PowerShell:

```powershell
git clone https://github.com/desscartes/horseride.git D:\Apps\HorseRide
Set-Location D:\Apps\HorseRide
npm ci
Copy-Item .env.example .env
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-model.txt
npm test
npm run build:production-ui
```

`.env` içine yalnız yerel makinede, ihtiyaç duyulan sırları güvenli biçimde gir. Yerel model dosyasını/servisini önceden kur. Windows görevlerini `server/` altındaki ilgili kurulum betikleri ve `OTOMATIK-SERVIS.md` yönergeleriyle kur; önce mevcut görevleri listeleyip çakışma olmadığını denetle. API için `npm run api`, servis gözetmeni için dokümante edilmiş `npm run service` kullanılır. Yeni makinede ilk açılıştan sonra `/api/health`, `/api/races` ve günlük servis loglarını doğrula.

## 5. GitHub yedeğinin sınırları

GitHub bu proje için **kaynak kod, testler, yapılandırma örnekleri, lisans/atıf kayıtlı statik varlıklar ve devir belgelerinin yedeğidir**; çalışma sunucusunun bit düzeyinde imajı değildir.

`.gitignore` ile dışarıda tutulan hassas/değişken içerikler: `.env` ve anahtarlar, DPAPI/token dosyaları, SQLite/veritabanı ve `data/` arşivleri, eğitilmiş model dosyaları (`review-models/`), sanal ortamlar, Ollama/yerel video modeli indirmeleri, Android imzalama anahtarları, APK/derleme çıktıları ve yerel geçici işler. Bunları özel ve şifreli yedekte tut; yanlışlıkla Git'e ekleme. Bu dosya tek başına başka makinede geçmiş yarış verisini, eğitilmiş modeli veya Instagram oturumunu geri getirmez.

Git işlemi öncesi `git status`, `git check-ignore`, gizli anahtar taraması ve büyük dosya incelemesi yap. Lisans/atıf belgesi olmayan medya, kullanıcı ekleri ve Codex geçici ekleri yedeğe katılmamalıdır.

## 6. İlgili belgeler

- `README.md` — klon, geliştirme ve mimariye kısa giriş.
- `DEVIR_NOTU.md` — günlük işletim ve devam notları.
- `AKTARIM_GUNCEL.md` ve `aktarım.md` — ajanlar arası ayrıntılı proje aktarımı.
- `OTOMATIK-SERVIS.md`, `docs/home-server.md` — Windows servis ve sunucu notları.
- `docs/model-pipeline.md`, `docs/server-migration.md` — model ve taşıma akışı.
- `INSTAGRAM_KURULUM.md`, `UNATTENDED_HISTORY.md` — yayın ve tarih videosu iş akışları.
