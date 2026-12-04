# Yerel uygulama ve yayın denetimi — 18 Kasım 2026

Bu proje için üretim işleri Codex sohbetinin çalışmasını gerektirmez. Windows Görev Zamanlayıcı mevcut görevleri, sabit Node/Python çalışma ortamlarını ve kullanıcıya bağlı şifreli erişimleri kullanır.

## Günlük teslim sözleşmesi

1. Uygulama: tarih doğru olmalı; kayıtlı resmî programın tüm hipodromları ve koşuları API'de bulunmalı. Henüz model sıralaması olmayan program, tamamlanmış model sonucu sayılmaz.
2. Instagram: günlük tek yurt içi ve tek yurt dışı yarış karuseli. Tarih/hesap/dosya hashine bağlı published_verified makbuzu gerekir. Görev çalıştı veya konteyner hazır, yayın yapıldı anlamına gelmez.
3. Günlük tarih videosu: ilginç ve kaynaklı at yarışı hikâyesi, dönem/olayla ilişkili kullanım hakkı doğrulanmış görüntüler, dönüşümlü Emel/Ahmet, ses ve final kalite kontrolleri. Cuma Gazi serisi. Deneysel AnimateDiff örneği üretim akışına bağlı değildir.

## Çalıştırma ve gözetim

- Mevcut HorseRide-Public-Watchdog görevi: açılış tetikleyicisi ve beş dakikalık tekrar; Password logon. run-public-watchdog.ps1 yerel operations-control-agent.mjs ile publication-watchdog.mjs'yi başlatır.
- start-horseride-detached.ps1 WMI ve ShowWindow=0 kullanır. Uzun ömürlü servis, kısa denetim görevinin çocuk süreç yaşam döngüsüne bağlanmaz. Gateway portu açık --public-port=8793 argümanıyla iletilir; WMI'nin üst PowerShell ortam değişkenlerini devraldığı varsayılmaz.
- ensure-local-supervisor.ps1: sahiplik/port/mutex kontrolleriyle eksik supervisor'ı başlatır; belirsiz sahiplikte rastgele süreç öldürmez veya ikinci kopya açmaz.
- supervisor API açılışında eski başarısızlık sayacını devralmaz; açılış için süre tanır, sürdürülen başarısızlıkta yalnız sahip olduğu API'yi yeniden başlatır.
- Program işleri: bounded-collection-worker.mjs; program hazırlığı 10 dakika, diğer veri işleri 30 dakika. Yalnız başlatılan çocuk ağacı sonlandırılır; başarısız çıkış başarı sayılmaz.
- Program hazırlığı aktif modelleri kullanır. Araştırma/gölge adaylarını aynı zorunlu sunum yolunda yüklemez. Canlı model terfi ölçütleri değiştirilmez.
- Public gateway günlük snapshot'ı doğrudan sunar; ağır yorum/model servisini beklemez. Diğer hipodrom seçimleri seçili şehir yanıtında korunur. Başka tarih verisi bugünün verisi diye sunulmaz.

## Kalıcı kanıtlar

- data/maintenance/operations-control-latest.json ve operations-control-YYYY-MM-DD.jsonl
- data/maintenance/publication-delivery-YYYY-MM-DD.json
- data/maintenance/service-health.json, supervisor-ensure.json
- data/instagram/daily-scope-YYYY-MM-DD-domestic|foreign/{manifest,publication}.json
- data/maintenance/daily-history-preflight-YYYY-MM-DD.json
- data/maintenance/history-rolling-stock.json

Başarısız ses/kurgu ön hazırlığı, yayın saati ileride diye sağlıklı sayılmamalı. Aynı kusurlu paket sınırsız denenmez; kaynak/metin/ses kodu değişince yeni sürüm yeniden denetlenir. Bekleme süreleri ve görevler sabittir; kilit silme, hesap şifresi değiştirme, kör yeniden yayın, kalite eşiklerini gevşetme yoktur.

## Doğrulanmış 18 Kasım başlangıç durumu

