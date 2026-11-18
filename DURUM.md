# v4.3 teslim durumu — 21 Ekim 2026

## Uygulandı

- Sekiz sekmeli Türkçe masaüstü arayüzü; tablo arama, kaydırma ve çoklu seçim.
- Playlist oluşturma, ad/açıklama ve kapak yükleme, kopyalama, yerel klasör/not.
- Playlist sabitleme; sahiplik/kategori filtreleri; ad, son açılma ve parça sayısına göre sıralama.
- Seçili parçaları çıkarma, bitişik parçaları yukarı/aşağı taşıma, başka listeye kopyalama/taşıma.
- Snapshot kontrollü işlem öncesi yedek ve ekleme/çıkarma/sıralama için geri alma.
- İş kuyruğu penceresi, ana sayfada ilk kullanım kısayolu, küçük ekrana uyumlu başlangıç boyutu.
- Çoklu playlist karşılaştırması: tekrarsız birleşim, ortak, fark.
- CSV/TSV/TXT/XLSX içe aktarma; sütun eşleme ve atlanan satır bildirimi.
- CSV/TSV/XLSX ve eşleştirme sonucu dışa aktarma.
- Kayıtlı çalışmalar, satır bazında otomatik kayıt ve taramaya devam.
- Kalıcı manuel eşleştirme tercihleri, albüm/süre/sürüm incelemesi.
- Hareketli/Slow/Arada/Belirsiz kişisel etiketler; kategori çelişkisi engeli.
- Etiket/not arşivi alma-verme, uyumsuzları listeleme, kopyalama ve taşıma.
- URI tekrarı ve olası farklı baskı raporu; temiz kopya ve yedekli özgün temizlik.
- Kalıcı yedek ve işlem günlüğü; ekleme geri alma ve yedeği yeni listeye yükleme.
- Kategori/sanatçı/etiket/süre/sayı kuralı ve yeni liste oluşturma.
- PKCE, token yenileme, Windows DPAPI ile oturum saklama.
- İşlem kuyruğu, duraklat/devam/iptal; sınırlı GET tekrarları ve kota hata ayrımı.
- Kapatma sırasında etkin işin bitmesini bekleme ve güvenli veritabanı kapatması.
- Python gerektirmeyen Windows EXE ve kaynak kod paketi.
- Ürün planı, kullanım kılavuzu ve bu durum dosyası kalıcı olarak kaydedildi.

## Doğrulandı

- 85 otomatik test; 31 eski yanlış eşleşme alt örneği dahil.
- Windows DPAPI şifreleme/geri okuma ve kullanıcı verilerinin hesap ayrımı.
- Başarısız hedef eklemesinde kaynağın silinmemesi; kısmi işlemin günlüğü.
- İptal ve devam, filtre altında seçim koruma, eski hedefe ekleme engeli.
- Windows EXE açılışı: sürüm 4.3.0, sekme sayısı 8, smoke test başarılı.
- Gerçek pencere örnek verilerle görüntülendi.

## Dış erişim / sonraki ürün aşaması

- Gerçek Spotify hesabında uçtan uca giriş ve ekleme/taşıma/geri alma testi
  yapılmadı. Testlerde hesap üzerinde gerçek değişiklik oluşturulmadı.
- Otomatik tempo/enerji önerisi eklendi; Spotify Audio Features erişimine bağlıdır.
  Gerçek hesapta veri erişimi doğrulanmadı; eksik veriler Belirsiz kalır.
- Kişiye özel öneri/AI sistemi kurulmadı; Spotify içerikleri bir modele gönderilmez.
- Özgün koyu tema, sol menü, ana sayfa kartları ve kategori renkleri uygulandı. Albüm kapaklarının tablo içinde gösterimi henüz yok.
- Windows EXE taşınabilir pakettir; imzalı kurulum sihirbazı ve otomatik güncelleme
  kurulumu yok. Sürüm sayfası tarayıcıda açılır.
