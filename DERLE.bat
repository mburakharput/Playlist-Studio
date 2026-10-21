@echo off
cd /d "%~dp0"
python -m pip install PyInstaller==6.22.3
if errorlevel 1 goto failed
python -m PyInstaller --noconfirm --clean --onefile --windowed --name SpotifyPlaylistManager app.py
if errorlevel 1 goto failed
echo Uygulama dist klasorunde hazir.
pause
exit /b 0
:failed
echo Derleme tamamlanamadi.
pause
exit /b 1
