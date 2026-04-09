# 🚀 Dashboard Setup & Integration Guide

## 📋 Dashboard Overview

**Current Status:** ✅ Live at http://localhost:8501

**Pages:**
1. 🏠 Home / Overview
2. 🔮 Delay Prediction
3. 🌊 Cascade Analysis
4. 👥 Passenger Impact
5. 🛣️ Route Alternatives
6. 📧 Notifications Center
7. 🌩️ Live Demo
8. 📊 System Performance

---

## ⚙️ Real SMS/Email Integration Setup

### Option 1: Twilio (SMS Integration)

#### Installation
```bash
pip install twilio
```

#### Setup
1. Create Twilio account at https://www.twilio.com/
2. Get your credentials:
   - `TWILIO_ACCOUNT_SID`
   - `TWILIO_AUTH_TOKEN`
   - `TWILIO_PHONE` (your Twilio phone number)

3. Set environment variables:
```powershell
# Windows PowerShell
[System.Environment]::SetEnvironmentVariable('TWILIO_ACCOUNT_SID', 'your-account-sid', 'User')
[System.Environment]::SetEnvironmentVariable('TWILIO_AUTH_TOKEN', 'your-auth-token', 'User')
[System.Environment]::SetEnvironmentVariable('TWILIO_PHONE', '+1234567890', 'User')
```

#### Code to uncomment in dashboard_spec.py
Find the `send_real_sms()` function (~line 100) and uncomment:
```python
def send_real_sms(phone: str, message: str) -> bool:
    try:
        from twilio.rest import Client
        account_sid = os.getenv('TWILIO_ACCOUNT_SID')
        auth_token = os.getenv('TWILIO_AUTH_TOKEN')
        twilio_phone = os.getenv('TWILIO_PHONE')
        client = Client(account_sid, auth_token)
        message = client.messages.create(
            body=message,
            from_=twilio_phone,
            to=phone
        )
        return True
    except Exception as e:
        st.error(f"SMS Error: {str(e)}")
        return False
```

---

### Option 2: SendGrid (Email Integration)

#### Installation
```bash
pip install sendgrid
```

#### Setup
1. Create SendGrid account at https://sendgrid.com/
2. Generate API key from Settings → API Keys
3. Set environment variable:
```powershell
# Windows PowerShell
[System.Environment]::SetEnvironmentVariable('SENDGRID_API_KEY', 'your-api-key', 'User')
```

#### Code to uncomment in dashboard_spec.py
Find the `send_real_email()` function (~line 130) and uncomment:
```python
def send_real_email(email: str, subject: str, body: str) -> bool:
    try:
        from sendgrid import SendGridAPIClient
        from sendgrid.helpers.mail import Mail
        sg = SendGridAPIClient(os.getenv('SENDGRID_API_KEY'))
        message = Mail(
            from_email='noreply@airportdisruption.com',
            to_emails=email,
            subject=subject,
            html_content=body
        )
        response = sg.send(message)
        return response.status_code == 202
    except Exception as e:
        st.error(f"Email Error: {str(e)}")
        return False
```

---

### Option 3: AWS SNS (SMS Alternative)

#### Installation
```bash
pip install boto3
```

#### Setup
1. Create AWS account and configure credentials
2. Set environment variables:
```powershell
$env:AWS_ACCESS_KEY_ID = 'your-access-key'
$env:AWS_SECRET_ACCESS_KEY = 'your-secret-key'
$env:AWS_REGION = 'us-east-1'
```

---

### Option 4: SMTP (Email Alternative - Gmail)

#### Setup
1. Enable "Less secure apps" or use "App Password" for Gmail
2. Set environment variables:
```powershell
[System.Environment]::SetEnvironmentVariable('SMTP_USER', 'your-email@gmail.com', 'User')
[System.Environment]::SetEnvironmentVariable('SMTP_PASSWORD', 'your-app-password', 'User')
```

#### Code to use in send_real_email():
```python
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

def send_real_email(email: str, subject: str, body: str) -> bool:
    try:
        smtp_user = os.getenv('SMTP_USER')
        smtp_password = os.getenv('SMTP_PASSWORD')
        
        msg = MIMEMultipart()
        msg['From'] = smtp_user
        msg['To'] = email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'html'))
        
        server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
        server.login(smtp_user, smtp_password)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        st.error(f"Email Error: {str(e)}")
        return False
```

---

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
pip install twilio  # Optional: for SMS
pip install sendgrid  # Optional: for Email
```

### 2. Set Environment Variables
```powershell
# For Twilio SMS
[System.Environment]::SetEnvironmentVariable('TWILIO_ACCOUNT_SID', 'your-sid', 'User')
[System.Environment]::SetEnvironmentVariable('TWILIO_AUTH_TOKEN', 'your-token', 'User')
[System.Environment]::SetEnvironmentVariable('TWILIO_PHONE', '+1234567890', 'User')