- Diğer müzik servisleri, bulut eşitleme ve herkese açık çok kullanıcılı dağıtım
  ayrıca servis erişimi ve ürün kararı gerektirir.

Bu dosya kapsamın tamamının canlı ortamda doğrulandığı anlamına gelmez.


## 4.3: playlist düzenleme kolaylıkları

Playlist listesinde sabitleme, sahip/ortak filtreleri, kategori filtresi, ad/parça
sayısı/son açılma sıralaması bulunur. Parça tablosu Spotify'daki özgün konumu
gösterir; seçili parçalar çıkarılabilir, başka listeye kopyalanabilir/taşınabilir
ve bitişik seçimler yukarı/aşağı alınabilir. `Ctrl+F` aramayı açar; `Alt+Yukarı`
ve `Alt+Aşağı` sıra değiştirir. Geri alma yalnızca işlem sonrası snapshot aynıysa
uygulanır; yerel/erişilemeyen kayıt bulunan listelerde sıra değişikliği engellenir.

İş kuyruğu ayrı pencerede etkin ve bekleyen işleri gösterir. İlk kullanım bağlantı
kısayolu ana sayfada, akıllı koleksiyon kuralları kısayolu da ana ekrandadır.

## 4.2: otomatik tarama ve Playlist Studio kimliği

Windows dosya adı `PlaylistStudio.exe`; pencere, dosya özellikleri ve uygulama
simgesi Playlist Studio adını kullanır. Özgün mint/antrasit logo `assets/` içindedir.
Eski veri klasörü aynı kalır; mevcut kayıtlar bu isim değişikliğiyle kaybolmaz.

Playlist’ler ekranında bir kaynak seçin; Hareketli / Slow ekranında “Listeyi
otomatik tara” seçeneğini kullanın. Tempo, enerji ve dans edilebilirlik verisiyle
Hareketli, Slow, Arada önerileri çıkarılır. Bunlar kesin müzik türü tespiti değildir;
raporda nedeni görünür, kategori elle düzeltilebilir. Kişisel etiketler önceliklidir.
Eksik veri Belirsiz kalır. Tarama tek başına playlist değiştirmez.

Raporda kategori seçildiğinde size ait veya ortak çalışılabilir mevcut listeler
kişisel kategori, liste adı ve önbellekteki kategori dağılımına göre önerilir.
Liste adları şarkı kategorisi belirlemek için kullanılmaz. Yeni özel liste isteğe
bağlıdır; Uygula ve son onaydan sonra oluşturulur. Varsayılan kopyalamadır;
kaynaktan çıkarma için taşıma kutusu ayrıca seçilmelidir.

Spotify Audio Features uç noktası kullanımdan kaldırılmıştır; yeni veya kısıtlı
uygulamalarda erişim olmayabilir. 403/404/410 durumunda açıklama gösterilir,
manuel etiketler korunur, veri olmayan parçalar tahminle doldurulmaz.
Kaynak: https://developer.spotify.com/documentation/web-api/reference/get-several-audio-features
Canlı hesapta otomatik veri erişimi ve gerçek liste değişikliği doğrulanmadı.

## 18 Kasım 2026 — tek pencere arayüzüne geçiş (geliştirme dalı)

- Ana sekmeler korunarak **InlinePanel** üzerinden geçici işlem sayfası eklendi.
- İşlem Merkezi, playlist tercihleri, içe aktarma sütun eşlemesi, metin yapıştırma, kayıt/alternatif seçimi, otomatik ayrım raporu ve tekrar temizliği artık `Toplevel` açmadan ana uygulama içinde gösteriliyor.
- Metin girişi, onay, uyarı ve bilgi gösterimi ile dosya açma/kaydetme alanları da uygulama içine alındı. Dosya üzerine yazmak ayrıca onay gerektiriyor.
- Spotify web bağlantısı açan düğmeler URL'yi içeride gösterip kopyalamayı sağlıyor. Otomatik ayrım raporu ve uzun onay metinleri kaydırılabiliyor.
- Panel yaşam döngüsü, geri dönüş, tek pencere, onay, dosya açma ve bağlantı gösterimi için ek regresyon testleri yazıldı.
- **Durum:** Kod geliştirme dalındadır; gerçek Windows görsel ve klavye/erişilebilirlik testleri henüz doğrulanmadı. Gerçek Spotify hesabına veya kurulu uygulamaya yazılmadı. GitHub Actions ve yayın başlatılmadı.

