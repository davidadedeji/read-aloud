#!/bin/bash
# Double-click to start Read Aloud. The first run installs Edge-TTS (about a minute).
cd "$(dirname "$0")" || exit 1
if [ ! -x .venv/bin/python ]; then
  echo "First run: setting up Edge-TTS..."
  python3 -m venv .venv && .venv/bin/pip install --quiet --upgrade pip edge-tts || {
    echo "Setup failed. Make sure Python 3 is installed (run: xcode-select --install)."; read -r; exit 1; }
fi
exec .venv/bin/python server.py
