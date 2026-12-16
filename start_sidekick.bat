@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\activate.bat" (
    echo [ERROR] Python virtual environment not found at .venv\Scripts\activate.bat
    echo Run: py -3.12 -m venv .venv ^&^& .venv\Scripts\pip install -r requirements.txt
    pause
    exit /b 1
)

call ".venv\Scripts\activate.bat"

echo Starting EasyWorship 7 Media Sidekick on http://127.0.0.1:8000 ...
start /b "" cmd /c "ping -n 3 127.0.0.1 >nul && start http://127.0.0.1:8000"

python -m app.main
endlocal