## 18 Kasım 2026 — güncelleme bildirimi test uyumluluğu

Bağımsız `update_ui.install_tk` testleri tam Playlist Studio çalışma alanı oluşturmadan yalnız bir Tk kök penceresi kullanır. Güncelleme bildirimleri, **aynı köke bağlı ve canlı Playlist Studio arayüzü varsa** uygulama içi panele yönlendirilir; ayrı güncelleyici kullanımında önceki Tk bildirim arayüzü korunur. Bu ayrım `tests/test_ui.py` içindeki kök eşleşmesi testiyle güvence altındadır; mevcut `update_tests/test_notifications.py` senaryolarının yeniden çalıştırılması gerekir. Henüz yeni Windows test sonucu doğrulanmadı.

## Tek pencere kullanım kolaylığı — 18 Kasım 2026

Kullanıcının son bildirimine göre önceki tam yerel Windows test paketi başarıyla tamamlandı. Bundan sonra uygulama içi dosya gezgininin tür seçimi (CSV/Excel vb.), tek tıklamayla dosya adı doldurma ve küçük ekranlarda gömülü sayfa Geri/Kapat başlığı düzenlendi. Seçili Excel türüyle `.xlsx` uzantısını doğrulayan yeni arayüz regresyon testi eklendi. **Bu son paketin Windows test sonucu henüz alınmadı.** `main`, yayınlar ve kurulu uygulama değiştirilmiyor.

## Tek pencere seçim korumaları — 18 Kasım 2026

Son kullanıcı bildirimine göre önceki Windows yerel test turu başarılıydı. Yeni geliştirme paketinde, uygulama içi dosya kaydetme alanı seçilen dosya biçimiyle uyuşmayan açık uzantıları reddeder (örneğin Excel seçiliyken `.csv` adı). Eksik uzantılar seçilen biçime göre tamamlanır. Kayıtlı çalışma ve otomatik rapor seçimlerinde yalnızca tek, güncel satır kabul edilir; yanlış veya eksik seçimle işlem başlatılmaz. `tests/test_ui.py` dosyasına bu davranışlar için regresyon senaryoları eklenmiştir. **Bu paketin yeni Windows testleri henüz çalıştırılmadı;** kurulu uygulama, kişisel veri ve sürüm yayını değiştirilmedi.

## Tek pencere kapanış ve küçük ekran kalite paketi — 18 Kasım 2026

- Gömülü bilgi/onay alanları yalnızca ait oldukları canlı Tk kök penceresinde açılabilir; başka köke yanlışlıkla bağlanmaz.
- İşlem Merkezi'nin Duraklat/Devam et ve İptal düğmeleri üst satırda; Bekleyenleri temizle ayrı tam genişlik satırındadır. Dar ekranlarda yatay taşma riski azaltılır.
- Uygulama normal şekilde kapatıldığında gömülü iletişim sistemindeki aktif pencere referansı bırakılır; yeni bir çalışma alanının bağlantısı yanlışlıkla koparılmaz.
- tests/test_ui.py içine çapraz pencere, kapanış bağlantısı ve düğme yerleşimi regresyonları eklendi.
- Son yerel Windows paketi kullanıcının bildirimine göre bu geliştirmelerden önce başarılıydı. Bu paket henüz Windows üzerinde yeniden test edilmedi. Kurulu uygulama ve gerçek Spotify kayıtları değiştirilmedi.

## Yayın öncesi gezinme ve arayüz temizliği — 18 Kasım 2026

