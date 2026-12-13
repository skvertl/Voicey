@echo off
echo === Voicey Setup (Windows) ===
echo [1/3] Creating Python virtual environment...
python -m venv .venv
if errorlevel 1 (
    echo Error: Python 3.10-3.12 is required.
    pause
    exit /b 1
)

echo [2/3] Installing Python dependencies...
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt

echo [3/3] Building frontend...
call npm install --ignore-scripts
call npx vite build --base=./

echo.
echo Done! Run run.bat to start Voicey.
pause
