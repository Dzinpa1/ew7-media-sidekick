@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1

set "PYTHON_EXE="
if exist ".\runtime\python.exe" (
    set "PYTHON_EXE=%~dp0runtime\python.exe"
) else if exist ".\.venv\Scripts\python.exe" (
    set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"
)

if "%PYTHON_EXE%"=="" (
    echo [ERROR] No Python runtime found.
    echo Expected portable runtime at ".\runtime\python.exe" or dev venv at ".\.venv\Scripts\python.exe".
    echo If running from source, run: py -3.12 -m venv .venv ^&^& .venv\Scripts\pip install -r requirements.txt
    pause
    exit /b 1
)

echo Starting EasyWorship 7 Media Sidekick on http://127.0.0.1:8000 ...
echo Runtime: "%PYTHON_EXE%"
start /b "" cmd /c "ping -n 3 127.0.0.1 >nul && start http://127.0.0.1:8000"

"%PYTHON_EXE%" -m app.main
if errorlevel 1 (
    echo Sidekick stopped. Check the error above or an existing window on port 8000.
    pause
    exit /b 1
)
endlocal
