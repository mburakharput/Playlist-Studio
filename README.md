# Playlist Studio 4.3.4

Playlist yönetimi, karşılaştırma, aktarım, yedekleme ve kişisel Hareketli/Slow
düzenlemesi için Windows masaüstü uygulaması.

## Başlatma

Windows paketinde **PlaylistStudio.exe** dosyasını açın. Python kurulumu
gerekmez. Kaynak kod paketinde Python 3 + Tkinter ile **BASLAT.bat** veya
`python app.py` kullanılır. Harici çalışma zamanı paketi gerekmez.

İlk kullanımda Spotify’a bağlanın. Spotify uygulamasının erişim izni ve
geliştirme modu kullanıcı listesi hesabınız için uygun olmalıdır.
Gerekirse Ayarlar bölümünden kendi Client ID’nizi girin.
Yönlendirme adresi: `http://127.0.0.1:8888/callback`.

## Sekmeler

| Sekme | Kullanım |
|---|---|
| Ana Sayfa | Kayıtlı çalışma, etiket, yedek ve işlem sayıları |
| Playlist’ler | Sabitleme; sahiplik/kategori filtreleri; ad, son açılma ve parça sayısı sıralaması; seçili parça kopyalama, taşıma, çıkarma ve sıra düzenleme |
| İçe Aktar | CSV/TSV/Excel sütun eşleme, metin veya şarkı bağlantısı, eşleştirme, alternatif seçimi, kayıtlı çalışmaya devam |
| Karşılaştır | Çoklu liste birleşimi, ortak parçalar, ilk listede olup diğerlerinde olmayan parçalar |
| Hareketli / Slow | Kişisel sınıflandırma, uyumsuzları bulma, kopyalama/taşıma, tekrar temizliği, etiket arşivi |
| Geçmiş ve Yedek | Kalıcı işlem günlüğü, ekleme/çıkarma/sıralamayı geri alma, yedeği yeni playlist olarak geri yükleme |
| Kurallar | Kaynak listeleri kategori/sanatçı/etiket/süre/parça sınırına göre filtreleyip yeni liste hazırlama |
| Ayarlar | Client ID, Windows korumalı oturum, sürüm sayfası |

## Hareketli listede slow parçaları ayıklama

1. Playlist’ler bölümünde listeyi seçip **Yerel not / klasör** ile beklenen
   kategorisini **Hareketli** olarak kaydedin.
2. **Parçaları aç** düğmesine basın.
3. Hareketli / Slow bölümünde parçaları seçip gerçek kategorilerini kaydedin.
   Ctrl ile çoklu seçim, Ctrl+A ile tümünü seçme kullanılabilir.
4. **Uyumsuzları göster** ile Slow işaretlenmiş parçaları görün.
5. Hedef Slow listesini seçin. Önizlemeyi inceleyip kopyalayın veya taşıyın.

Etiketsiz parçalar **Belirsiz** kalır. Listenin adı veya parça adından müzik
enerjisi tahmin edilmez. **Arada** kategorisi kesin çelişki olarak engellenmez.
Bir hedefin kategorisiyle çelişen etiketli parçalar eklenemez. Etiketler ve
listelerin beklenen kategorileri kullanıcı tarafından belirlenir.

Bu sistem Spotify’ın liste dışından önerdiği parçaları veya oynatma ayarlarını
değiştirmez. Otomatik tarama Spotify Audio Features erişimine bağlıdır;
erişim ve veri yoksa parçalar Belirsiz kalır. Aşağıdaki 4.2 bölümüne bakın.

## Çalışmalar, güvenlik ve sınırlar

- Taramada her tamamlanan satır kaydedilir. İptal/hata sonrası kayıtlı çalışmayı
  açıp **Karşılaştır / Devam et** ile devam edebilirsiniz.
- Hedef değişirse önceki eşleştirme sonuçları sıfırlanır.
- Ekleme öncesi playlist yeniden okunur. Aynı URI yeniden eklenmez.
- İçe aktarmadaki seçimler filtrelerden bağımsızdır: **Seçilenleri ekle** tüm
  seçili satırları kapsar. Seçili sayısı ekranda ve önizlemede gösterilir.
