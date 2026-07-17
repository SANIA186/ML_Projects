@echo off
echo.
echo ==========================================
echo   FACEGUARD AI - STARTING SERVER
echo ==========================================
echo.

cd /d "%~dp0"

echo [1] Running system check...
python test.py
echo.

echo [2] Starting Flask server...
echo    Open browser at: http://localhost:5000
echo    Press CTRL+C to stop
echo.

python app.py
pause
