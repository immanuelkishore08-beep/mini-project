@echo off
REM Quick Test - Check if dashboard launcher works

cls
echo.
echo ╔══════════════════════════════════════════════════════════╗
echo ║  DASHBOARD LAUNCHER TEST                                 ║
echo ║  This will launch the dashboard in your browser          ║
echo ╚══════════════════════════════════════════════════════════╝
echo.

set "SCRIPT_DIR=%~dp0"
set "LAUNCHER=%SCRIPT_DIR%dashboard-launcher.vbs"

echo [1/3] Checking launcher...

if not exist "%LAUNCHER%" (
    color 0C
    echo ❌ Launcher not found: %LAUNCHER%
    echo.
    pause
    exit /b 1
)

color 0A
echo ✅ Launcher found: %LAUNCHER%
echo.

echo [2/3] Starting dashboard...
echo Please wait 3-5 seconds for browser to open...
echo.

start "" "%LAUNCHER%"

timeout /t 5 /nobreak

color 0A
echo.
echo [3/3] Done!
echo.
echo ✅ Dashboard should be opening in your browser now...
echo.
echo Dashboard URL: http://localhost:8501
echo.
echo To access later, use the "Dashboard App" shortcut on Desktop
echo (or pin it to taskbar)
echo.

pause
