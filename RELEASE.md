# PlaylistStudio: özel kaynak, açık kurulum dağıtımı

Sürüm: 4.3.4. Kaynak özel repoda tutulur; yalnız Setup, dosya özeti, imzalı sürüm kaydı ve kişisel bilgi içermeyen doğrulama raporları mburakharput/uygulama-guncellemeleri reposuna gönderilir.

## Güven ve imzalama

Windows yayıncı sertifikası kullanılmaz. Kurulumun adı, uygulama, sürüm, etiketi, boyutu ve SHA-256 değeri Ed25519 imzalı kayda bağlanır. Doğrulama libsodium/PyNaCl ile yapılır; uygulama yalnız içine yerleştirilmiş açık anahtara güvenir. Anahtar ağdan alınmaz. İmza eksik/hatalıysa, başka uygulamaya aitse veya sürüm düşürüyorsa kurulum engellenir. İlk Windows kurulumunda bilinmeyen yayıncı uyarısı kalabilir.

Özel anahtar Git, Actions veya uygulamaya konmaz. Çevrimdışı imzalama:
python packaging/release_signing.py sign --key-file <güvenli-dosya> --installer PlaylistStudio-4.3.4-Setup-x64.exe --app PlaylistStudio --tag-prefix PlaylistStudio-v

Komut açık anahtar, uygulama ve sürümü kaynak ayarlarıyla karşılaştırır; manifest.json ve manifest.json.sig üretir. Mevcut anahtar değiştirilmez. Anahtar yedeği ayrı güvenli yerde tutulmalıdır. Kaybolursa yeni anahtarlı Setup'ın elle kurulması gerekir.

## Derleme ve inceleme

İsteğe bağlı Windows CI iş akışı, frozen açılışını ve yalnız geçici GitHub-hosted Windows hesabında gerçek ilk kurulum/aynı paketle yerinde yeniden kurulum/veri koruma/kaldırma kontrolünü çalıştırır. Bu kontrol farklı eski sürümden gerçek kullanıcı verisi geçişinin yerine geçmez. Kullanıcının gerçek verileri testte kullanılmaz. Bağımlılık manifestindeki temel araç release'leri korunur.

Prepare reviewed release draft akışı, aynı commit'in başarılı main-push build run ID'sini doğrular. PUBLIC_RELEASE_TOKEN yalnız açık dağıtım reposu Contents okuma/yazma yetkisiyle kullanılmalıdır. Akış sadece yayımlanmamış taslak oluşturur. İmzalı kayıt ve imza dosyası çevrimdışı hazırlanıp aynı taslağa eklenir. Bütün dosyalar tekrar doğrulanmadan yayımlanmaz. Kişisel veri, anahtar ve yerel günlükler yüklenmez.

## Kullanım

İlk yeni Setup bir kez elle yüklenir. Ardından kurulu uygulama açılıştan sonra ve altı saatte bir denetler. Yeni sürümde bilgi verir; Güncellemeleri kontrol et yalnız sonuç gösterir. Güncelleştir paketi doğrular, mevcut kaydetme ve çalışan iş kontrolleri üzerinden kapanır, kurulum yardımcısı uygulamanın bitmesini bekler ve dosyayı değiştirmeye kapalı tutarak son boyut/özet denetimini yapar. Başarılı kurulumdan sonra uygulama yeniden açılır. Zorla kapatma ve Windows'u zorla yeniden başlatma yapılmaz.

Kaynaktan çalıştırmada requirements-build.txt bağımlılıklarını yükleyin.

## Program Files kurulumu

Sürüm 4.3.4: varsayılan kurulum Program Files altındadır ve kurulum/güncelleme Windows yönetici onayı ister. Uygulama normal kullanıcı haklarıyla çalışır. Kullanıcı verileri program dosyalarından ayrıdır; kaldırma ve yeniden kurulum bu verileri silmez. Eski kullanıcı başına kurulumdan geçişte yeni Setup bir kez elle yüklenmelidir. Eski kurulumu elle farklı dizine taşımayın. İlk kurulumdan sonra kişisel veri ve açılış kontrol edilmeden eski masaüstü klasörlerini kaldırmayın.

## GitHub Actions olmadan yerel doğrulama

Bu geliştirme serisinde GitHub Actions çalıştırılmaz; kaynak kod ayrı dalda tutulur. Windows testlerini yalnızca kullanıcı onaylı, ayrı bir test klasöründe çalıştırın. Test komutu:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\test-local-windows.ps1 -IncludeApplicationTests
```

Betik geçici LOCALAPPDATA kullanır; kurulu uygulama üzerinde paketleme/kurulum/güncelleme yapmaz ve gerçek Spotify playlist'lerini değiştirmez. İlk aşamada Python 3 ve testlerin ihtiyaç duyduğu bağımlılıklar önceden sağlanmalıdır. Gerçek Windows kurulumu ve yükseltme testleri yalnızca ayrı bir test ortamında, ayrıca onayla yapılacaktır. İmza özel anahtarı ve kişisel oturum verileri GitHub'a yüklenmeyecektir.

## İmzalı manifestten kurulum EXE adını seçme

Güncelleyici artık EXE adını sürümden türetmez. Ed25519 imzası doğrulanmış manifestin `name` alanı tek ve güvenli bir Windows `.exe` dosya adı olmak ve uygulama kimliğiyle (`PlaylistStudio-`) başlamak zorundadır. İmzalı ad, GitHub yayın varlığı, sürüm, uygulama kimliği, yayın etiketi, boyut ve SHA-256 birbirine uymalıdır. Yinelenen eşleşme, yol/URL, geçersiz imza veya farklı indirme adresi kurulumdan önce reddedilir.

Çevrimdışı imzalama aracına aktarılacak installer yolu, incelenmiş Setup dosyasının gerçek adıdır. İmza anahtarı asla repoya, loglara veya testlere kopyalanmaz. Sürüm yalnız `release-config.json` dosyasından okunur. Güncel testler `update_tests/test_updates.py` içinde bulunur; Windows üzerinde komut: `powershell -NoProfile -ExecutionPolicy Bypass -File .\\scripts\\test-local-windows.ps1 -IncludeApplicationTests`.

## Güncelleme keşfi dayanıklılık kontrolü

Geçerli öneke sahip fakat biçimi bozuk GitHub sürüm etiketleri güncelleme adayı sayılmaz; mevcut geçerli sürümlerin denetimini durdurmaz. Güvenilir HTTPS adresi denetimi bozuk, boş veya aralık dışı port bilgisini uygulama düzeyinde güvenli biçimde reddeder. İmzalı manifest, Ed25519 açık anahtarı, uygulama/sürüm/etiket eşleşmesi, installer adı, boyut ve SHA-256 koşulları aynen korunur. Regresyonlar update_tests/test_updates.py içindedir. Bu değişiklikler için Windows testi henüz tamamlanmadı; sürüm yayını yapılmadı.
