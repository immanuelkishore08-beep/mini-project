🔐 GET FREE API CREDENTIALS (5-10 Minutes)
═══════════════════════════════════════════════════════════════

Choice 1 is faster (3 minutes), Choice 2 you can do if needed.

═══════════════════════════════════════════════════════════════
⚡ OPTION 1: TWILIO SMS (Recommended - Easiest)
═══════════════════════════════════════════════════════════════

STEP 1: Sign Up (2 minutes)
────────────────────────────
1. Go to: https://www.twilio.com/try-twilio
2. Click "Try for Free"
3. Sign up with email
4. Verify your email
5. Create account

STEP 2: Get Your Credentials (1 minute)
─────────────────────────────────────────
1. After login, go to Dashboard: https://console.twilio.com/
2. Look for "Account SID" - COPY THIS
3. Look for "Auth Token" - COPY THIS (click eye icon to show)
4. Under "Phone Numbers" → "Manage Phone Numbers" → "Get started"
5. Click "Get your Twilio phone number" - COPY THE NUMBER (like +1234567890)

You should now have 3 things:
  ✓ Account SID (like AC1234567890abcdef...)
  ✓ Auth Token (like abcdef1234567890...)
  ✓ Phone Number (like +1234567890)

STEP 3: Add Environment Variables (Windows)
─────────────────────────────────────────────
Open PowerShell as Administrator and run:

[System.Environment]::SetEnvironmentVariable('TWILIO_ACCOUNT_SID', 'your_account_sid_here', 'User')
[System.Environment]::SetEnvironmentVariable('TWILIO_AUTH_TOKEN', 'your_auth_token_here', 'User')
[System.Environment]::SetEnvironmentVariable('TWILIO_PHONE_NUMBER', '+1234567890', 'User')

Replace:
  - 'your_account_sid_here' with your real Account SID
  - 'your_auth_token_here' with your real Auth Token
  - '+1234567890' with your real Twilio phone number

STEP 4: Install Twilio Package
─────────────────────────────────
Open PowerShell and run:
pip install twilio

STEP 5: Restart Dashboard
──────────────────────────
Close the dashboard and run:
./run_dashboard.ps1

SMS should now work! Test in "Notifications" page.

═══════════════════════════════════════════════════════════════
📧 OPTION 2: SENDGRID EMAIL (Recommended - Most Reliable)
═══════════════════════════════════════════════════════════════

STEP 1: Sign Up (2 minutes)
────────────────────────────
1. Go to: https://sendgrid.com/
2. Click "Sign Up"
3. Fill in email, password, company (optional)
4. Check "I'm not a robot"
5. Create account
6. Verify email address

STEP 2: Get API Key (2 minutes)
────────────────────────────────
1. After login, go to: https://app.sendgrid.com/settings/api_keys
2. Click "Create API Key" button (top right)
3. Name it something like "Dashboard-SMS"
4. Click "Create & Copy"
5. COPY THE API KEY (appears in blue box)

SAVE THIS - You won't see it again!

STEP 3: Add Environment Variable (Windows)
────────────────────────────────────────────
Open PowerShell as Administrator and run:

[System.Environment]::SetEnvironmentVariable('SENDGRID_API_KEY', 'your_api_key_here', 'User')

Replace 'your_api_key_here' with your actual API key

STEP 4: Install SendGrid Package
──────────────────────────────────
Open PowerShell and run:
pip install sendgrid

STEP 5: Restart Dashboard
──────────────────────────
Close the dashboard and run:
./run_dashboard.ps1

Email should now work! Test in "Notifications" page.

═══════════════════════════════════════════════════════════════
⚙️ CHEAPER ALTERNATIVE: FREE GMAIL SMTP
═══════════════════════════════════════════════════════════════

If you want EMAIL only (no SendGrid cost):

STEP 1: Enable Gmail 2FA
────────────────────────
1. Go to: https://myaccount.google.com/
2. Click "Security" (left menu)
3. Enable "2-Step Verification"

STEP 2: Create App Password
─────────────────────────────
1. Go to: https://myaccount.google.com/apppasswords
2. Select "Mail" in dropdown
3. Select "Windows Computer" (or your device)
4. Click "Generate"
5. COPY the 16-digit password shown
6. Click "Done"