01.20–01.29 TSİ: API 12 hipodrom/94 koşu. HTTPS İstanbul9, Elazığ8, tümü94; kaynak prepared_program, tüm yanıtlarda12hipodrom seçeneği. Yurt içi17 koşu https://www.instagram.com/p/Df25bxljEn8/ (00.28.51TSİ), yurt dışı77koşu https://www.instagram.com/p/Df28626jNlS/ (00.59.21TSİ) published_verified.

18 Kasım güncel final: Barbizon / Garden State Park 1956, Emel, 32.29 saniye. Altyazılar gerçek ses segmentleriyle hizalı; video/ses/metin hashine bağlı final onaylı ve preflight_passed. Video SHA256: a83030a228ff5147654d522867f8dc0c5552346e00de267372918f6832da6704. Günlük engine gerçek çalıştırıldı; waiting_for_publication_hour. Yayın 10.00 TSİ, son teslim hedefi12.00. Henüz yayımlanmış sayılmaz.

Hazır ve final onaylı bugünkü video saatini beklerken01–08arasında geleceğe ön hazırlık yapılabilir.08sonrasında günlük yayın kontrolü önceliklidir; gelecekteki tek hazırlık bir saatle sınırlıdır. dispatch-daily-history.ps1, run-history-worker.py üzerinden WMI ile görevden bağımsız süreç başlatır. Yalnız standart profil dizinleri/kimlik adları taşınır; anahtar veya token taşınmaz. Gerçek WMI runtime probe başarılı; üretim isteği/yayın yapılmadan doğrulandı.

Gece yarısı kurtarma UTC tarihini Türkiye tarihiyle karıştırmaz; kaynak fetchedAt geriye/ileriye damgalanmaz. Üç gerçek CLI regresyonu geçti. Baslat-GanyanZekasi.vbs de sabit D:/Tools Node24 kullanır, Codex runtime aramaz.

Açık dış içerik gereksinimi:19Kasım Phalanx/Ahmet yeni ses denetiminde.20Kasım Gazi1929 kaynaklı olay metni doğrulandı, fakat kullanımı ve bağlamı doğrulanmış hareketli kaynak henüz yok. data/instagram/history-research-gazi-1929/ araştırmadır, yayın paketi değildir. Sonraki tüm yedi günün hazır stok olduğu iddia edilmez. Kontrol ajanı kaynak/kalite açıklarını kritik raporlar; eksikliği başarıya çeviremez veya uydurma içerikle kapatamaz.

Bilgisayar kapalıyken işlem yürüyemez; yeniden açılışta boot tetikli görevler ve güvenli supervisor kurtarması devreye girer. Gerçek PC reboot testi yapılmadı, mevcut açılış tetikleri ve sahiplik/kurtarma yolları doğrulandı. Azure Speech sesi F0 kaynağından ağ üzerinden alınır; render/kontroller yereldir. Bu tamamen çevrimdışı çalışma iddiası değildir.

19 Kasım 2026 — yarış karuseli içerik politikası v2 devrede.
Detay: server/SCOPE-CONTENT-POLICY.md; data/maintenance/scope-content-audit-2026-11-19.json.
Mevcut foreign Df5kjX5CsUB 73 satır:24 model,31 anlamlı geçmiş,18 boş/yetersiz satır. Eski gerçek yayın makbuzu ve görseller değiştirilmedi; ek gönderi yok. Yeni üretimde boş program/eksik geçmiş satırları çıkarılır; koşu bazındaki kanıt eşikleri korunarak geçerli koşular hipodromun diğer eksikleri yüzünden düşürülmez. Model analizleri önde, geçmiş performans ayrı etiketli; seçili kapsam sayısı gerçek tutulur. Aktif ülke modeli olmayan ülkelere model sırası uydurulmaz. Yayın kapısında politika v2/snapshot/görsel/kare kapsamı ve süre kontrolü DPAPI erişiminden önce yapılır. Operations ve üst denetim yayın teslimini içerik onayı saymaz, kapsam açıklarını gizlemez. 80 test ve 10 görselin taşma kontrolü geçti. Güncel kaynak/model hazırlığı eksikleri ayrıca sürer; her ülke için model tamamlandı iddiası yok.
