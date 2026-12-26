#!/bin/bash
set -e
cd "$(dirname "$0")"
echo "Starting Yonder…"
echo "Your browser will open at http://127.0.0.1:8765"
echo "Keep this window open while using Yonder. Press Ctrl+C to stop."
./Yonder
