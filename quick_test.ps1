# Quick Dashboard Test Script
# Run this to quickly verify the dashboard works after changes

Write-Host "================================" -ForegroundColor Cyan
Write-Host "  Dashboard Quick Test" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan

# Step 1: Check syntax
Write-Host "`n[1/3] Checking Python syntax..." -ForegroundColor Yellow
python -m py_compile "src/dashboard.py"
if ($?) {
    Write-Host "✅ Syntax check PASSED" -ForegroundColor Green
} else {
    Write-Host "❌ Syntax check FAILED" -ForegroundColor Red
    exit 1
}

# Step 2: Kill any existing streamlit processes
Write-Host "`n[2/3] Cleaning up old processes..." -ForegroundColor Yellow
Stop-Process -Name 'streamlit' -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2
Write-Host "✅ Cleaned up" -ForegroundColor Green

# Step 3: Start dashboard
Write-Host "`n[3/3] Starting dashboard on port 8504..." -ForegroundColor Yellow
Write-Host "`n🌐 Dashboard will be available at: http://localhost:8504`n" -ForegroundColor Cyan

streamlit run src/dashboard.py --server.port 8504 --logger.level=error
