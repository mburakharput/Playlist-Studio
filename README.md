<p align="center">
  <img src="assets/playlist-studio-128.png" alt="Playlist Studio Logo" width="96" height="96" />
</p>

<h1 align="center">Playlist Studio</h1>

<p align="center">
  <strong>Spotify çalma listelerini düzenleme, karşılaştırma, içe aktarma, yedekleme ve kişisel Hareketli/Slow sınıflandırması için Windows masaüstü uygulaması.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white" alt="Python 3" />
  <img src="https://img.shields.io/badge/Tkinter-Zero%20Deps-4B8BBE" alt="Tkinter" />
  <img src="https://img.shields.io/badge/Spotify-API-1DB954?logo=spotify&logoColor=white" alt="Spotify API" />
  <img src="https://img.shields.io/badge/Platform-Windows-0078D6?logo=windows&logoColor=white" alt="Windows" />
  <img src="https://img.shields.io/badge/License-MIT-indigo" alt="MIT License" />
</p>

<p align="center">
  <a href="README.md"><img src="https://img.shields.io/badge/Dil-Türkçe-E30A17?style=for-the-badge" alt="Türkçe" /></a>
  <a href="README.en.md"><img src="https://img.shields.io/badge/Language-English-2563EB?style=for-the-badge" alt="English" /></a>
</p>

---

## Öne Çıkan Özellikler

- **Playlist Yönetimi:** Sabitleme, sahiplik/kategori filtreleri, parça kopyalama, taşıma, çıkarma ve sıra düzenleme.
- **Esnek İçe Aktarma:** CSV, TSV, Excel sütun eşleme, düz metin veya şarkı bağlantısı üzerinden akıllı parça eşleştirme ve alternatif seçimi.
- **Çoklu Liste Karşılaştırma:** Ortak parçaları bulma, birleştirme ve bir listede olup diğerlerinde olmayan parçaları ayıklama.
- **Hareketli / Slow Sınıflandırma:** Kişisel tempo/ruh hâli etiketleri, kategori uyumsuzluklarını yakalama ve tekrar temizliği.
- **Kural Tabanlı Yeni Listeler:** Kategori, sanatçı, etiket, süre ve parça sınırına göre otomatik yeni çalma listeleri oluşturma.
- **Kalıcı İşlem Günlüğü & Yedekleme:** Ekleme/çıkarma/sıralama işlemlerini geri alma ve yedekleri yeni playlist olarak geri yükleme.

---

## Kurulum & Çalıştırma

Harici çalışma zamanı paketi gerektirmez (Python 3 + yerleşik Tkinter ile çalışır):

```powershell
git clone https://github.com/mburakharput/Playlist-Studio.git
cd Playlist-Studio
python app.py
```
*(Alternatif olarak `BASLAT.bat` ile başlatabilirsiniz. İlk kullanımda Spotify Client ID ve yönlendirme adresi olarak `http://127.0.0.1:8888/callback` yapılandırılır.)*

---

## Proje Yapısı

```text
Playlist-Studio/
├── app.py               # Ana giriş noktası
├── ui.py                # Masaüstü arayüzü
├── spotify.py           # Spotify API istemcisi ve OAuth akışı
├── library.py           # Çalma listesi ve kütüphane yönetimi
├── matching.py          # Parça eşleştirme motoru
├── organizer.py         # Karşılaştırma, kural ve sınıflandırma araçları
├── storage.py           # Yerel ayar, etiket ve yedek depolama
├── release_updater.py   # Uygulama içi güncelleme kontrolü
└── tests/               # Otomatik testler
```

---

## İndirme

Python kurulumu gerektirmeyen hazır `PlaylistStudio.exe` paketleri [Software Releases](https://github.com/mburakharput/Software-Releases) deposundadır.

---

## Lisans

Bu proje [MIT Lisansı](LICENSE) altında lisanslanmıştır.
