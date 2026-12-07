#!/bin/bash

cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
    echo "Python 3.10 or later is required. Install Python and run start.command again."
    read -r -p "Press Return to close this window..."
    exit 1
fi

if ! python3 -c 'import sys; raise SystemExit(sys.version_info < (3, 10))'; then
    echo "Python 3.10 or later is required."
    read -r -p "Press Return to close this window..."
    exit 1
fi

if [ ! -x ".venv/bin/python" ]; then
    echo "Creating Yonder's private Python environment..."
    if ! python3 -m venv .venv; then
        echo "Could not create the Python environment."
        read -r -p "Press Return to close this window..."
        exit 1
    fi
fi

if ! .venv/bin/python -c 'import yt_dlp, imageio_ffmpeg' >/dev/null 2>&1; then
    echo "Installing Yonder dependencies (internet connection required)..."
    if ! .venv/bin/python -m pip install -r requirements.txt; then
        echo "Could not install Yonder dependencies."
        read -r -p "Press Return to close this window..."
        exit 1
    fi
fi

.venv/bin/python server.py
status=$?
if [ "$status" -ne 0 ]; then
    echo "Yonder stopped with an error (exit code $status)."
    read -r -p "Press Return to close this window..."
fi
exit "$status"
