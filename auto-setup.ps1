$ErrorActionPreference = 'SilentlyContinue'

# Get project root
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

$desktopPath = [System.IO.Path]::Combine($env:USERPROFILE, "Desktop")
$shortcutPath = [System.IO.Path]::Combine($desktopPath, "Dashboard App.lnk")
$launcherVbs = [System.IO.Path]::Combine($projectRoot, "dashboard-launcher.vbs")

# Create WScript Shell
$WshShell = New-Object -ComObject WScript.Shell

# ============================================================================
# STEP 1: Create Desktop Shortcut
# ============================================================================
Write-Host "`n🔧 Creating desktop shortcut..." -ForegroundColor Cyan

$Shortcut = $WshShell.CreateShortcut($shortcutPath)
$Shortcut.TargetPath = $launcherVbs
$Shortcut.WorkingDirectory = $projectRoot
$Shortcut.Description = "Deep Learning Dashboard"
$Shortcut.WindowStyle = 7
$Shortcut.Save()

if (Test-Path $shortcutPath) {
    Write-Host "✅ Shortcut created successfully!" -ForegroundColor Green
} else {
    Write-Host "❌ Failed to create shortcut" -ForegroundColor Red
    exit 1
}

# ============================================================================
# STEP 2: Pin to Taskbar (if possible on Windows 10+)
# ============================================================================
Write-Host "📌 Attempting to pin to taskbar..." -ForegroundColor Cyan

$shell = New-Object -ComObject "Shell.Application"
$folder = $shell.NameSpace($desktopPath)
$item = $folder.ParseName("Dashboard App.lnk")

# Try to pin to taskbar (works on Windows 10+)
try {
    $item.InvokeVerb("taskbarpinned")
    Write-Host "✅ Pinned to taskbar!" -ForegroundColor Green
    $pinned = $true
} catch {
    Write-Host "⚠️  Could not auto-pin. You'll need to:" -ForegroundColor Yellow
    Write-Host "   1. Right-click 'Dashboard App' on Desktop" -ForegroundColor Yellow
    Write-Host "   2. Select 'Pin to taskbar'" -ForegroundColor Yellow
    $pinned = $false
}

# ============================================================================
# SUCCESS MESSAGE
# ============================================================================
Write-Host "`n╔════════════════════════════════════════════════════════╗" -ForegroundColor Green
Write-Host "║  ✅ SETUP COMPLETE!                                    ║" -ForegroundColor Green
Write-Host "╚════════════════════════════════════════════════════════╝" -ForegroundColor Green

Write-Host "`n📌 Your shortcut is on the Desktop: 'Dashboard App'" -ForegroundColor Cyan

if ($pinned) {
    Write-Host "✅ Already pinned to taskbar!" -ForegroundColor Green
    Write-Host "`n🚀 Just click the taskbar icon to launch the dashboard anytime!" -ForegroundColor Green
} else {
    Write-Host "`n📝 NEXT STEP:" -ForegroundColor Yellow
    Write-Host "   Go to Desktop, right-click 'Dashboard App'" -ForegroundColor White
    Write-Host "   → Select 'Pin to taskbar' → Done!" -ForegroundColor White
}

Write-Host "`n" -ForegroundColor Green

# Open Desktop to show the shortcut
Write-Host "Opening Desktop folder..." -ForegroundColor Cyan
Start-Process explorer.exe $desktopPath

Write-Host "`n✅ Setup finished!" -ForegroundColor Green
