@echo off
setlocal

echo Building Court Booking Bot for Windows...
echo.

if not exist venv\Scripts\activate.bat (
    echo Creating virtual environment...
    python -m venv venv
)

call venv\Scripts\activate.bat
pip install -r requirements.txt
pip install pyinstaller

pyinstaller --clean court_booking.spec

if exist dist\settings.json (
    echo settings.json already exists in dist\
) else if exist settings.json (
    copy settings.json dist\ >nul
    echo Copied settings.json to dist\
)

echo.
echo Build complete: dist\CourtBookingBot.exe
echo Edit dist\settings.json for username/password before running.
pause
