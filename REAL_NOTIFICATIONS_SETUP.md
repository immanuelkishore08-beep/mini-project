# Real Notifications Setup Guide

This guide explains how to set up **real SMS and Email notifications** for the Flight Demo page.

## Option 1: SMS via Twilio (Recommended)

### Setup Steps:
1. **Create Twilio Account** - Go to https://www.twilio.com/console/sms/overview
2. **Get Credentials:**
   - Account SID (from dashboard)
   - Auth Token (from dashboard)
   - Phone Number (you'll be assigned one, e.g., +1234567890)

3. **Install Twilio:**
   ```bash
   pip install twilio
   ```

4. **Configure Environment Variables** - Create/edit `.env` file in project root:
   ```
   TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
   TWILIO_AUTH_TOKEN=your_auth_token_here
   TWILIO_PHONE_NUMBER=+1234567890
   ```

5. **Test SMS:**
   ```python
   from twilio.rest import Client
   account_sid = "YOUR_ACCOUNT_SID"
   auth_token = "YOUR_AUTH_TOKEN"
   client = Client(account_sid, auth_token)
   message = client.messages.create(
       body="Test message from Flight Alert System",
       from_="+1234567890",
       to="+919876543210"  # Indian number
   )
   print(message.sid)
   ```

---

## Option 2: Email via SendGrid (Recommended)

### Setup Steps:
1. **Create SendGrid Account** - Go to https://sendgrid.com
2. **Get API Key:**
   - Go to Settings → API Keys → Create API Key

3. **Install SendGrid:**
   ```bash
   pip install sendgrid
   ```

4. **Configure Environment Variables** - Add to `.env`:
   ```
   SENDGRID_API_KEY=SG.your_api_key_here
   SENDGRID_FROM_EMAIL=noreply@yourdomain.com
   ```

---

## Option 3: Email via Gmail SMTP

### Setup Steps:
1. **Enable 2FA on Gmail** - https://myaccount.google.com/security
2. **Create App Password:**
   - Go to https://myaccount.google.com/apppasswords
   - Select Mail & Windows
   - Google will generate password

3. **Configure Environment Variables** - Add to `.env`:
   ```
   SMTP_USER=your.email@gmail.com
   SMTP_PASSWORD=your_generated_app_password
   SMTP_SERVER=smtp.gmail.com
   SMTP_PORT=465
   ```

4. **Test Email:**
   ```python
   import smtplib
   from email.mime.text import MIMEText
   from email.mime.multipart import MIMEMultipart
   
   msg = MIMEMultipart()
   msg['Subject'] = 'Test'
   msg['From'] = 'your.email@gmail.com'
   msg['To'] = 'recipient@example.com'
   msg.attach(MIMEText('Test message', 'plain'))
   
   server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
   server.login('your.email@gmail.com', 'app_password')
   server.sendmail('your.email@gmail.com', 'recipient@example.com', msg.as_string())
   server.quit()
   ```

---

## How It Works in Demo Page:

1. **Passenger enters:**
   - Name
   - Phone number (+91 format for India)
   - Email address

2. **Validation:** System checks if contacts are valid

3. **Notification Buttons:**
   - 📱 **Send SMS** - Real SMS sent to passenger's phone
   - 📧 **Send Email** - Real email sent to passenger's inbox
   - 📢 **Push Notification** - Ready for mobile app integration

4. **Message Content:**
   - **For Delays:** Flight number, delay duration, new departure time
   - **For On-Time:** Confirmation, scheduled departure
   - **Format:** Professional, HTML-formatted email; SMS with key details

---

## Demo Without API Keys:

If you don't configure API keys, the system will show:
- ⚠️ "Service not configured" error message
- Instructions on how to set up

**The buttons will be disabled until valid phone/email is provided.**

---

## Production Considerations:

1. **Database:** Store notification history in database
2. **Rate Limiting:** Implement rate limiting to prevent spam
3. **Opt-in:** Passenger must opt-in for notifications
4. **Retry Logic:** Implement retry mechanism for failed sends
5. **Logging:** Log all notification attempts for compliance
6. **Phone Verification:** Send verification code to confirm number

---

## Testing Numbers (For Twilio):

Twilio provides test credentials that allow **5 free test messages** per SMS:
```
+1555010100
+1555010101
```

## Troubleshooting:

- **"Module not found"** → Run `pip install twilio sendgrid`
- **"Invalid credentials"** → Check .env file, restart Streamlit
- **"Permission denied"** → Check SMTP password, enable Less Secure Apps (if Gmail)
- **"Invalid phone format"** → Use +91XXXXXXXXXX for India or 0XXXXXXXXXX

---

## Quick Start:

```bash
# 1. Install packages
pip install twilio sendgrid

# 2. Create .env file with credentials
echo "TWILIO_ACCOUNT_SID=AC..." > .env
echo "TWILIO_AUTH_TOKEN=..." >> .env
echo "TWILIO_PHONE_NUMBER=+1..." >> .env
echo "SENDGRID_API_KEY=SG..." >> .env

# 3. Run dashboard
streamlit run src/dashboard.py

# 4. Go to Demo page, enter contact info, click "Run Full Analysis"
# 5. Click notification buttons to send real messages
```
