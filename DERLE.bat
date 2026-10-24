@echo off
cd /d "%~dp0"
python -m pip install PyInstaller==6.22.3
if errorlevel 1 goto failed
python -m PyInstaller --noconfirm --clean --onefile --windowed --name PlaylistStudio --icon "%CD%\assets\playlist-studio.ico" --version-file "%CD%\assets\version_info.txt" --add-data "%CD%\assets;assets" --distpath .. --workpath ..\.derleme --specpath ..\.derleme app.py
if errorlevel 1 goto failed
echo Uygulama kaynak_kod klasorunun bir ustunde hazir.
pause
exit /b 0
:failed
echo Derleme tamamlanamadi.
pause
exit /b 1
