@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1

set "PYTHONW_EXE="
if exist ".\runtime\pythonw.exe" (
    set "PYTHONW_EXE=%~dp0runtime\pythonw.exe"
) else if exist ".\.venv\Scripts\pythonw.exe" (
    set "PYTHONW_EXE=%~dp0.venv\Scripts\pythonw.exe"
) else if exist ".\runtime\python.exe" (
    set "PYTHONW_EXE=%~dp0runtime\python.exe"
) else if exist ".\.venv\Scripts\python.exe" (
    set "PYTHONW_EXE=%~dp0.venv\Scripts\python.exe"
)

if "%PYTHONW_EXE%"=="" (
    echo [ERROR] No Python runtime found.
    echo Expected portable runtime at ".\runtime\pythonw.exe" or dev venv at ".\.venv\Scripts\pythonw.exe".
    echo If running from source, run: py -3.12 -m venv .venv ^&^& .venv\Scripts\pip install -r requirements.txt
    pause
    exit /b 1
)

rem Launch windowlessly in the Windows system tray (no persistent Command Prompt window)
start "" /d "%~dp0." "%PYTHONW_EXE%" -m app.desktop --base-dir "%~dp0."
endlocal
exit /b 0
