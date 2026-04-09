@echo off
setlocal enabledelayedexpansion

REM ==================== DASHBOARD SETUP ====================
REM This script creates a desktop shortcut that you can later pin to taskbar

cls
echo.
echo ╔════════════════════════════════════════════════════════╗
echo ║     DASHBOARD APP SETUP                                ║
echo ║     Creating Desktop Shortcut...                       ║
echo ╚════════════════════════════════════════════════════════╝
echo.

REM Get paths
set "SCRIPT_PATH=%~dp0"
set "DESKTOP=%USERPROFILE%\Desktop"
set "LAUNCHER=%SCRIPT_PATH%dashboard-launcher.vbs"
set "SHORTCUT=%DESKTOP%\Dashboard App.lnk"

echo [1/3] Checking files...
echo.

if not exist "%LAUNCHER%" (
    echo ❌ ERROR: dashboard-launcher.vbs not found!
    echo.
    echo Location checked: %LAUNCHER%
    echo.
    pause
    exit /b 1
)
echo ✅ Found launcher: %LAUNCHER%
echo.

echo [2/3] Creating shortcut using PowerShell...
echo.

REM Create shortcut with PowerShell
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
"$WshShell = New-Object -ComObject WScript.Shell; " ^
"$Shortcut = $WshShell.CreateShortcut('%SHORTCUT%'); " ^
"$Shortcut.TargetPath = '%LAUNCHER%'; " ^
"$Shortcut.WorkingDirectory = '%SCRIPT_PATH%'; " ^
"$Shortcut.WindowStyle = 7; " ^
"$Shortcut.Description = 'Deep Learning Dashboard'; " ^
"$Shortcut.Save(); " ^
"Write-Host 'Shortcut created successfully' -ForegroundColor Green"

echo.

if exist "%SHORTCUT%" (
    echo ✅ Shortcut created successfully!
    echo.
) else (
    echo ❌ Failed to create shortcut
    echo Location: %SHORTCUT%
    echo.
    pause
    exit /b 1
)

echo [3/3] Opening Desktop...
echo.

start explorer.exe "%DESKTOP%"

timeout /t 2 /nobreak

echo.
echo ╔════════════════════════════════════════════════════════╗
echo ║  ✅ SETUP COMPLETE!                                    ║
echo ╚════════════════════════════════════════════════════════╝
echo.
echo 📍 Shortcut location: Desktop
echo 📌 Name: Dashboard App
echo.
echo HOW TO USE:
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo 1. Go to Desktop
echo 2. Right-click "Dashboard App" 
echo 3. Select "Pin to taskbar"
echo 4. Click taskbar icon anytime to launch dashboard!
echo.
echo OR just double-click "Dashboard App" to launch now
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo.

pause
