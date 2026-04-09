@echo off
setlocal enabledelayedexpansion

cls
color 0A

echo.
echo ╔══════════════════════════════════════════════════════════╗
echo ║                                                          ║
echo ║          DASHBOARD LAUNCHER SETUP                        ║
echo ║                                                          ║
echo ╚══════════════════════════════════════════════════════════╝
echo.

set "SCRIPT_DIR=%~dp0"
set "DESKTOP_PATH=%USERPROFILE%\Desktop"
set "LAUNCHER_PATH=%SCRIPT_DIR%dashboard-launcher.vbs"

echo [STEP 1 of 2] Checking files...
echo.
echo   Project folder: %SCRIPT_DIR%
echo   Desktop folder: %DESKTOP_PATH%
echo   Launcher file:  %LAUNCHER_PATH%
echo.

if not exist "%LAUNCHER_PATH%" (
    color 0C
    echo ❌ ERROR: Launcher file not found!
    echo.
    echo Expected location: %LAUNCHER_PATH%
    echo.
    pause
    exit /b 1
)

color 0A
echo ✅ Launcher file found!
echo.

echo [STEP 2 of 2] Creating desktop shortcut...
echo.

REM Use VBScript to create shortcut
set "VBS_TEMP=%TEMP%\create-shortcut.vbs"

(
echo Set oWS = WScript.CreateObject("WScript.Shell"^)
echo sLinkFile = "%DESKTOP_PATH%\Dashboard App.lnk"
echo Set oLink = oWS.CreateShortcut(sLinkFile^)
echo oLink.TargetPath = "%LAUNCHER_PATH%"
echo oLink.WorkingDirectory = "%SCRIPT_DIR%"
echo oLink.WindowStyle = 7
echo oLink.Description = "Deep Learning Dashboard"
echo oLink.Save
echo WScript.Echo "Success"
) > "%VBS_TEMP%"

cscript.exe "%VBS_TEMP%" > nul 2>&1

if exist "%DESKTOP_PATH%\Dashboard App.lnk" (
    color 0A
    echo ✅ Shortcut created successfully!
    echo.
    echo Location: %DESKTOP_PATH%\Dashboard App.lnk
    echo.
    del "%VBS_TEMP%" 2>nul
) else (
    color 0C
    echo ❌ Failed to create shortcut
    echo.
    del "%VBS_TEMP%" 2>nul
    pause
    exit /b 1
)

echo.
echo Opening Desktop folder...
start explorer.exe "%DESKTOP_PATH%"

timeout /t 2 /nobreak

color 0A
cls

echo.
echo ╔══════════════════════════════════════════════════════════╗
echo ║                                                          ║
echo ║  ✅ SETUP COMPLETE!                                      ║
echo ║                                                          ║
echo ╚══════════════════════════════════════════════════════════╝
echo.
echo 📌 A shortcut named "Dashboard App" is now on your Desktop
echo.
echo ╔══════════════════════════════════════════════════════════╗
echo ║  HOW TO USE:                                             ║
echo ╠══════════════════════════════════════════════════════════╣
echo ║                                                          ║
echo ║  OPTION 1: Pin to Taskbar (Recommended)                 ║
echo ║  ────────────────────────────────────                   ║
echo ║  1. Go to Desktop                                        ║
echo ║  2. Right-click "Dashboard App"                          ║
echo ║  3. Select "Pin to taskbar"                              ║
echo ║  4. Click taskbar icon to launch anytime!                ║
echo ║                                                          ║
echo ║  OPTION 2: Quick Launch                                  ║
echo ║  ─────────────────────────                               ║
echo ║  Just double-click "Dashboard App" on Desktop!           ║
echo ║                                                          ║
echo ╚══════════════════════════════════════════════════════════╝
echo.

pause