- Tek işçi işleri sırayla yürütür. Duraklatma ve iptal devam eden ağ isteğini
  zorla kesmez; istek bitince uygulanır. İptal bekleyen işleri de kuyruktan çıkarır.
  Pencere kapatıldığında etkin istek bitmeden yerel veritabanı kapatılmaz.
- Playlist düzenlemede çoklu seçim, ters seçim ve seçim filtreleme boyunca korunur.
  Silme ve sıra değişikliği yedeklenir; sonradan değişmiş playlist'in geri alması engellenir.
- `Ctrl+F` parça aramasını açar. `Alt+Yukarı/Aşağı` seçili bitişik parçaları taşır.
- Taşıma hedefe ekleme tamamlanınca kaynak URI’leri çıkarır. Kaynaktaki aynı URI
  kopyalarının tamamı etkilenir. Kısmi hatalar işlem günlüğünde tutulur.
- Orijinal listede tekrar temizleme ilk URI kopyasını koruyarak listeyi yeniden
  yazar. İşlem öncesi yedek alınır. Yerel/erişilemeyen/şarkı dışı kayıt varsa
  orijinal temizlenmez; tekrarsız yeni liste seçeneği kullanılmalıdır.
- Farklı baskılar sadece inceleme için gruplanır; otomatik birleştirilmez.
- Yedek geri yükleme yeni bir özel playlist oluşturur; orijinali değiştirmez.
  Yerel ve erişilemeyen URI’ler geri yüklenemez. Yedek ses dosyası içermez.
- Eklemeyi geri alma sonradan eklenmiş aynı URI kopyalarını da etkileyebilir;
  uygulama bunu onay ekranında açıklar.
- Spotify yazma isteğinde bağlantı hatası olursa otomatik tekrar yapılmaz.
  Sonucun belirsiz olduğu durumlarda canlı playlist kontrol edilmelidir.
- Excel desteği ilk çalışma sayfasındaki hücre değerlerini okur. Formüller
  hesaplanmaz; varsa kaydedilmiş değerleri okunur. Eski `.xls` desteklenmez.

Veriler `%LOCALAPPDATA%\SpotifyPlaylistManager` klasöründe tutulur. OAuth
oturumu Windows DPAPI ile korunur; veritabanına token yazılmaz. Çalışma,
etiket ve yedekler Spotify hesabına göre ayrılır. Yerel veritabanının tamamı
şifreli değildir. Bu veri klasörünü GitHub’a yüklemeyin.

## Test ve derleme

```console
python -B -m unittest discover -s tests -v
```

Önceki 4.3 doğrulamasında 85 otomatik test başarılıydı. Sonraki değişikliklerin güncel test sonucu ayrıca doğrulanmalıdır. Bunlar 31 eski yanlış eşleştirme örneğinin
reddedilmesini de kapsar. Spotify yanıtları taklit edilmiştir.
Windows EXE açılışı ve sekmeler örnek verilerle kontrol edilmiştir.
Canlı Spotify girişi ve gerçek playlist değişiklikleri henüz doğrulanmamıştır.

Windows uygulama dosyalarını Setup üretmeden yeniden oluşturmak için `build-windows.ps1 -Version 4.3.4` kullanılır. Testler `scripts/test-local-windows.ps1 -IncludeApplicationTests` ile çalıştırılır. Sürüm 4.3.4 yapılandırmasında Inno Setup ile Program Files kurulumu ve Ed25519 manifest doğrulamalı güncelleme kodu bulunur. Windows Authenticode yayıncı imzası yoktur; canlı güncelleme ve kurulum sonuçları ayrıca doğrulanmalıdır.

Örnek verilerle açmak için:

```console
python app.py --demo --data-dir demo-data
```

Ürün kararları: [PROJE_PLANI.md](PROJE_PLANI.md).
Teslim kapsamı ve kalan doğrulama: [DURUM.md](DURUM.md).