- Kullanıcı geçici panel açıkken başka ana sekmeye geçtiyse yeni panelin açılıp kapanması artık o anda seçili ana sekmeye dönüyor; eski panelin önceki kaynak sekmesine yanlış dönülmüyor.
- Sekme kapatılırken oluşabilecek boş/geçersiz seçim durumunda gezinme başlığı güncelleyicisi erken çıkıyor.
- İşlem Merkezi'nde yinelenen ikinci başlık ve mükerrer Escape ataması kaldırıldı; gömülü panelin Geri/Kapat düğmesi ve Escape bağlaması korunuyor.
- tests/test_ui.py içinde yeni sekmeye dönüş, geçersiz gezinme ve tek başlık davranışları doğrulanıyor.
- Önceki hedeflenmiş Windows testi kullanıcı bildirimine göre başarılıydı. Bu paketin tam Windows regresyonu henüz çalıştırılmadı; main, yayınlar ve kişisel veriler değiştirilmedi.

## Yayın öncesi güncelleyici dayanıklılığı — 18 Kasım 2026

Son kullanıcı raporunda önceki tam Windows test paketi başarılıydı. Bu turda güncelleyici, bozuk ama uygulama önekiyle başlayan yayın etiketlerini atlayarak geçerli sürüm keşfine devam edecek şekilde düzenlendi. Geçersiz/boş/aralık dışı HTTPS portları standart UpdateError ile reddediliyor; imzalı manifest ve dosya bütünlüğü kuralları değiştirilmedi. update_tests/test_updates.py içine iki regresyon testi eklendi. Kaynak dosya ve belge temizliği için geniş kapsamlı silme yapılmadı; önce tam dosya envanteri gerekir. Bu yeni güncelleme paketi henüz Windows'ta doğrulanmadı; main dalına birleştirme/yayın yapılmadı.

## Premium arayüz: ortak tasarım + ilk üç ekran (18 Kasım 2026)

- ui.py: ortak Section/Hint/Field/CardTitle metin stilleri, Quiet yardımcı buton stili, section ve labeled_control yardımcıları eklendi.
- Playlist’ler: Kütüphane ve Parçalar bölümleri ayrıldı. Arama, sıralama, kapsam, kategori ve hedef playlist alanları kalıcı etiketlerle gruplandı. Liste/şarkı işlemleri aynı işlevleri çağırmaya devam eder.
- Karşılaştır: kaynak seçimi kartı, kaynak sayacı, işlem türü etiketi ve sonuç açıklaması eklendi. Sayaç katalog yenilemesinde de güncellenir.
- Ana Sayfa: özet ve çalışma alanı bölümleri ortak stile getirildi; bağlantı aktifken ikinci devre dışı Spotify düğmesi gizlenir, oturum kapatılınca geri gelir.
- tests/test_ui.py içine üç yeni işlevsel arayüz regresyonu eklendi. Bu premium paket Windows ortamında henüz test edilmedi; CI/kurulum/yayın yapılmadı. Kalan menüler sonraki tasarım paketinin kapsamındadır.

## Premium arayüz — kalan beş menü (18 Kasım 2026)

- İçe Aktar: kaynak yükleme, hedef playlist, eşleştirme işlemleri ve sonuç filtreleri birbirinden ayrıldı; alanlar kalıcı başlıklar taşıyor.
- Hareketli / Slow: tarama profili, kişisel etiketler, şarkı tablosu ve hedef playlist aktarımı ayrı bölümlerde düzenlendi.
- Geçmiş ve Yedek: işlem geçmişi ve kurtarma yedekleri ortak bölüm başlığı ve açıklamalarıyla ayrıldı; geri alma korumaları değişmedi.
- Kurallar: kaynak seçimi, altı alanlı kural oluşturma formu (iki satır), kayıtlı kurallar ve önizleme sonuçları ayrıldı.
- Ayarlar: Spotify bağlantısı, güncelleme ve gizlilik bölümleri ortak tasarım sistemiyle gruplandı. Client ID ve oturum butonları korunuyor.
- tests/test_ui.py içine 3 yeni regresyon testi eklendi: beş sayfadaki mevcut denetimler, altı kural alanı ve içe aktarma arama bağları.
- Bu görsel düzenleme paketi henüz gerçek Windows testinden geçmedi. main/release ve kişisel veriler değişmedi.

