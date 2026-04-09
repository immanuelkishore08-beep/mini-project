# ============================================================================
# STREAMLIT DASHBOARD LAUNCHER
# ============================================================================

Write-Host "🚀 Starting Airport Disruption Dashboard..." -ForegroundColor Green
Write-Host ""

# Kill any existing Streamlit processes
Write-Host "🧹 Cleaning up old processes..." -ForegroundColor Yellow
Get-Process streamlit -ErrorAction SilentlyContinue | Stop-Process -Force 2>$null
Start-Sleep -Milliseconds 500

# Ensure venv is activated
Write-Host "📦 Activating Python environment..." -ForegroundColor Yellow
& .\.venv\Scripts\Activate.ps1

# Launch the dashboard
Write-Host "🌐 Launching dashboard on http://localhost:8501" -ForegroundColor Cyan
Write-Host ""
Write-Host "   ✈️  AI-Powered Airport Disruption Management System" -ForegroundColor Green
Write-Host "   📍  Home Page: Go to '🏠 Home / Demo' in the sidebar" -ForegroundColor Green
Write-Host ""

streamlit run src/dashboard.py --logger.level=error
