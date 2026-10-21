# v4.1 teslim durumu — 21 Ekim 2026

## Uygulandı

- Sekiz sekmeli Türkçe masaüstü arayüzü; tablo arama, kaydırma ve çoklu seçim.
- Playlist oluşturma, ad/açıklama ve kapak yükleme, kopyalama, yerel klasör/not.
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
- Python gerektirmeyen Windows EXE ve kaynak kod paketi.
- Ürün planı, kullanım kılavuzu ve bu durum dosyası kalıcı olarak kaydedildi.

## Doğrulandı

- 53 otomatik test; 31 eski yanlış eşleşme alt örneği dahil.
- Windows DPAPI şifreleme/geri okuma ve kullanıcı verilerinin hesap ayrımı.
- Başarısız hedef eklemesinde kaynağın silinmemesi; kısmi işlemin günlüğü.
- İptal ve devam, filtre altında seçim koruma, eski hedefe ekleme engeli.
- Windows EXE açılışı: sürüm 4.1.0, sekme sayısı 8, normal çıkış.
- Gerçek pencere örnek verilerle görüntülendi.

## Dış erişim / sonraki ürün aşaması

- Gerçek Spotify hesabında uçtan uca giriş ve ekleme/taşıma/geri alma testi
  yapılmadı. Testlerde hesap üzerinde gerçek değişiklik oluşturulmadı.
- Otomatik tempo/enerji sınıflandırması etkin değil; kullanıcı etiketleri esas.
- Kişiye özel öneri/AI sistemi kurulmadı; Spotify içerikleri bir modele gönderilmez.
- Özgün koyu tema, sol menü, ana sayfa kartları ve kategori renkleri uygulandı. Albüm kapaklarının tablo içinde gösterimi henüz yok.
- Windows EXE taşınabilir pakettir; imzalı kurulum sihirbazı ve otomatik güncelleme
  kurulumu yok. Sürüm sayfası tarayıcıda açılır.
- Diğer müzik servisleri, bulut eşitleme ve herkese açık çok kullanıcılı dağıtım
  ayrıca servis erişimi ve ürün kararı gerektirir.

Bu dosya kapsamın tamamının canlı ortamda doğrulandığı anlamına gelmez.

