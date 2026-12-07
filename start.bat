@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if errorlevel 1 (
    echo Python 3 was not found. Install Python 3.10 or later, then run start.bat again.
    pause
    exit /b 1
)

py -c "import yt_dlp, imageio_ffmpeg" >nul 2>nul
if errorlevel 1 (
    echo Installing downloader dependencies...
    py -m pip install -r requirements.txt
    if errorlevel 1 (
        echo Could not install downloader dependencies. Check Python and your internet connection.
        pause
        exit /b 1
    )
)

py server.py
pause
