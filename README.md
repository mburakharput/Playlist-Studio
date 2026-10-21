# Playlist Studio · Spotify Playlist Manager 4.1

Playlist yönetimi, karşılaştırma, aktarım, yedekleme ve kişisel Hareketli/Slow
düzenlemesi için Windows masaüstü uygulaması.

## Başlatma

Windows paketinde **SpotifyPlaylistManager.exe** dosyasını açın. Python kurulumu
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
| Playlist’ler | Arama, oluşturma, ad/açıklama, kapak yükleme, kopyalama, yerel klasör/not, parça arama, dışa aktarma |
| İçe Aktar | CSV/TSV/Excel sütun eşleme, metin veya şarkı bağlantısı, eşleştirme, alternatif seçimi, kayıtlı çalışmaya devam |
| Karşılaştır | Çoklu liste birleşimi, ortak parçalar, ilk listede olup diğerlerinde olmayan parçalar |
| Hareketli / Slow | Kişisel sınıflandırma, uyumsuzları bulma, kopyalama/taşıma, tekrar temizliği, etiket arşivi |
| Geçmiş ve Yedek | Kalıcı işlem günlüğü, eklemeyi geri alma, yedeği yeni playlist olarak geri yükleme |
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
değiştirmez. Audio Features erişimine dayanan otomatik sınıflandırma etkin değildir.

## Çalışmalar, güvenlik ve sınırlar

- Taramada her tamamlanan satır kaydedilir. İptal/hata sonrası kayıtlı çalışmayı
  açıp **Karşılaştır / Devam et** ile devam edebilirsiniz.
- Hedef değişirse önceki eşleştirme sonuçları sıfırlanır.
- Ekleme öncesi playlist yeniden okunur. Aynı URI yeniden eklenmez.
- İçe aktarmadaki seçimler filtrelerden bağımsızdır: **Seçilenleri ekle** tüm
  seçili satırları kapsar. Seçili sayısı ekranda ve önizlemede gösterilir.
- Tek işçi işleri sırayla yürütür. Duraklatma ve iptal devam eden ağ isteğini
  zorla kesmez; istek bitince uygulanır. İptal bekleyen işleri de kuyruktan çıkarır.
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

53 otomatik test başarılıdır. Bunlar 31 eski yanlış eşleştirme örneğinin
reddedilmesini de kapsar. Spotify yanıtları taklit edilmiştir.
Windows EXE açılışı ve sekmeler örnek verilerle kontrol edilmiştir.
Canlı Spotify girişi ve gerçek playlist değişiklikleri henüz doğrulanmamıştır.

Windows paketini yeniden üretmek için `DERLE.bat` kullanılır (derleme için
PyInstaller indirilir). EXE imzalı değildir; otomatik güncelleme kurulumu yoktur.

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

