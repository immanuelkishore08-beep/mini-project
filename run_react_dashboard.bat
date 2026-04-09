@echo off
cd /d "%~dp0"
echo React launcher is deprecated. Starting Streamlit dashboard instead...
powershell -ExecutionPolicy Bypass -File "%~dp0run_dashboard.ps1"
