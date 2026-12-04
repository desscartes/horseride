# 19 Kasım 2026 — yarış gönderisi içerik düzeltmesi

İncelenen mevcut gönderi: https://www.instagram.com/p/Df5kjX5CsUB/ . Gönderi silinmedi, değiştirilmedi ve ek gönderi yayımlanmadı.

Gönderinin kaydedilmiş 73 koşusunun 24'ü doğrulanmış ABD model sırası, 31'i karşılaştırılabilir geçmiş sonuç özeti, 18'i düşük değerli/boş durum satırıydı. Boş satırlar Lingfield ve Newcastle'ın 16 koşusu ile Vaal'ın ilk iki koşusuydu. Vaal 1'de 15 aktif atın 5'i, Vaal 2'de 14 atın 4'ü en az dört geçmiş sonuç sağlıyordu; koşu bazındaki asgari karşılaştırma kapsamı sağlanmıyordu.

Bugünkü program ülkelerinde etkin model kontrolü: ABD mevcut; GB, FR, ZA, CA, CL için etkin model yok. Bu değişiklik yeni ülke modeli eğitmedi veya model terfi koşullarını değiştirmedi. Model olmayan ülkelerde geçmiş sonuç notunu model sırası diye sunmak yasak kalır.

İkinci hata hipodrom düzeyindeydi: bir hipodromdaki koşuların üçte ikisi yeterli geçmiş sağlamazsa bütün hipodrom özeti atılıyordu. Günlük toplu gönderi artık her koşuyu ayrı seçer. Koşu bazında en az dört sonuç, en az iki karşılaştırılabilir at ve aktif atların en az yarısı koşulları korunur. Model sırası da ülke/etkin model/eğitim tarihi doğrulamasını korur. Null skorlar model sırası olarak sayılamaz.

Yeni düzen:

- Yalnız program veya eksik geçmiş mesajı olan satırlar karusele giremez. Kapsam eksiği iç raporda kaybolmaz.
- Doğrulanmış model sıralamaları ilk sayfalarda, anlamlı geçmiş performans notları daha sonra görünür.
- Sayı ve başlık, gerçekten gösterilen seçili koşuların kapsamıdır; eksik ülkeler tümü tamamlanmış diye sayılmaz.
- Tek yurt içi/tek yurt dışı gönderi düzeni korunur; otomatik ek gönderi veya eski gönderi silme yoktur.
- Render aşaması boş satırları reddeder. Ayrıca gerçek yayın kapısındaki Node ön kontrolü eski politika sürümünü, özel taslağı, boş içerikleri, değişen kapsamı veya süresi geçmiş görselleri erişim anahtarı okunmadan engeller. Verify modu mevcut gerçek yayın makbuzunu doğrulamayı sürdürebilir; bu içerik kalitesine onay vermez.
- Operations kontrol ajanı yayın tesliminden ayrı içerik denetimi yapar. Üst ajan eksik içerik/kapsamı tamamlandı saymaz, aynı gönderiyi körlemesine tekrar yayımlamaz.

Özel taslak, yayımlanmış gönderinin kaydedilmiş verisi temizlenerek oluşturuldu: 55 anlamlı koşu, 24 model analizi, 31 geçmiş performans notu. `slide-1.png` model sıralamalarını, `slide-5.png` geçmiş performans bölümünü gösterir. Güncel programın bazı kaynak/sıralama doğrulamaları devam ettiği için bu taslak güncel bir yeni yayın değildir. Orijinal Instagram snapshot/manifest/makbuzları değiştirilmedi.

Doğrulama: 80 test geçti; Playwright ile 10 görselin tamamında taşma kontrolü geçti; ilk model ve geçmiş performans sayfaları ayrıca görsel olarak incelendi. Yerel kontrol raporu 19 Kasım foreign gönderisini `published_race_content_defects` olarak yakaladı; üst denetimde `race_content_quality` tamamlanmış sayılmadı.

Kaynak dosyalar: `server/instagram-news/daily-scope-content.mjs`, `scope-content-preflight.mjs`, `daily-scope-{input,plan,agent}.mjs`, `render-daily-scope.mjs`, ilgili model/form facts dosyaları, `server/operations-control-agent.mjs`, `server/completion-supervisor.mjs`, `server/publish-instagram-introduction.ps1`. Başlangıç kaynak yedekleri çalışma alanındaki `work/scope-content-original/server` içindedir. Büyük veri dosyaları, etkin modeller ve eski tahmin geçmişi değiştirilmedi.