## Spotify kaynakları

- [Güncel erişim ve kota koşulları](https://developer.spotify.com/documentation/web-api/concepts/quota-modes)
- [Token yenileme](https://developer.spotify.com/documentation/web-api/tutorials/refreshing-tokens)
- [Playlist oluşturma](https://developer.spotify.com/documentation/web-api/reference/create-playlist)
- [Playlist öğesi çıkarma](https://developer.spotify.com/documentation/web-api/reference/remove-items-playlist)
- [Audio Features — kullanımdan kaldırılmış uç nokta](https://developer.spotify.com/documentation/web-api/reference/get-audio-features)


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

## Yerel Windows testleri (Actions kullanmadan)

`powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\test-local-windows.ps1 -IncludeApplicationTests` komutu testleri geçici kullanıcı veri diziniyle çalıştırır. Kurulum yapmaz, kişisel Spotify verilerine dokunmaz. Gerçek kurulumu ayrı test ortamında doğrulamadan yeni sürüm yayımlamayın.

## İşlem kuyruğu modülü

Arka plan iş sıralaması, duraklatma/iptal, kuyruk penceresi ve ana Tk iş parçacığına sonuç aktarımı `queue_controller.py` modülüne ayrılmıştır. `app.py` bu modülü `QueueController` üzerinden kullanır; işlevlerin mevcut arayüz davranışı korunmuştur. Yerel testler `tests/test_queue_shutdown_safety.py` ve `tests/test_ui.py` içindedir. Bu adımda Spotify üzerinde canlı işlem yapılmaz ve yeni yayın oluşturulmaz.

## Yerel veritabanı yedeği

**Geçmiş ve Yedek → Veritabanını yedekle** işlemi yalnızca kullanıcı dosya konumu seçip açıkça onayladıktan sonra çalışır. İşlem Spotify bağlantısı gerektirmez; SQLite WAL verileri tutarlı şekilde kopyalanır, kaynak veritabanı değiştirilmez, mevcut bir dosyanın üzerine yazılmaz. Yedek `.sqlite3` şifrelenmemiştir ve yerel playlist bilgileri, etiketler ve geçmiş kayıtlarını barındırabilir; oturum anahtarını (`session.dpapi`) ve ayar dosyasını içermez. Yedeği güvenli bir yerde saklayın. Bu seçenek Spotify playlist yedeği/geri yükleme işlemlerinden ayrıdır ve otomatik geri yükleme yapmaz.

## İşlem Merkezi görünümü

Alt çubuktaki **İşlem Merkezi** düğmesi çalışan işin adını, bekleyen işleri ve toplam bekleyen iş sayısını gösterir. İşin durumu *Hazır*, *Çalışıyor*, *Duraklatıldı* veya *İptal bekleniyor* olarak belirtilir. Duraklat/Devam et ve İptal et düğmeleri, işlem durumuna göre etkinleştirilir. İşlem Merkezi yalnız mevcut kuyruğu görüntüler; liste güncellemesi işleri tüketmez. Spotify istekleri ortasında zorla sonlandırma veya tamamlanmamış yazma işlemlerinin otomatik yeniden denenmesi yapılmaz. Bu davranış `tests/test_queue_shutdown_safety.py` içinde test edilir.

## Playlist görünüm modülü

`playlist_view_controller.py` playlist filtreleme/sıralama, yerel sabitleme ve parça listesinin görünüm/seçim yönetimini `app.py` dışına taşır. Sıra bilgisi olmayan parçalar artık aynı boş sıra anahtarından dolayı birlikte seçilmez; seçim satır nesnesine göre korunur. Arama kutularında **Esc** ile filtre temizlenebilir, seçim özeti görünen ve toplam parça sayısını ayrı gösterir. Spotify veri değiştirme işlemleri mevcut güvenlik kontrollerinde kalır. Yerel regresyon testleri `tests/test_ui.py` içindedir.

## Playlist değişiklik önizlemesi

Parça **çıkarma** ve **sıralama** işlemleri, değişiklik yapılmadan önce seçilen parçaları ve playlist konumlarını gösteren salt okunur bir onay penceresi açar. Sıralama önizlemesi yönü ve yer değiştirilecek komşu parçayı da açıklar. Kullanıcı onayı olmadan işlem kuyruğuna Spotify yazma isteği eklenmez. Aynı URI'ye sahip tekrarlar ayrı konumlarıyla belirtilir. Sıra bilgisi eksik, yinelenmiş veya sınır dışında seçimler reddedilir. İşlem başladığında mevcut `Library` katmanı yeniden canlı liste/yedek güvenlik kontrollerini uygular. Önizleme Spotify'daki olası eş zamanlı değişiklikleri tek başına kilitlemez. Regresyon testleri `tests/test_edit_preview.py` ve `tests/test_ui.py` içindedir.

## Taşıma ve önizleme sonrası değişiklik güvenliği

Bir playlistten diğerine **taşıma** yapılırken önce kaynak yedeklenir, sonra hedefe kopyalama tamamlanır. Kaynağı silmeden hemen önce kaynak girişleri yedekteki hâliyle yeniden karşılaştırılır; farklıysa kaynak silme durdurulur ve hedefte oluşturulan kopya korunur. Kaynakta bulunmayan veya geçersiz parça seçimi de işlem öncesi reddedilir. **Çıkarma** için seçili konumların URI'leri, **sıralama** için tüm playlist URI sırası onay anında kaydedilir ve canlı kaynak yedeğiyle tekrar karşılaştırılır. Uyuşmazlıkta hiçbir silme/sıralama isteği gönderilmez. Bu kontroller yeni bir playlist değişikliğinin aynı anda gerçekleşmesini tamamen kilitlemez; Spotify snapshot kontrolleri ve operasyon kayıtları ayrıca korunur. Çevrimdışı regresyon testleri `tests/test_library.py` ve `tests/test_ui.py` dosyalarındadır.

## Çok parçalı eklemelerde değişiklik kontrolü

100 parçadan büyük ekleme işlerinde her tamamlanmış gruptan sonra Spotify'ın döndürdüğü `snapshot_id` kaydedilir. Sıradaki gruba geçmeden önce playlist'in canlı snapshot kimliğiyle karşılaştırılır. Beklenmeyen değişiklik veya eksik snapshot kimliği varsa yeni yazma isteği gönderilmez; önceki başarılı gruplar işlem günlüğünde kalır ve kullanıcının canlı listeyi kontrol etmesi istenir. Yazma işlemleri otomatik yeniden denenmez. Regresyon testleri `tests/test_library.py` içindedir.

## Çok gruplu playlist geri yükleme güvenliği

Playlist yedeği yeni bir Spotify listesine geri yüklenirken 100 parçalık gruplar kullanılır. İlk başarılı grup sonrası `snapshot_id` kaydedilir; sıradaki grup öncesi yeni listenin canlı snapshot kimliği doğrulanır. Playlist dışarıdan değiştirilirse veya snapshot kimliği eksikse sonraki grup gönderilmez, tamamlanmış parçalar korunur ve işlem **Kısmi geri yükleme** olarak kaydedilir. Başarısız işlem otomatik olarak yeniden başlamaz. Aynı URI tekrarları özgün sırayla korunur. Bu denetimler `tests/test_library.py` içindeki çevrimdışı testlerle kapsanır.

## Tekrar temizliği ve işlem kurtarma ayrıntıları

Orijinal playlist üzerinde aynı URI tekrarlarını temizlemek yalnız **en fazla 100 benzersiz parçadan** oluşan sonuçlarda tek bir Spotify PUT isteğiyle yapılır. 100'den fazla benzersiz kayıt varsa işlem yazmadan reddedilir; önizleme ekranındaki **Aynı URI tekrarları olmadan yeni liste oluştur** yolu tercih edilir. Böylece birden fazla toplu yazmanın orijinal playlist'i yarım bırakması önlenir. Spotify isteğinin sonucu belirsiz kalırsa işlem günlüğü ve önceki yedek korunur; otomatik yeniden deneme yapılmaz.

**Geçmiş ve Yedek → İşlem ayrıntısı**, yalnızca seçilen yerel işlem kaydını okur: durum, eklenen/çıkarılan/yazılan sayıları ve işlem öncesi yedeğin bulunup bulunmadığı gösterilir. Bu pencere geri yükleme veya Spotify değişikliği başlatmaz. `tests/test_library.py` ve `tests/test_ui.py` regresyon kapsamındadır.

## İşlem geçmişinden kurtarma yedeğini bulma

**Geçmiş ve Yedek → İşlemin yedeğini seç** düğmesi, seçilen işlem kaydının bağlı yedeğini listede işaretler. Önce yedeğin aynı hesap kapsamındaki yerel depoda gerçekten bulunduğu ve beklenen playlist/giriş alanlarını içerdiği denetlenir. Kayıt eksikse veya liste güncel değilse kullanıcı bilgilendirilir. Yedeği seçmek **Spotify üzerinde geri yükleme başlatmaz**; yeni playlist oluşturmak için kullanıcı ayrıca **Yedekten yeni liste oluştur** işlemini onaylamalıdır. Bu davranış `tests/test_ui.py` ile doğrulanır.

## Geçmiş ve Yedek — toplu arayüz sağlamlaştırması

**Yenile** sonrası seçili işlem ve seçili yedek, kayıt kimliğine göre korunur; ilgili kayıt artık bulunmuyorsa seçim temizlenir. Eksik playlist bilgisi içeren yerel yedek kayıtları geçmiş görünümünü çökertmez, **Yedek bilgisi eksik** olarak listelenir. Böyle bir yedekten **Yedekten yeni liste oluştur** başlatılmaz. İşlem ayrıntıları eksik/geçersiz kurtarma kaydını kullanılabilir olarak tanıtmaz. Bu işlemler salt okunur arayüz kontrolüdür; Spotify veya kurulu uygulama verisi değiştirilmez. Regresyon testleri `tests/test_ui.py` içindedir.

## İşlem Merkezi ve playlist kısayolları — toplu iyileştirme

**İşlem Merkezi** yalnız bir pencere açar: ikinci kez çağrıldığında mevcut pencere öne getirilir; kapandıktan sonra yeniden açılabilir. Boş kuyrukta **Bekleyen iş yok** mesajı gösterilir. Kuyruk değişmemişse liste gereksiz yere yeniden çizilmez; değiştiğinde mevcut satır seçimi mümkün olduğunca korunur. `Esc` pencereyi kapatır. Kuyruk verileri yalnız okunur; duraklatma ve iptal davranışları korunmuştur.

**Playlist’ler** ekranında playlist tablosunda `Ctrl+F` playlist aramasına, parça tablosunda `Ctrl+F` parça aramasına odaklanır. Arama kutularında `Ctrl+A` bütün metni seçer; `Esc` filtreyi temizler. Regresyon testleri `tests/test_queue_shutdown_safety.py` ve `tests/test_ui.py` dosyalarındadır.

## Kuyruk hataları ve arama — toplu güvenilirlik paketi

İşlem Merkezi hata penceresinde **başarısız işin adı** gösterilir; hata durumunda aynı iş otomatik baştan çalıştırılmaz. Kuyruk satırları güncellenirken yinelenen iş adları birbirine karıştırılmaz: yalnız aynı konumdaki aynı satırın seçimi korunur. Playlist ve parça aramalarında girilen ifadenin başındaki/sonundaki boşluklar arama için yok sayılır; kullanıcı kutusundaki asıl metin değiştirilmez. Bu düzenlemeler `tests/test_queue_shutdown_safety.py` ve `tests/test_ui.py` içindeki çevrimdışı testlerle kapsanır.

## Çoklu seçim, filtre sıfırlama ve bekleyen işler

Playlist listesinde birden fazla kayıt seçildiyse sıralama ve filtre değişikliklerinde **görünür kalan tüm seçimler** playlist kimliğine göre korunur. Filtre nedeniyle görünmeyen kayıtlar seçili kalmaz. **Filtreleri sıfırla** düğmesi aramayı, yalnız sabitlenenleri, sıralama, sahiplik ve kategori filtrelerini varsayılana döndürür; Spotify'da değişiklik yapmaz.

**İşlem Merkezi → Bekleyenleri temizle** yalnızca sıradaki işleri kuyruktan kaldırır. Çalışan işe iptal sinyali göndermez ve uygulama kapanış işaretini korur. **İptal et** düğmesi önceki davranışını sürdürür. İşlemin kaldırılması kullanıcıya durum satırında bildirilir. Regresyon testleri `tests/test_ui.py` ve `tests/test_queue_shutdown_safety.py` içindedir.

## İşlem kuyruğu kapanış güvenliği

**İptal et**, çalışan işin iptal sinyalini ayarlar ve yalnız bekleyen işleri kaldırır; uygulamanın worker kapanış işareti (`None`) kuyrukta korunur. Bekleyen iş sayısı kuyruk görev sayacıyla birlikte güncellenir. Çalışan iş yok ama bekleyen iş varsa İşlem Merkezi artık **Bekliyor** durumunu gösterir; boş kuyrukta **Hazır** gösterilir. **Filtreleri sıfırla**, filtre değerlerini önce varsayılanlarına getirip arama değişkeninden tek son yenileme tetikler. Bu davranışlar `tests/test_queue_shutdown_safety.py` ve `tests/test_ui.py` ile kapsanır.

## Duraklatma/iptal durumu ve seçili playlist özeti

İptal sinyali verilmiş etkin iş yeniden duraklatılamaz. **Duraklat / Devam et** durum satırında etkin işin adını, **İptal et** ise gerçekten çalışan iş olup olmadığını belirtir; iptal edilen işlerin tamamlanmış adımları korunur. İşlem Merkezi ve worker hata/iptal bildirimi iş adını içerir. Playlist listesinin özet satırı, filtrelenmiş toplamın yanında o anda **görünür olarak seçili kayıt sayısını** gösterir; filtre dışındaki seçimler korunmuş gibi gösterilmez. `tests/test_queue_shutdown_safety.py` ve `tests/test_ui.py` bu davranışları sınar.

## Playlist kataloğu yenileme ve hedef seçim güvenliği

Spotify playlist kataloğu yenilendiğinde **İçe Aktar**, **Taşı/Aktar** ve diğer playlist hedef açılır kutuları seçimi satır sırasına göre değil playlist kimliğine göre korur. Karşılaştırma ve kural kaynaklarındaki çoklu seçimler de yeni sıra ve güncellenmiş adlarla eşleştirilir. Spotify'da artık mevcut olmayan hedefler ve kaynaklar seçili bırakılmaz. Geçersiz/eski bir playlist satırı seçimi işlem başlatmadan anlaşılır hata verir. İşlem Merkezi'nde çalışan iş olmadan bekleyen iş varsa liste başlığında **Sıradaki işler** gösterilir. Bu kontroller canlı Spotify yazma işlemi başlatmadan `tests/test_ui.py` ve `tests/test_queue_shutdown_safety.py` kapsamında test edilir.

## İşlem sonucu ve playlist seçim güvenliği

Arka plan işi başarıyla bitse bile sonuçları ekrana uygulayan `done` geri çağrısı hata verirse **Tamamlandı** mesajı gösterilmez; hata, ilgili işlem adıyla birlikte bildirilir. Tek bir playlist üzerinde çalışan menü eylemleri birden fazla playlist seçiliyse açıklayıcı hata vererek yanlış listeyi düzenleme riskini engeller. Playlist listesinin sıralaması değiştiğinde görünür seçimlerin yanı sıra klavye odaklı satır da playlist kimliği üzerinden korunur. Bunlar `tests/test_queue_shutdown_safety.py` ve `tests/test_ui.py` içinde test edilir.

## Hesap değişimi sırasında sonuç ve sahiplik güvenliği

Arka plan işlemi Spotify hesabı A için başladıktan sonra sonucu arayüzde uygulanmadan hesap B'ye geçilmişse, sonuç geri çağrısı durdurulur; yeni hesabın görünümüne veya verilerine eski sonuç yazılmaz ve işlem yanlışlıkla **Tamamlandı** sayılmaz. **Sahip olduklarım** filtresi, yalnızca sahiplik kimliği bağlı kullanıcıyla eşleşen playlist'leri gösterir; Spotify yanıtında sahip bilgisi bulunmayanlar yanlışlıkla kullanıcıya aitmiş gibi listelenmez. Bu davranışlar gerçek hesap veya Spotify verisini değiştirmeyen regresyon testleriyle korunur.

## Hedef doğrulaması ve geç gelen sonuçların engellenmesi

Playlist hedef kutusunda seçili satırın görüntülenen adı ve Spotify kimliği, güncel katalogdaki aynı kayıtla uyuşmuyorsa işlem başlatılmaz; hedefin yeniden seçilmesi istenir. Arka plan işi tamamlandıktan sonra uygulama kapanışa geçtiyse, henüz işlenmemiş arayüz sonuç geri çağrıları uygulanmaz ve yanlış **Tamamlandı** bildirimi üretilmez. Hesap değiştirme kontrolü de korunur. `tests/test_ui.py` ve `tests/test_queue_shutdown_safety.py` bu senaryoları sentetik verilerle doğrular.

## Playlist kataloğu doğrulaması ve oturumdan çıkış

Spotify'dan dönen playlist kataloğu **ekran veya yerel katalog değiştirilmeden önce** doğrulanır. Yinelenen Spotify kimlikleri, kimliği veya adı eksik/geçersiz kayıtlar reddedilir; mevcut katalog ve hedef seçimleri korunur. Boş katalog geçerlidir. Spotify oturumu kapatıldığında eski playlist ve parça tabloları ile hedef/kaynak seçim kutuları temizlenir; **yerel katalog, etiketler ve kişisel veritabanı silinmez**. Bu davranışlar `tests/test_ui.py` dosyasında sentetik kayıtlarla sınanır.

## Tek pencere arayüzü — uygulama içi işlemler

Playlist Studio'nun ana sekmeleri korunur. **İşlem Merkezi, yerel playlist tercihleri, sütun eşleme, metin yapıştırma, kayıt seçimi, alternatif şarkılar, otomatik ayrım raporu ve tekrar temizliği** artık ayrı Tk pencereleri yerine ana çalışma alanındaki geçici sekmede açılır. Üstteki **← Geri / Kapat** düğmesi veya `Esc` ile önceki ekrana dönülür; yeniden açılan panel eskisinin yerine geçer. Playlist/şarkı Spotify bağlantıları da tarayıcı açmadan içeride görüntülenip panoya kopyalanabilir.

Uyarılar, işlem onayları, metin girişleri ve dosya açma/kaydetme seçicisi de ana pencere içinde gösterilir; onaylanmadan Spotify yazma işlemi başlatılmaz. Dosya seçici klasörlere girme, üst klasöre çıkma ve tam yol yazmayı destekler. Kayıtta mevcut dosyanın üzerine yazmak için ayrıca **Evet / Onayla** gerekir. İşlem akışlarındaki hata/yedek güvenliği korunur. Gerçek Windows kurulum yardımcısı, güncellemeyi uygulamak için uygulama kapandıktan sonra ayrı sistem işlemi olarak başlatılır; tek pencere kuralı yalnız Playlist Studio'nun kendi açık arayüzü içindir.

Ayrı pencere yerine gömülü sayfa kullanımı ve bazı giriş/onay/dosya akışları `tests/test_ui.py` kapsamında regresyon testlerine eklendi. Bu sürümün gerçek Windows görüntü ve erişilebilirlik kontrolleri ayrıca yapılmalıdır.

## Tek pencere — dosya seçimi ve küçük ekran iyileştirmesi

Uygulama içi dosya gezgininde **Dosya türü** seçicisi bulunur; CSV, Excel veya diğer desteklenen türler arasında geçiş yapılabilir. Dosya kaydedilirken adın uzantısı yoksa seçilen dosya türünün uzantısı kullanılır. Listeden dosyaya tek tıklama dosya adı alanını doldurur; klasöre girme işlemi mevcut güvenlik ve üzerine yazma onayıyla devam eder. Gömülü işlem sayfalarının uzun başlıkları satıra sığdırılır; **Geri / Kapat** düğmesi küçük ekranlarda sağda ayrı tutulur. Yeni Excel uzantısı regresyon testi `tests/test_ui.py` dosyasındadır.

## Tek pencere — içe aktarma ve kayıt seçimi son kontrolleri

İçe aktarmada geçersiz satırlar için çıkan **Devam edilsin mi?** onayı reddedilirse gömülü sütun eşleme/metin yapıştırma sayfası ve kullanıcının girdisi korunur; yeni çalışma oluşturulmaz. Kabul edilirse çalışma oluşturulur ve geçici panel kapanır. Kayıtlı çalışma ve rapor seçimi artık tek satırla sınırlıdır; Enter, çift tıklama veya Aç düğmesiyle çalışır. Gömülü dosya seçicide Enter/çift tıklama, klasörü açar veya dosyayı seçerek işlemi tamamlar. Bu arayüz akışlarının regresyonları `tests/test_ui.py` içinde bulunur. Tüm Windows paketi testleri bu değişikliklerden sonra ayrıca çalıştırılmalıdır.

## Windows testlerinde dosya seçici beklemesini önleme

Tek pencere dosya seçicisinin Enter ve çift tıklama kısayolları korunur. Tk test penceresi gizliyken gönderilen sentetik Enter olayı Windows'ta güvenilir biçimde işlenmediği için dosya seçimi regresyon testi kısayol bağlarını doğrulayıp eşdeğer görünür seçim düğmesini kullanır. Testin takılması durumunda gecikmeli Vazgeç koruması devreye girerek başarısızlığın raporlanmasına izin verir. Uygulamanın gerçek dosya seçme ve onay akışları değiştirilmedi.

## Windows uygulama derlemesi — Setup olmadan

Proje kökünde PowerShell ile `./build-windows.ps1 -Version 4.3.4` çalıştırın (`-Version` zorunludur). Betik mevcut sabitlenmiş Python derleme bağımlılıklarını hazırlar ve geçici kullanıcı profilini kullanan yerel testleri çalıştırır. Testler geçerse yalnızca uygulama EXE'si ve çalışması için gereken dosyalar üretilir. Çıktı `dist/PlaylistStudio.exe` ve aynı `dist/` dizinindeki bağımlılıklardır. Ana dosya `windows-build.json` içindeki `executable` anahtarıyla da belirtilir.

Sürüm uygulamanın başlık/sürüm göstergesinde, derlenmiş güncelleme kimliğinde ve Windows EXE dosya/ürün sürümünde aynı değerden üretilir. Derleme sırasında `update_config.py` geçici olarak hazırlanır ve işlem başarılı veya başarısız olsa da kaynak dosyanın önceki içeriği geri yazılır. `release-config.json` dosyasındaki güvenilir Ed25519 açık anahtarına, yayın reposuna veya kalıcı sürüm ayarlarına dokunulmaz. Önceki `dist/` çıktısı yalnız başarılı yeni derlemeden sonra değiştirilir.

Bu komut **Inno Setup çağırmaz**, Setup EXE'si oluşturmaz, uygulamayı kurmaz veya yayınlamaz. Mevcut `packaging/setup.iss` ve mevcut CI'daki kurulum, yükseltme ve veri koruma akışları ayrı aşamada korunur. Kurulum paketi ve imzalı yayın hazırlığı ayrıca incelenmeli; farklı sürümle gerçek kurulum testi bu derleme adımıyla yapılmış sayılmaz.