# For SendGrid Email
[System.Environment]::SetEnvironmentVariable('SENDGRID_API_KEY', 'your-key', 'User')
```

### 3. Launch Dashboard
```powershell
./run_dashboard.ps1
```

### 4. Verify Setup
- Navigate to 📧 Notifications page
- Test SMS send button
- Test Email send button
- Verify messages appear in your email/phone

---

## 📊 Dashboard Features Explained

### Home / Overview Page
- Real-time system metrics
- Current disruptions count
- Flight monitoring status
- Passenger impact visualization
- System health indicators

### Delay Prediction
- Form inputs: Airline, airports, date/time, distance
- ML prediction (82.85% accuracy)
- Delay probability & duration
- Contributing factors visualization
- Recommendations

### Cascade Analysis
- Network simulation with BFS algorithm
- Hub selection & severity control
- Cascade spread visualization
- Critical airport ranking
- Hour-by-hour timeline

### Passenger Impact
- Pre-loaded passenger profiles
- Stress score calculation (0-100)
- Tier assignment (CRITICAL/HIGH/MEDIUM/LOW)
- Factor breakdown
- Recommended interventions

### Route Alternatives
- 3-option alternative routing
- Direct flight (recommended)
- Multi-modal (train + flight)
- Hotel + next day option
- Side-by-side comparison

### Notifications Center ⭐ **Ready for Real Integration**
- SMS message preview & send
- Email preview & send
- Batch operations
- Sent message log
- Tier-based template selection

### Live Demo
- Pre-loaded Atlanta storm scenario
- Interactive timeline (8 AM → 6 PM)
- Real-time metric updates
- Cascade visualization
- Final impact summary

### System Performance
- Model accuracy metrics
- Confusion matrix
- Historical trending
- Impact analysis
- Before/After comparison

---

## 🔧 Customization

### Change Message Templates
Edit `src/notifications.py`:
```python
self.templates = {
    'CRITICAL': {
        'sms': 'PRIORITY ALERT — {passenger_name}...',
        'email': '<html>Critical tier email...</html>'
    },
    # ... etc
}
```

### Modify Dashboard Style
```python
st.set_page_config(
    page_title="Your Title",
    page_icon="✈️",
    layout="wide",  # or "centered"
    initial_sidebar_state="expanded"  # or "collapsed"
)
```

### Add New Pages
1. Create `def page_new_feature():` function
2. Add to `pages` dictionary
3. Add radio button option in sidebar

---

## 🐛 Troubleshooting

### Dashboard Won't Start
```powershell
# Check port conflicts
Get-NetTCPConnection -LocalPort 8501

# Kill existing process
Stop-Process -Name streamlit -Force

# Try different port
streamlit run src/dashboard.py --server.port 8502
```

### Missing Models
- Verify all `.joblib` files exist in `models/` folder
- Check paths in `load_models()` function
- Ensure model filenames match exactly

### Import Errors
```powershell
# Reinstall all requirements
pip install -r requirements.txt --force-reinstall

# Check installed packages
pip list | grep -E 'streamlit|plotly|pandas'
```

### SMS/Email Not Sending
1. Verify API credentials are set correctly
2. Check internet connection
3. Review API service status
4. Check dashboard logs for error messages

---

## 📈 Performance Tips

### Caching
- Models cached with `@st.cache_resource` (load once per session)
- Data cached to reduce CSV reading
- Session state tracks alerts in memory

### Optimization
- Use `st.columns()` for faster rendering
- Minimize dataframe operations
- Use `use_container_width=True` for responsive design
- Placeholder for upcoming results

---

## 🎯 Next Steps

1. **Integration Priority:**
   - ✅ SMS integration (Twilio recommended - cheapest)
   - ✅ Email integration (SendGrid - reliable)

2. **Database:**
   - Add SQLite for persistent alert logs
   - Store passenger profiles
   - Historical disruption tracking

3. **Advanced Features:**
   - User authentication
   - Multi-user dashboard
   - Real-time database sync
   - Mobile app version

4. **Analytics:**
   - ML-driven insights
   - Passenger sentiment analysis
   - Predictive maintenance

---

## 📞 Support

For issues or questions:
1. Check error messages in dashboard (red boxes)
2. Review logs in terminal where dashboard runs
3. Test with sample data first
4. Verify all dependencies installed

---

**Dashboard Build Date:** March 14, 2026
**Version:** 2.0 - Specification Compliant
**Status:** Production Ready (with SMS/Email integration pending)
