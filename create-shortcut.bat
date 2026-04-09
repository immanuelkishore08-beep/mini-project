@echo off
REM Create-Dashboard-Shortcut.bat
REM This script creates a Windows desktop shortcut for the dashboard launcher

setlocal enabledelayedexpansion

REM Get current directory
set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%"

REM Define paths
set "BATCH_FILE=%SCRIPT_DIR%dashboard-app.bat"
set "ICON_PATH=%SCRIPT_DIR%"
set "SHORTCUT_NAME=Dashboard App"
set "DESKTOP=%USERPROFILE%\Desktop"

echo.
echo ╔════════════════════════════════════════════════════════╗
echo ║  Desktop Shortcut Creator                              ║
echo ║  This will create a shortcut to launch the dashboard   ║
echo ╚════════════════════════════════════════════════════════╝
echo.

REM Check if batch file exists
if not exist "%BATCH_FILE%" (
    echo ERROR: dashboard-app.bat not found at %BATCH_FILE%
    pause
    exit /b 1
)

REM Create shortcut using PowerShell
powershell -NoProfile -Command ^
"$WshShell = New-Object -ComObject WScript.Shell; " ^
"$Shortcut = $WshShell.CreateShortcut('%DESKTOP%\%SHORTCUT_NAME%.lnk'); " ^
"$Shortcut.TargetPath = '%BATCH_FILE%'; " ^
"$Shortcut.WorkingDirectory = '%SCRIPT_DIR%'; " ^
"$Shortcut.WindowStyle = 1; " ^
"$Shortcut.Description = 'Deep Learning Dashboard Launcher'; " ^
"$Shortcut.Save()"

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ✅ SUCCESS: Shortcut created on Desktop!
    echo   Name: %SHORTCUT_NAME%.lnk
    echo   Location: %DESKTOP%
    echo.
    echo You can now:
    echo   1. Double-click it to launch the dashboard
    echo   2. Right-click ^> Pin to Taskbar for quick access
    echo   3. Right-click ^> Pin to Start Menu
    echo.
) else (
    echo ERROR: Failed to create shortcut
)

pause
