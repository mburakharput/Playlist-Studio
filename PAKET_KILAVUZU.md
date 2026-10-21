# Playlist Studio 4.1 — tek paket

Bu ZIP hem kullanıma hazır Windows uygulamasını hem de düzenlenebilir kaynak
kodun tamamını içerir. İkisini ayrı indirmeye gerek yoktur.

```text
Playlist_Studio_v4.1/
  SpotifyPlaylistManager.exe     Uygulamayı açar; Python gerekmez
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

ZIP'in tamamını bir klasöre çıkartın. SpotifyPlaylistManager.exe dosyasını açın.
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

53 otomatik test başarılıdır. EXE açılışı ayrıca kontrol edilir.
Canlı Spotify değişiklikleri henüz doğrulanmamıştır. Hareketli/Slow ayrımı
kullanıcı etiketlerine dayanır; otomatik tempo analizi etkin değildir.
