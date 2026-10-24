# Playlist Studio 4.3 — tek paket

Bu ZIP hem kullanıma hazır Windows uygulamasını hem de düzenlenebilir kaynak
kodun tamamını içerir. İkisini ayrı indirmeye gerek yoktur.

```text
Playlist_Studio_v4.3/
  PlaylistStudio.exe     Uygulamayı açar; Python gerekmez
  BENI_OKU.md                    Bu kılavuz
  KAYNAKLA_CALISTIR.bat          Python ile kaynak kodu çalıştırır
  YENIDEN_DERLE.bat              Kaynak koddan EXE'yi yeniden üretir
  kaynak_kod/
    app.py                      Ekranlar ve iş akışları
    ui.py                       Koyu tema, sol menü, kartlar ve eylem yerleşimi
    spotify.py                  Spotify bağlantısı ve token yenileme
    library.py                  Playlist işlemleri ve sınıflandırma
    matching.py                 Eşleştirme
    storage.py                  Kalıcı kayıt ve korumalı oturum
    tests/                      Otomatik testler
    README.md                   Ayrıntılı işlev kılavuzu
    PROJE_PLANI.md              Kalıcı ürün planı
    DURUM.md                    Uygulanan ve dış erişime bağlı işler
```

## Kullanım

ZIP'in tamamını bir klasöre çıkartın. PlaylistStudio.exe dosyasını açın.
Kaynak kod EXE'nin yanında bulunur, ancak EXE kendi gömülü koduyla çalışır.
`kaynak_kod` içindeki bir dosyayı düzenlemek var olan EXE'yi kendiliğinden
değiştirmez. Değişikliği Python ile denemek için KAYNAKLA_CALISTIR.bat;
EXE'ye geçirmek için uygulamayı kapatıp YENIDEN_DERLE.bat kullanın.
Kaynakla çalıştırma ve derleme için Python 3 gerekir. Derleme ilk çalıştırmada
resmi Python paket deposundan PyInstaller indirir.

## Yeni görünüm

Özgün Playlist Studio tasarımı: antrasit yüzeyler, açık mint vurgular, sol
çalışma alanı menüsü, büyük başlıklar, görsel ana sayfa, durum kartları ve
okunabilir müzik tabloları. Spotify logosu veya görsel varlıkları kullanılmaz.
Hareketli parçalar mint, Slow parçalar lila renkle işaretlenir. İşlevlerin
tamamı önceki sürümün veri formatıyla çalışır.

## Kayıtlar

Mevcut ayarlar, çalışmalar ve etiketler `%LOCALAPPDATA%\SpotifyPlaylistManager`
klasöründe kalır. Bu paket gerçek hesap verisi veya oturum bilgisi içermez.

85 otomatik test başarılıdır. EXE açılışı ayrıca kontrol edilir.
Canlı Spotify değişiklikleri henüz doğrulanmamıştır. Otomatik Hareketli/Slow önerileri Spotify tempo/enerji verisine erişim gerektirir.
Erişim yoksa eksik veriler Belirsiz kalır; kişisel etiketler korunur.

## 4.3: playlist düzenleme kolaylıkları

Playlist’ler ekranında listeleri sabitleyebilir; ad, son açılma, parça sayısı,
sahiplik ve kategoriye göre arayıp filtreleyebilirsiniz. Seçili parçaları aynı
ekrandan başka listeye kopyalayabilir/taşıyabilir, çıkarabilir veya sıralayabilirsiniz.
Silme ve sıra değişikliği öncesi yedek alınır; işlem geçmişinden snapshot kontrolüyle
geri alınabilir. `Ctrl+F` parça aramasını açar; `Alt+Yukarı/Aşağı` seçili bitişik
parçaların sırasını değiştirir.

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
