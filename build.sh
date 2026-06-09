#!/bin/bash
set -euo pipefail

cd "$(dirname "$0")"

echo "Building Court Booking Bot for macOS..."
echo

if [ ! -d "venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv venv
fi

source venv/bin/activate
pip install -r requirements.txt
pip install pyinstaller

pyinstaller --clean court_booking.spec

if [ ! -f "dist/settings.json" ] && [ -f "settings.json" ]; then
  cp settings.json dist/
  echo "Copied settings.json to dist/"
fi

echo
echo "Build complete: dist/CourtBookingBot"
echo "Edit dist/settings.json for username/password before running."
