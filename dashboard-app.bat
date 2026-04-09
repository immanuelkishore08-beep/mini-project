@echo off
REM Dashboard Launcher - Double-click to run
REM This script launches the Deep Learning Dashboard as a standalone app

setlocal enabledelayedexpansion

REM Get the directory where this batch file is located
set "ROOT_DIR=%~dp0"
cd /d "%ROOT_DIR%"

REM Check if Python venv exists
if not exist ".venv\Scripts\python.exe" (
    echo.
    echo ╔════════════════════════════════════════════════════════╗
    echo ║  ERROR: Python environment not found                   ║
    echo ║  Make sure .venv is properly set up                    ║
    echo ╚════════════════════════════════════════════════════════╝
    echo.
    pause
    exit /b 1
)

REM Set port
set PORT=8501

REM Kill existing Streamlit process (Windows 10+)
echo.
echo [*] Checking for existing processes...
powershell -Command "Stop-Process -Name 'streamlit' -Force -ErrorAction SilentlyContinue"
timeout /t 1 /nobreak

REM Launch Streamlit in a hidden window
echo.
echo [+] Launching Dashboard...
start "" /d "%ROOT_DIR%" /min .venv\Scripts\python.exe -m streamlit run src/dashboard.py --server.headless true --server.port %PORT%

REM Wait for server to start
timeout /t 3 /nobreak

REM Open browser
echo [+] Opening browser...
start http://localhost:%PORT%

echo.
echo ╔════════════════════════════════════════════════════════╗
echo ║  SUCCESS: Dashboard launched!                          ║
echo ║  📍 URL: http://localhost:%PORT%                           ║
echo ║  💡 Close this window to stop the dashboard            ║
echo ╚════════════════════════════════════════════════════════╝
echo.

REM Keep window open
pause
