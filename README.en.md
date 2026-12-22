<p align="center">
  <img src="assets/playlist-studio-128.png" alt="Playlist Studio Logo" width="96" height="96" />
</p>

<h1 align="center">Playlist Studio</h1>

<p align="center">
  <strong>A Windows desktop application for organizing, comparing, importing, and backing up Spotify playlists, with personalized upbeat/slow classification.</strong>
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

## Key Features

- **Playlist Management:** Pinning, ownership/category filters, copying, moving, removing, and reordering tracks.
- **Flexible Import:** Smart track matching and alternative selection from CSV, TSV, Excel column mapping, plain text, or song links.
- **Multiple Playlist Comparison:** Find common tracks, merge playlists, and identify tracks present in one playlist but absent from others.
- **Upbeat / Slow Classification:** Personal tempo/mood tags, category mismatch detection, and duplicate cleanup.
- **Rule-Based New Playlists:** Automatically create new playlists based on category, artist, tag, duration, and track limit.
- **Persistent Operation Log & Backup:** Undo addition, removal, and reordering operations, and restore backups as new playlists.

---

## Installation & Running

No external runtime packages are required (runs with Python 3 and built-in Tkinter):

```powershell
git clone https://github.com/mburakharput/Playlist-Studio.git
cd Playlist-Studio
python app.py
```
*(Alternatively, launch using `BASLAT.bat`. On first use, configure the Spotify Client ID and `http://127.0.0.1:8888/callback` as the redirect URI.)*

---

## Project Structure

```text
Playlist-Studio/
├── app.py               # Main entry point
├── ui.py                # Desktop interface
├── spotify.py           # Spotify API client and OAuth flow
├── library.py           # Playlist and library management
├── matching.py          # Track matching engine
├── organizer.py         # Comparison, rule, and classification tools
├── storage.py           # Local settings, tags, and backup storage
├── release_updater.py   # In-app update checks
└── tests/               # Automated tests
```

---

## Download

Ready-to-use `PlaylistStudio.exe` packages that do not require a Python installation are available in the [Software Releases](https://github.com/mburakharput/Software-Releases) repository.

---

## License

This project is licensed under the [MIT License](LICENSE).
