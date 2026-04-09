@echo off
REM Dashboard Quick Launch
REM Right-click this file → "Send to" → "Desktop (create shortcut)"
REM Then right-click the shortcut on Desktop → "Pin to taskbar"

setlocal enabledelayedexpansion

REM Get the directory where this batch file is located
set "ROOT_DIR=%~dp0"
cd /d "%ROOT_DIR%"

REM Check if Python venv exists
if not exist ".venv\Scripts\python.exe" (
    powershell -Command "Write-Host 'ERROR: Python environment not found!' -ForegroundColor Red; Read-Host 'Press Enter to exit'"
    exit /b 1
)

REM Kill existing Streamlit
powershell -Command "Stop-Process -Name 'streamlit' -Force -ErrorAction SilentlyContinue"
timeout /t 1 /nobreak

REM Launch Streamlit
start "" /d "%ROOT_DIR%" /min .venv\Scripts\python.exe -m streamlit run src/dashboard.py --server.headless true --server.port 8501

REM Wait for server
timeout /t 3 /nobreak

REM Open browser
start http://localhost:8501
