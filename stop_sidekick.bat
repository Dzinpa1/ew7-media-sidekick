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
    echo [ERROR] No Python runtime found to stop Sidekick gracefully.
    if "%~1"=="" pause
    exit /b 1
)

"%PYTHON_EXE%" -X utf8 -m app.desktop --stop --base-dir "%~dp0."
set "RESULT=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %RESULT%
