$ErrorActionPreference = 'Stop'

# Get project root
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

# Paths
$desktopPath = [System.IO.Path]::Combine($env:USERPROFILE, "Desktop")
$shortcutPath = [System.IO.Path]::Combine($desktopPath, "Dashboard App.lnk")
$launcherVbs = [System.IO.Path]::Combine($projectRoot, "dashboard-launcher.vbs")

# Check if launcher exists
if (-not (Test-Path $launcherVbs)) {
    Write-Host "ERROR: dashboard-launcher.vbs not found!" -ForegroundColor Red
    exit 1
}

# Create WScript Shell
$WshShell = New-Object -ComObject WScript.Shell

# Create shortcut
Write-Host "Creating desktop shortcut..." -ForegroundColor Cyan
$Shortcut = $WshShell.CreateShortcut($shortcutPath)
$Shortcut.TargetPath = $launcherVbs
$Shortcut.WorkingDirectory = $projectRoot
$Shortcut.Description = "Deep Learning Dashboard - Click to launch"
$Shortcut.WindowStyle = 7  # Minimized
$Shortcut.Save()

Write-Host "`n" -ForegroundColor Green
Write-Host "╔════════════════════════════════════════════════════════╗" -ForegroundColor Green
Write-Host "║  ✅ SUCCESS: Desktop shortcut created!                 ║" -ForegroundColor Green
Write-Host "╚════════════════════════════════════════════════════════╝" -ForegroundColor Green
Write-Host ""
Write-Host "📍 Location: Desktop" -ForegroundColor Yellow
Write-Host "📌 Name: Dashboard App" -ForegroundColor Yellow
Write-Host ""
Write-Host "NEXT STEPS:" -ForegroundColor Cyan
Write-Host "1. Go to Desktop" -ForegroundColor White
Write-Host "2. Right-click 'Dashboard App' shortcut" -ForegroundColor White
Write-Host "3. Select 'Pin to taskbar'" -ForegroundColor White
Write-Host "4. Done! Click taskbar icon to launch dashboard" -ForegroundColor White
Write-Host ""

# Open Desktop folder
Write-Host "Opening Desktop folder..." -ForegroundColor Cyan
Invoke-Item $desktopPath

Write-Host "`n✅ All set! Right-click Dashboard App → Pin to taskbar" -ForegroundColor Green
