@echo off
setlocal EnableDelayedExpansion
set "SOURCE_DIR=%~dp0"
if "%SOURCE_DIR:~-1%"=="\" set "SOURCE_DIR=%SOURCE_DIR:~0,-1%"

set "TARGET_DIR=%~1"
if "%TARGET_DIR%"=="" (
    echo ==============================================================
    echo   EasyWorship 7 Media Sidekick - Update-Safe Church Upgrader
    echo ==============================================================
    echo This updates app, static, bin, runtime, and default templates
    echo while strictly preserving the church's existing \data\ folder
    echo (vault.db, config.json, slide_config.json, corrections.txt,
    echo exports, and custom templates).
    echo.
    set /p "TARGET_DIR=Enter existing EW7-Sidekick folder path [C:\EW7-Sidekick]: "
    if "!TARGET_DIR!"=="" set "TARGET_DIR=C:\EW7-Sidekick"
)

if "%TARGET_DIR:~-1%"=="\" set "TARGET_DIR=%TARGET_DIR:~0,-1%"

if /i "%SOURCE_DIR%"=="%TARGET_DIR%" (
    echo [ERROR] Source and target directories are the same: "%TARGET_DIR%"
    echo Run update_sidekick.bat from the USB folder pointing to your PC install folder.
    pause
    exit /b 1
)

if not exist "%TARGET_DIR%" (
    echo [ERROR] Target folder does not exist: "%TARGET_DIR%"
    echo For a first-time install, copy this whole folder to "%TARGET_DIR%".
    pause
    exit /b 1
)

echo.
echo IMPORTANT: Close any running EW7 Media Sidekick window before continuing.
echo Target install: "%TARGET_DIR%"
echo Existing "%TARGET_DIR%\data" will NOT be modified or overwritten.
echo.

set "BACKUP_DIR=%TARGET_DIR%_BACKUP"
echo Creating safety backup of previous code at "%BACKUP_DIR%" ...
if not exist "%BACKUP_DIR%" mkdir "%BACKUP_DIR%"
for %%D in (app static bin runtime reference_v1_1 docs) do (
    if exist "%TARGET_DIR%\%%D" (
        robocopy "%TARGET_DIR%\%%D" "%BACKUP_DIR%\%%D" /MIR /NFL /NDL /NJH /NJS /NC /NS >nul
        if errorlevel 8 (
            echo [ERROR] Failed backing up %%D. Close Sidekick and retry.
            pause
            exit /b 1
        )
    )
)
for %%F in (start_sidekick.bat update_sidekick.bat README.md README_CHURCH_BOOTH.md VERSION.txt) do (
    if exist "%TARGET_DIR%\%%F" copy /y "%TARGET_DIR%\%%F" "%BACKUP_DIR%\%%F" >nul
)

echo Updating application, portable runtime, and binaries ...
for %%D in (app static bin runtime reference_v1_1 docs) do (
    if exist "%SOURCE_DIR%\%%D" (
        robocopy "%SOURCE_DIR%\%%D" "%TARGET_DIR%\%%D" /MIR /NFL /NDL /NJH /NJS /NC /NS >nul
        if errorlevel 8 (
            echo [ERROR] Failed updating %%D. Make sure Sidekick is closed and retry.
            pause
            exit /b 1
        )
    )
)

for %%F in (start_sidekick.bat update_sidekick.bat README.md README_CHURCH_BOOTH.md VERSION.txt) do (
    if exist "%SOURCE_DIR%\%%F" (
        copy /y "%SOURCE_DIR%\%%F" "%TARGET_DIR%\%%F" >nul
        if errorlevel 1 (
            echo [ERROR] Failed copying %%F.
            pause
            exit /b 1
        )
    )
)

if not exist "%TARGET_DIR%\data" mkdir "%TARGET_DIR%\data"
if not exist "%TARGET_DIR%\temp" mkdir "%TARGET_DIR%\temp"

echo.
echo [OK] Upgrade complete! Your "%TARGET_DIR%\data" folder was preserved untouched.
echo Previous version backup saved at "%BACKUP_DIR%".
echo You can now launch "%TARGET_DIR%\start_sidekick.bat".
if "%~1"=="" pause
exit /b 0
