@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
if not exist "runtime\python.exe" goto :missing
if not exist "package_portable.py" goto :missing
echo Exit Sidekick from the system tray (or run stop_sidekick.bat) first.
echo Code moves to a sibling _BACKUP folder; target data and reference files stay in place.
set "TARGET_DIR=%~1"
if not defined TARGET_DIR set /p "TARGET_DIR=Existing installation folder [C:\EW7-Sidekick]: "
if not defined TARGET_DIR set "TARGET_DIR=C:\EW7-Sidekick"
set "TARGET_DIR=%TARGET_DIR:"=%"
".\runtime\python.exe" -X utf8 -B ".\package_portable.py" --source-bundle "." --upgrade "%TARGET_DIR%\."
set "RESULT=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %RESULT%
:missing
echo Run this updater from a freshly built USB release.
pause
exit /b 1
