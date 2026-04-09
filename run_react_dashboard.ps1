# Compatibility launcher (project switched back to Streamlit)
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

Write-Host "React launcher is deprecated. Starting Streamlit dashboard instead..." -ForegroundColor Yellow
powershell -ExecutionPolicy Bypass -File "$root\run_dashboard.ps1"
