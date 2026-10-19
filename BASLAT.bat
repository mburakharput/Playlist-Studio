@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
 python spotify_playlist_manager_v3.3.py
) else (
 py -3 spotify_playlist_manager_v3.3.py
)
if errorlevel 1 pause
