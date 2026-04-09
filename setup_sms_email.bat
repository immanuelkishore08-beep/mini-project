@echo off
REM ============================================================
REM  AUTOMATED SETUP FOR REAL SMS/EMAIL
REM  Just paste your credentials when prompted!
REM ============================================================

setlocal enabledelayedexpansion

echo.
echo ============================================================
echo  AIRPORT DISRUPTION DASHBOARD - SMS/EMAIL SETUP
echo ============================================================
echo.
echo This script will:
echo   1. Ask for your Twilio SMS credentials
echo   2. Ask for your SendGrid email credentials
echo   3. Set environment variables automatically
echo   4. Install packages
echo   5. Restart dashboard with REAL messaging!
echo.
echo ============================================================
echo.

REM Get Twilio credentials
echo STEP 1: TWILIO SMS SETUP
echo Get credentials from: https://www.twilio.com/try-twilio
echo.
set /p TWILIO_ACCOUNT_SID=Enter your Twilio Account SID: 
if "!TWILIO_ACCOUNT_SID!"=="" (
    echo Skipping Twilio
    goto :skip_twilio
)

set /p TWILIO_AUTH_TOKEN=Enter your Twilio Auth Token: 
set /p TWILIO_PHONE=Enter your Twilio Phone Number (with +1): 

echo Setting Twilio environment variables...
powershell -Command "[System.Environment]::SetEnvironmentVariable('TWILIO_ACCOUNT_SID', '!TWILIO_ACCOUNT_SID!', 'User')"
powershell -Command "[System.Environment]::SetEnvironmentVariable('TWILIO_AUTH_TOKEN', '!TWILIO_AUTH_TOKEN!', 'User')"
powershell -Command "[System.Environment]::SetEnvironmentVariable('TWILIO_PHONE_NUMBER', '!TWILIO_PHONE!', 'User')"
echo ✓ Twilio configured!

:skip_twilio
echo.
echo ============================================================
echo.

REM Get SendGrid credentials
echo STEP 2: SENDGRID EMAIL SETUP
echo Get credentials from: https://sendgrid.com/
echo.
set /p SENDGRID_API_KEY=Enter your SendGrid API Key (optional): 
if "!SENDGRID_API_KEY!"=="" (
    echo Skipping SendGrid
    goto :skip_sendgrid
)

echo Setting SendGrid environment variable...
powershell -Command "[System.Environment]::SetEnvironmentVariable('SENDGRID_API_KEY', '!SENDGRID_API_KEY!', 'User')"
echo ✓ SendGrid configured!

:skip_sendgrid
echo.
echo ============================================================
echo.

REM Install packages
echo STEP 3: INSTALLING PACKAGES
echo.
echo Installing twilio...
.venv\Scripts\pip.exe install twilio -q
echo Installing sendgrid...
.venv\Scripts\pip.exe install sendgrid -q
echo Installing python-dotenv...
.venv\Scripts\pip.exe install python-dotenv -q
echo ✓ Packages installed!

echo.
echo ============================================================
echo.

REM Summary
echo ✅ SETUP COMPLETE!
echo.
echo NEXT STEPS:
echo   1. Close this window
echo   2. Close all other PowerShell windows
echo   3. Open NEW PowerShell window
echo   4. Run: ./run_dashboard.ps1
echo   5. Go to http://localhost:8501
echo   6. Visit page: 📧 Notifications
echo   7. Test SMS/Email sending!
echo.
echo ============================================================
pause
