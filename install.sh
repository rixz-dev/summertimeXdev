#!/usr/bin/env bash
# Target  : Install summertimeXdev dependencies in Termux (Android)
# Requires: pip, python3
# Usage   : bash install.sh
set -euo pipefail

echo ""
echo "  summertimeXdev — install"
echo "  ─────────────────────────────────────"
echo ""

# Python deps
echo "  [1/3] Installing Python packages..."
pip install rich psutil requests --break-system-packages --quiet
echo "        rich, psutil, requests — OK"

# Node check (optional — for music daemon)
echo ""
echo "  [2/3] Checking Node.js..."
if command -v node &>/dev/null; then
  NODE_VER=$(node --version)
  echo "        node ${NODE_VER} found — music daemon ready"
  echo "        No npm packages needed (music.js uses built-ins only)"
else
  echo "        node not found — music feature disabled"
  echo "        Install: pkg install nodejs"
fi

# Audio player check
echo ""
echo "  [3/3] Checking audio player..."
if command -v mpv &>/dev/null; then
  echo "        mpv found — OK"
elif command -v termux-media-player &>/dev/null; then
  echo "        termux-media-player found — OK"
elif command -v ffplay &>/dev/null; then
  echo "        ffplay found — OK"
else
  echo "        No audio player found."
  echo "        Install one: pkg install mpv"
  echo "        Or install Termux:API from F-Droid"
fi

# Create dirs
mkdir -p data music

echo ""
echo "  ─────────────────────────────────────"
echo "  Done."
echo "  Drop .mp3 files into music/ for background audio."
echo ""
echo "  Run:  python main.py"
echo ""
