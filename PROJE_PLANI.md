# Spotify Playlist Manager — ürün planı

21 Ekim 2026 — Bu sohbetin kararları ve uygulama kapsamı.

## Kullanıcı hedefi

Playlist oluşturma, düzenleme, karşılaştırma, birleştirme, temizlik, içe/dışa
aktarma, yedekleme ve kayıtlı çalışmalar tek masaüstü uygulamasında toplanacak.
Hareketli listelerde slow parçalar bulunmasını önlemek için kullanıcının
Hareketli / Slow / Arada / Belirsiz sınıflandırması kalıcı tutulacak.
Hiçbir parça yalnızca bulunduğu listenin adına bakılarak sınıflandırılmayacak.

## Uygulama işleri

- Sekmeli Türkçe arayüz, arama, çoklu seçim ve kaydırma çubukları.
- Spotify PKCE girişi, token yenileme, Windows korumalı oturum saklama.
- Geçici GET hatalarında sınırlı yeniden deneme ve kota hatalarının açıklanması.
- Yerel veritabanı: çalışmalar, playlist notları/klasörleri, etiketler, eşleşme
  tercihleri, kurallar, yedekler ve işlem geçmişi. Hesaplar birbirinden ayrılacak.
- Liste oluşturma, ad/açıklama düzenleme, kapak yükleme, kopyalama.
- İki veya daha fazla listeyi ortak/farklı/tekrarsız birleşim olarak inceleme.
- Metin, CSV, TSV ve Excel içe/dışa aktarma; sütun eşleme ve hatalı satırlar.
- Kalıcı eşleştirme tercihleri, albüm/süre/sürüm gösterimi, tarama kaldığı yer.
- URI tekrarları ile olası farklı baskıları ayrı gösterme, temiz kopya üretme.
- Yedek oluşturma ve yedeği yeni playlist olarak geri yükleme.
- Hareketli/Slow etiketleri, uyumsuz kayıt önizlemesi, seçerek kopyalama/taşıma.
- Kurala göre kategori/sanatçı/etiket/süre filtresi ve sonuç limiti.
- Tek işçi ile işlem kuyruğu, duraklat/devam/iptal ve tamamlanan işleri kaydetme.
- Python gerektirmeyen Windows paketini derleme ve sürüm kontrolü.

## Dış erişime bağlı işler

- Canlı Spotify girişi ve gerçek hesapla uçtan uca test kullanıcı oturumu gerektirir.
- Audio Features uç noktası kullanımdan kaldırılmıştır; otomatik tempo/enerji
  sınıflandırması temel özellik olmayacak. Elle verilmiş etiketler esas alınacak.
- Spotify liste dışı önerileri oynatıyorsa etiketleme bunu değiştirmez.
- Herkese açık çok kullanıcılı dağıtım Spotify erişim koşullarına bağlıdır.
- Bulut eşitleme, diğer müzik servisleri ve otomatik güncelleme kurulumu ayrıca
  servis erişimi ve dağıtım kararı gerektirir. Güncelleme kontrolü sürümü gösterecek.

## Doğrulama

Kayıtların yeniden açılması, hesap ayrımı, iptal/devam, eski hedef koruması,
aynı parçayı tekrar eklememe, taşımanın ekleme başarısızken silmemesi, kısmi
başarı günlüğü ve orijinal eşleştirme regresyonları otomatik test edilecek.
Teslimde DURUM.md uygulanmış ve dış erişime bağlı işleri ayrı gösterecek.
