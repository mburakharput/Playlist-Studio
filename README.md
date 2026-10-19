# Spotify Playlist Manager v3.3

Python ve Tkinter ile Spotify çalma listelerini karşılaştırma ve yönetme uygulaması.

## Çalıştırma

Python 3 ve Tkinter gerekir. Harici Python paketi gerekmez.

1. Depoyu indirin ve ZIP dosyasını çıkartın.
2. Windows üzerinde `BASLAT.bat` dosyasını açın.
3. Spotify'a bağlanın ve hedef playlist'i seçin.
4. Şarkı listesini yapıştırın veya CSV açın, ardından **Karşılaştır** düğmesine basın.
5. Sonuçları inceleyip seçilen parçaları ekleyin.

Alternatif çalıştırma:

```console
python spotify_playlist_manager_v3.3.py
```

Spotify girişi için tarayıcı, internet ve Spotify uygulamasının erişim izinleri gerekir.
OAuth yönlendirme adresi: `http://127.0.0.1:8888/callback`.

## Özellikler

- Liste yapıştırma, CSV içe ve dışa aktarma.
- Sanatçı ve şarkı adına göre eşleştirme; alternatif kaydı elle seçme.
- Durum ve metin filtreleri, renkli sonuçlar ve durum sayaçları.
- Toplu ekleme, mükerrer tarama ve oturumdaki son eklemeyi geri alma.

## v3.3 yenilikleri

- Sonuçlar karşılaştırılan playlist'e bağlanır; hedef veya giriş değişince temizlenir.
- Eklemeden önce playlist yeniden okunur ve mevcut URI'ler atlanır.
- Başarılı ekleme grupları satırlara ve sayaçlara yansır.
- Tarama iptalinde tamamlanan sonuçlar korunur; devam eden ağ isteği tamamlanınca durulur.
- Eski alternatif pencerelerinin değişmiş satırlara uygulanması engellenir.

**Seçilenleri Ekle**, mevcut filtrede görünen ve `OK` işaretli satırları kapsar.
Geri alma bilgisi uygulama kapanınca kaybolur. Mükerrer tarama otomatik silme yapmaz.

## Testler

```console
python -B -m unittest discover -p "test*.py" -v
```

31 otomatik test ve gizli Tkinter penceresinde başlangıç kontrolü başarılıdır.
Spotify API cevapları testlerde taklit edilmiştir; canlı Spotify işlemleri doğrulanmamıştır.

Ayrıntılar: [README.txt](README.txt) ve [test raporu](TEST_RAPORU.txt).
