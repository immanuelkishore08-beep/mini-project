#!/usr/bin/env powershell
<#
.SYNOPSIS
    Setup Real SMS/Email Credentials for Dashboard
.DESCRIPTION
    Automated setup script for Twilio SMS and SendGrid Email
    Follow the prompts to paste your API credentials
#>

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  AIRPORT DISRUPTION DASHBOARD - SMS/EMAIL SETUP" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# STEP 1: Twilio SMS
Write-Host "STEP 1: TWILIO SMS SETUP" -ForegroundColor Yellow
Write-Host "Get credentials from: https://www.twilio.com/try-twilio" -ForegroundColor Gray
Write-Host ""

$setupTwilio = Read-Host "Do you have Twilio credentials? (yes/no)"
if ($setupTwilio -eq "yes") {
    $twilioSid = Read-Host "Enter Twilio Account SID"
    $twilioToken = Read-Host "Enter Twilio Auth Token"
    $twilioPhone = Read-Host "Enter Twilio Phone Number (with +1)"
    
    Write-Host "Setting Twilio environment variables..." -ForegroundColor Cyan
    [System.Environment]::SetEnvironmentVariable('TWILIO_ACCOUNT_SID', $twilioSid, 'User')
    [System.Environment]::SetEnvironmentVariable('TWILIO_AUTH_TOKEN', $twilioToken, 'User')
    [System.Environment]::SetEnvironmentVariable('TWILIO_PHONE_NUMBER', $twilioPhone, 'User')
    Write-Host "✓ Twilio configured!" -ForegroundColor Green
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# STEP 2: SendGrid Email
Write-Host "STEP 2: SENDGRID EMAIL SETUP" -ForegroundColor Yellow
Write-Host "Get credentials from: https://sendgrid.com/" -ForegroundColor Gray
Write-Host ""

$setupSendGrid = Read-Host "Do you have SendGrid credentials? (yes/no)"
if ($setupSendGrid -eq "yes") {
    $sendgridKey = Read-Host "Enter SendGrid API Key"
    
    Write-Host "Setting SendGrid environment variable..." -ForegroundColor Cyan
    [System.Environment]::SetEnvironmentVariable('SENDGRID_API_KEY', $sendgridKey, 'User')
    Write-Host "✓ SendGrid configured!" -ForegroundColor Green
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# STEP 3: Install packages
Write-Host "STEP 3: INSTALLING PACKAGES" -ForegroundColor Yellow
Write-Host ""

Write-Host "Installing twilio..." -ForegroundColor Cyan
.venv\Scripts\pip.exe install twilio -q 2>$null
Write-Host "✓ twilio installed" -ForegroundColor Green

Write-Host "Installing sendgrid..." -ForegroundColor Cyan
.venv\Scripts\pip.exe install sendgrid -q 2>$null
Write-Host "✓ sendgrid installed" -ForegroundColor Green

Write-Host "Installing python-dotenv..." -ForegroundColor Cyan
.venv\Scripts\pip.exe install python-dotenv -q 2>$null
Write-Host "✓ python-dotenv installed" -ForegroundColor Green

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# Summary
Write-Host "✅ SETUP COMPLETE!" -ForegroundColor Green
Write-Host ""
Write-Host "NEXT STEPS:" -ForegroundColor Yellow
Write-Host "   1. Close all PowerShell windows" -ForegroundColor Gray
Write-Host "   2. Open NEW PowerShell window" -ForegroundColor Gray
Write-Host "   3. Run: ./run_dashboard.ps1" -ForegroundColor Gray
Write-Host "   4. Go to http://localhost:8501" -ForegroundColor Gray
Write-Host "   5. Visit: 📧 Notifications page" -ForegroundColor Gray
Write-Host "   6. Test SMS/Email sending!" -ForegroundColor Gray
Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

Read-Host "Press ENTER to exit"
