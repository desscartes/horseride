# Tarih videosu yayını: etiket ve denetçi sözleşmesi

Güncelleme: 5 Aralık 2026 (Europe/Istanbul).

## Açıklama ve etiketler

`history-discovery.mjs` normal ve Gazi yayıncılarında ortak kullanılır. Her tarih Reels'i **beş ayrı, olayla ilgili etiket** taşır. Somut hikâyeye göre kişi/at, hipodrom/yarış ve tarih/konu çeşitlendirilir. Örnek: `#Pensive #ConnMcCreary #KentuckyDerby #ChurchillDowns #AtYarışıTarihi`. İlgisiz viral/fyp/keşfet/reels etiketleri reddedilir. Beşli sayı bu projenin yayın sözleşmesidir; erişim artışı garantisi değildir.

`data/instagram/history-discovery.json` yerel kürasyon kaynağıdır. Anahtar içermez. Git'te `server/config/history-discovery.example.json` kuruluma/aktarıma yardımcı kopyadır; çalışan yerel dosyayı otomatik üzerine yazmaz. Yeni hikâyenin etiketlerini olguları doğrulanmış adlardan seç; yalnız beşe tamamlamak için ilgisiz kişi ekleme.

`discoveryCaption` açıklamayı derler. `inspectDiscoveryCaption` hem yeni hem önceden hazırlanmış manifestin gerçek açıklamasını **Prepare/Publish öncesinde** kontrol eder. Eksik/fazla/tekrarlı/genel etiket, eski kürasyonla uyuşmayan footer veya 2200 karakteri aşan açıklama geçmez. URL'nin `#page=...` gibi kaynak parçaları korunur. Kaynaklar sessizce kırpılmaz. `discovery-review.json` son manifest karmasına bağlı kanıttır. Yayınlanmış eski postlar bu değişiklikle düzenlenmez veya tekrar atılmaz.

## Yayın denetçisinin tek kopya çalışması

Önceki `publication-watchdog.lock` boş dosyası iki dakika yaşlanınca sahibi canlı olsa bile silinebiliyordu. Önceki hata kaydında EEXIST çakışması vardı. Yeni `watchdog-lease.mjs`, `publication-watchdog-lease.sqlite` üzerinde SQLite işletim sistemi kilidi kullanır. Canlı sahip yaş gerekçesiyle devrilmez; süreç bittiğinde OS kilidi bırakır. Aynı anda ikinci denetçi `already_running` döner; tamamlanmış denetim sayılmaz.

Eski protokolle hâlâ çalışan bir denetçi varsa geçiş onu korur. Süreç görünürlüğü belirsizse kilidi zorla temizleme. Başka projelerin PID'lerini öldürme. Boş kilit dosyasının yaşlanması tek başına işin öldüğünün kanıtı değildir.

Günlük kaynaklı video politikası etkinse eski üretken video kütüphanesinin klipleri her beş dakikalık denetimde tekrar hashlenmez. Bu kütüphane aktif günlük teslim kararında kullanılmıyordu. Güncel gerçek yayın makbuzları, kaynaklı paket stoku ve tarihli preflight denetimi korunur. Günlük politikanın kapalı olduğu legacy kipte eski kütüphane doğrulaması devam eder. Final video kalite kapıları gevşetilmemiştir.

`node server/publication-watchdog.mjs --diagnostic-only` görev başlatmaz ve kullanıcıya Windows bildirimi göndermez; yerel güncel tanı raporunu yazar. Gerçek yayın asla bu tanı çağrısı değildir.

## Son stok kontrolü ve sınırlar

5–18 Aralık 14 hazır videonun dosya karmaları ve güncel `inspectFinalQuality` onayları tekrar doğrulandı. Tam metin/isim/tekrar kontrol kayıtları güncel son MP4'e bağlı; en uzun sessizlik en fazla0.40sn. Bir gün Ahmet, bir gün Emel takvimi korunuyor. Yeni etiket denetimini14açıklama da geçti. Gerçek karelerden dört temas sayfası incelendi.

Ancak bazı eski stok kurgularında bilgi kartları, küçük altyazılar ve bulanık doldurulmuş dikey arka plan var. Teknik onay, bütün stokun yeni kesintisiz arşiv kurgu örneği kadar iyi olduğu anlamına gelmez. Bunları sonraki düzenleme turunda yeni sürüm/gerçek sonMP4 incelemesiyle iyileştir; onaylı dosyanın üzerine yazıp eski hash ile yayınlama veya hazır takvimi boşaltma. ASR doğallık/oyunculuk garantisi değildir; bu tur yeni insan dinlemesi yapılmadı.

Deney/tanı kanıtları: `C:/Users/desscartes/Documents/ChatGPT/Ganyan Zekası/work/github-video-audit-20261204/`. Önceki stok üretim kanıtı: `D:/Apps/HorseRide/data/maintenance/stock-fill-20261212/delivery-report.json`. Codex kredisi hazır dosyaların yerel zamanlanmış yayınında gerekmez; PC/ağ/hizmetler ve yeterli kaynaklı stok gerekir. Bu değişiklik gerçek PC restart testi değildir.