## Premium arayüz regresyon düzeltmesi — 18 Kasım 2026

Kullanıcı Windows testinde 214 testten uygulama arayüzündeki 80 testin aynı App.backup_selected AttributeError ile başlamadığını bildirdi. Neden: premium ekran düzenlemesi sırasında bazı build_* yöntemleri değiştirilirken aralarında kalan 47 işlevsel App metodu kazara silinmişti. Çalışan cc2e420 sürümündeki bütün işlevsel metotlar geri alındı; yeni premium beş menü yerleşimi korundu. tests/test_app_handlers.py her işlev grubunun metot bütünlüğünü Tk açmadan denetliyor. SQLite kilit uyarıları test hazırlığı başarısız kaldığı için geçici test verileriyle ilgili; kullanıcı verileri değiştirilmedi. Düzeltmenin Windows regresyon sonucu bekleniyor.

## Premium kontrol ve kaydırma rötuşu — 18 Kasım 2026

Kullanıcı örnek veri modundaki Playlist’ler ekranında eski tip açılır listeler, kalın ok düğmeli kaydırma çubukları ve kısa pencerelerde altta taşan parça işlemlerini bildirdi. ui.py ortak TCombobox görünümü (odak, kenarlık, seçili öğe renkleri) düzenlendi; ttk.Scrollbar stilleri ok düğmeleri kaldırılarak inceltildi. app.py tablo kaydırma çubuklarını yalnız içerik taşıyorsa gösterir; Playlist’ler sayfası küçük pencere yüksekliğinde dikey kaydırılabilir. Var olan 90 App metodu ve Spotify iş mantığı korunmuştur. tests/test_ui.py içine iki yeni regresyon testi eklendi. Bu son UI paketi için gerçek Windows testi ve görsel onay beklenmektedir; main, kurulum ve kişisel veriler değiştirilmedi.

## Küçük bildirimler — 18 Kasım 2026

Örnek veri ekranında 'Önce bir playlist seçin.' gibi tek adımlı uyarıların tam bir İşlem sekmesine dönüşerek mevcut çalışma alanını kaplaması giderildi. embedded_dialogs.messagebox.showinfo/showwarning/showerror artık aynı Tk kökünde üst sağda kısa süreli (6,5 saniye), elle kapatılabilen küçük kart oluşturur; yeni sekme veya Toplevel açmaz. Yeni bildirim eskisini değiştirir; aktif sekme ve var olan geçici panel korunur. askyesno, askstring ve dosya seçimleri eski kullanıcı onayı davranışını sürdürür. tests/test_ui.py yeni davranışı ve açık inline paneli kapsar. Windows test sonucu henüz alınmadı; main/release ve kullanıcı verileri değiştirilmedi.

## Menü çubuğu ve kompakt alt kontrol grubu — 18 Kasım 2026

Klasik Tk `Güncellemeler` menüsü ve üstteki beyaz şerit kaldırıldı. Güncelleme kontrolü / yeni sürümü indirme ve doğrulama eylemi yalnız Ayarlar > Güncellemeler içindeki aynı dinamik `update_button` üzerinden yürütülüyor. Arka plan sürüm denetimi, kullanıcı bildirimi, installer dosyası doğrulaması, kurulum devri ve kapatma onayı korunuyor. Alttaki İşlem Merkezi, Yenile, Duraklat/Devam ve İptal düğmeleri geniş alana yayılmak yerine tek kompakt sağ grupta eş boyutlu stil ile yerleştirildi; durum solda kaldı. tests/test_ui.py ve update_tests/test_notifications.py menüsüz güncelleme ve alt çubuk düzeni için yenilendi. Windows testlerinin bu turdaki sonucu henüz alınmadı; main / release ve kurulu uygulama değiştirilmedi.