STEP 3: Add Environment Variables (Windows)
──────────────────────────────────────────────
Open PowerShell as Administrator and run:

[System.Environment]::SetEnvironmentVariable('SMTP_USER', 'your-email@gmail.com', 'User')
[System.Environment]::SetEnvironmentVariable('SMTP_PASSWORD', 'the-16-digit-password', 'User')

Replace:
  - 'your-email@gmail.com' with your actual Gmail address
  - 'the-16-digit-password' with the 16 digits from step 2 (no spaces)

STEP 4: Restart Dashboard
──────────────────────────
Close the dashboard and run:
./run_dashboard.ps1

Email should now work! Test in "Notifications" page.

═══════════════════════════════════════════════════════════════
✅ WHICH COMBINATION SHOULD YOU USE?
═══════════════════════════════════════════════════════════════

BEST (Most Professional):
  SMS: Twilio
  Email: SendGrid
  → Complete business solution, can handle volume

BUDGET-FRIENDLY:
  SMS: Twilio
  Email: Gmail SMTP (free)
  → SMS + Email working, minimal cost

QUICKEST:
  SMS: Twilio only
  → Skip email for now, add later

═══════════════════════════════════════════════════════════════
🧪 HOW TO TEST
═══════════════════════════════════════════════════════════════

1. Restart dashboard after adding env vars
2. Go to page: 📧 Notifications
3. Fill in passenger info:
   - Name: Test User
   - Phone: your phone number (for SMS testing)
   - Email: your email (for email testing)
   - Delay: 90 minutes
4. Click "📱 Send SMS" or "📧 Send Email"
5. Check your phone/email - message should arrive!

═══════════════════════════════════════════════════════════════
❓ TROUBLESHOOTING
═══════════════════════════════════════════════════════════════

SMS Not Working?
  ✓ Verify env var was set: $env:TWILIO_ACCOUNT_SID
  ✓ Restart dashboard AFTER setting env var
  ✓ Check internet connection
  ✓ Verify Twilio trial account (free tier has limits)

Email Not Working?
  ✓ Verify env var was set: $env:SENDGRID_API_KEY
  ✓ Restart dashboard AFTER setting env var
  ✓ Check spam folder
  ✓ Gmail: Make sure 2FA is enabled

Still Not Working?
  1. Run: python verify_dashboard.py
  2. Check for error messages in terminal
  3. Verify credentials are correct (exact copy-paste)

═══════════════════════════════════════════════════════════════
📋 QUICK CHECKLIST
═══════════════════════════════════════════════════════════════

TWILIO SMS:
  [ ] Sign up at twilio.com
  [ ] Copy Account SID
  [ ] Copy Auth Token
  [ ] Copy Phone Number
  [ ] Set 3 environment variables
  [ ] pip install twilio
  [ ] Restart dashboard
  [ ] Test in Notifications page

SENDGRID EMAIL:
  [ ] Sign up at sendgrid.com
  [ ] Create API key
  [ ] Copy API key
  [ ] Set 1 environment variable
  [ ] pip install sendgrid
  [ ] Restart dashboard
  [ ] Test in Notifications page

═══════════════════════════════════════════════════════════════
💰 COSTS
═══════════════════════════════════════════════════════════════

Twilio:
  - Free: 30-day trial with $15 credit
  - After: Pay-as-you-go ($0.0075 per SMS)
  - Perfect for testing

SendGrid:
  - Free: 100 emails/day forever
  - Paid: Starts at $14.95/month for unlimited
  - Perfect for low volume

Gmail SMTP:
  - Free: Unlimited emails
  - Risk: Can be flagged as "less secure"
  - Good for: Testing only

═══════════════════════════════════════════════════════════════
🚀 AFTER YOU GET CREDENTIALS
═══════════════════════════════════════════════════════════════

1. Set environment variables (instructions above)
2. Run: pip install twilio sendgrid
3. Restart dashboard: ./run_dashboard.ps1
4. Go to 📧 Notifications page
5. Test by sending SMS/Email
6. Watch system send REAL messages!

You're done! 🎉

═══════════════════════════════════════════════════════════════
