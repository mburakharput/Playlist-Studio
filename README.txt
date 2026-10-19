Spotify Playlist Manager v3.3

CALISTIRMA
Eski uygulama penceresini kapatin. Bu klasordeki BASLAT.bat dosyasini acin.
Python 3 ve Tkinter gerekir. Harici Python paketi gerekmez.
Spotify'a baglanin, hedef playlist'i secin, listenizi yukleyip Karsilastir'a basin.

v3.3 DEGISIKLIKLERI
- Karsilastirma sonuclari hedef playlist'e baglanir.
- Playlist veya giris listesi degistiginde eski sonuclar temizlenir.
- Farkli playlist'e eski sonuclarla ekleme engellenir.
- Eklemeden once playlist yeniden okunur; zaten bulunan URI'ler atlanir.
- Ayni ekleme istegindeki tekrar URI'ler bir kez islenir.
- Basarili her ekleme grubundan sonra satirlar Zaten var olarak guncellenir.
- Durum kartlari ve secimler ekleme sonrasinda guncellenir.
- Taramayi Iptal Et dugmesi eklendi. Devam eden ag istegi zorla kesilmez;
  tamamlaninca durulur. Bir istegin zaman asimi 30 saniyedir.
- Iptalde veya tarama hatasinda tamamlanan sonuclar korunur.
- Playlist degistiginde eski taramanin sonuclari tekrar ekrana yazilmaz.
- Eski alternatif secim pencerelerinin degismis satirlara uygulanmasi engellenir.
- Geri alma sonrasinda ilgili karsilastirma temizlenir; yeniden tarama gerekir.

SECIMLER
Secilenleri Ekle yalnizca mevcut filtrede gorunen, OK isaretli satirlari kapsar.
Onay penceresinde hedef playlist adi ve secilen benzersiz parca sayisi gorunur.
Geri alma bu oturumdaki son eklemeye aittir; uygulama kapaninca kaybolur.
Mukerrer Bul bilgi amaclidir; otomatik silme yapmaz.
Token yenileme, kalici islem gecmisi ve kaldigi yerden devam bu surume dahil degildir.

TESTLER
python -B -m unittest discover -p "test*.py" -v
Spotify cevaplari taklit edilerek test edilir. Canli hesaba parca eklenmez.
Redirect URI: http://127.0.0.1:8888/callback
