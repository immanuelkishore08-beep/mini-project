$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$python = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) {
    Write-Error ".venv Python not found at $python"
}

$conn = Get-NetTCPConnection -LocalPort 8501 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if ($conn) {
    Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue
    Start-Sleep -Milliseconds 700
}

Start-Process -FilePath $python -ArgumentList '-m streamlit run src/dashboard.py --server.headless true --server.port 8501' -WorkingDirectory $root
Start-Sleep -Seconds 2
Start-Process 'http://localhost:8501'
Write-Host 'Streamlit dashboard launched at http://localhost:8501' -ForegroundColor Green
