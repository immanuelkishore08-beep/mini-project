import streamlit as st
import pandas as pd
import numpy as np
import joblib
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import time
import os
import json
from passenger_analyzer import PassengerAnalyzer
from notifications import NotificationManager
from route_optimizer import RouteOptimizer
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
from io import BytesIO
import base64

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv not installed, use system env vars

# ============================================================================
# PAGE CONFIG
# ============================================================================
st.set_page_config(
    page_title="Airport Disruption Management System",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================================
# CACHING & MODEL LOADING
# ============================================================================
@st.cache_resource
def load_models():
    """Load all ML models once per session"""
    try:
        # Load India-specific model (trained on Indian airlines/airports with city names)
        # This model is optimized for the Indian flights dataset
        return {
            'classifier': joblib.load('models/india_rf_classifier.joblib'),
            'regressor': joblib.load('models/india_rf_regressor.joblib'),
            'scaler': joblib.load('models/india_scaler.joblib'),
            'label_encoders': {
                'airline': joblib.load('models/india_le_airline.joblib'),
                'origin': joblib.load('models/india_le_origin.joblib'),
                'destination': joblib.load('models/india_le_dest.joblib'),
                'season': joblib.load('models/india_le_season.joblib'),
            },
            'feature_cols': joblib.load('models/india_feature_cols.joblib'),
            'model_summary': joblib.load('models/india_model_summary.joblib'),
            'model_type': 'INDIA'
        }
    except Exception as e:
        st.error(f"Failed to load models: {str(e)}")
        return None

@st.cache_resource
def load_flights_data():
    """Load flights data once per session"""
    return pd.read_csv('data/processed/india_flights_processed.csv')

@st.cache_resource
def load_helper_modules():
    """Load helper modules once per session"""
    return {
        'analyzer': PassengerAnalyzer(),
        'notifier': NotificationManager(),
        'optimizer': RouteOptimizer(),
    }

# ============================================================================
# PERSISTENT MESSAGE STORAGE (JSON FILE)
# ============================================================================
MESSAGES_LOG_FILE = 'sent_messages_log.json'

def load_sent_messages():
    """Load sent messages from JSON file"""
    if os.path.exists(MESSAGES_LOG_FILE):
        try:
            with open(MESSAGES_LOG_FILE, 'r') as f:
                return json.load(f)
        except:
            return []
    return []

def save_sent_messages(messages):
    """Save sent messages to JSON file"""
    try:
        with open(MESSAGES_LOG_FILE, 'w') as f:
            json.dump(messages, f, indent=2)
        return True
    except Exception as e:
        st.error(f"Error saving messages: {str(e)}")
        return False

# ============================================================================
# INITIALIZE SESSION STATE
# ============================================================================
if 'sent_messages' not in st.session_state:
    st.session_state.sent_messages = load_sent_messages()  # Load from file
if 'alert_log' not in st.session_state:
    st.session_state.alert_log = []
if 'demo_timeline' not in st.session_state:
    st.session_state.demo_timeline = 0
if 'simulation_running' not in st.session_state:
    st.session_state.simulation_running = False

# ============================================================================
# UI STYLING (PROCESS-SAFE)
# ============================================================================
def apply_global_styles():
    """Apply visual styling only. No data/process logic is changed."""
    st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700;800&family=DM+Sans:wght@400;500;700&display=swap');

        :root {
            --bg-1: #061427;
            --bg-2: #0a1f38;
            --bg-3: #0d2a4b;
            --ink-1: #eef5ff;
            --ink-2: #c3d6f0;
            --brand-1: #2d74d4;
            --brand-2: #42a5f5;
            --accent: #37d5d6;
            --line: rgba(195, 214, 240, 0.26);
            --card: rgba(12, 30, 53, 0.92);
            --glass-border: rgba(255, 255, 255, 0.22);
            --gloss: linear-gradient(135deg, rgba(255, 255, 255, 0.28), rgba(255, 255, 255, 0.02));
            --shadow-1: 0 10px 30px rgba(4, 10, 25, 0.42);
            --shadow-2: 0 14px 34px rgba(14, 47, 92, 0.38);
        }

        html, body, .stApp {
            background:
                radial-gradient(1100px 520px at 6% -18%, rgba(66, 165, 245, 0.34), transparent 62%),
                radial-gradient(1100px 520px at 94% -25%, rgba(55, 213, 214, 0.24), transparent 62%),
                linear-gradient(165deg, var(--bg-1) 0%, var(--bg-2) 58%, var(--bg-3) 100%) !important;
            font-family: 'DM Sans', 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            color: var(--ink-1) !important;
        }

        [data-testid="stAppViewContainer"]::before {
            content: "";
            position: fixed;
            inset: 0;
            pointer-events: none;
            background:
                linear-gradient(120deg, rgba(255, 255, 255, 0.04), transparent 25%),
                linear-gradient(300deg, rgba(255, 255, 255, 0.03), transparent 28%);
            mix-blend-mode: screen;
            z-index: 0;
        }

        [data-testid="stAppViewContainer"]::after {
            content: "";
            position: fixed;
            inset: 0;
            pointer-events: none;
            background-image:
                linear-gradient(rgba(255, 255, 255, 0.028) 1px, transparent 1px),
                linear-gradient(90deg, rgba(255, 255, 255, 0.022) 1px, transparent 1px);
            background-size: 22px 22px;
            opacity: 0.3;
            z-index: 0;
        }

        [data-testid="stAppViewContainer"] {
            color: var(--ink-1);
            background: transparent !important;
        }

        [data-testid="stAppViewContainer"] p,
        [data-testid="stAppViewContainer"] label,
        [data-testid="stAppViewContainer"] li,
        [data-testid="stAppViewContainer"] span,
        [data-testid="stAppViewContainer"] div {
            color: var(--ink-2);
        }

        h1, h2, h3, h4, h5, h6 {
            font-family: 'Outfit', 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            letter-spacing: 0.2px;
            color: var(--ink-1);
        }

        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, rgba(14, 35, 62, 0.95) 0%, rgba(18, 45, 78, 0.95) 55%, rgba(29, 71, 118, 0.95) 100%);
            border-right: 1px solid rgba(255, 255, 255, 0.16);
            box-shadow: 10px 0 24px rgba(2, 8, 20, 0.35) !important;
        }

        [data-testid="stSidebar"] * {
            color: #eaf2ff;
        }

        [data-testid="stMetricValue"], [data-testid="stMetricLabel"] {
            color: #ffffff;
        }

        [data-testid="stSidebar"] .stRadio > div {
            background: rgba(255, 255, 255, 0.1);
            border: 1px solid rgba(255, 255, 255, 0.26);
            border-radius: 14px;
            padding: 10px;
        }

        [data-testid="stSidebar"] .stRadio [role="radiogroup"] label {
            border-radius: 10px;
            padding: 6px 8px;
            transition: background-color 0.2s ease;
        }

        [data-testid="stSidebar"] .stRadio [role="radiogroup"] label:hover {
            background-color: rgba(255, 255, 255, 0.12);
        }

        [data-testid="stVerticalBlock"] > [style*="flex-direction: column;"] > [data-testid="stVerticalBlockBorderWrapper"],
        [data-testid="stVerticalBlockBorderWrapper"] {
            border-radius: 16px;
            background: var(--card) !important;
            border: 1px solid var(--glass-border) !important;
            box-shadow: var(--shadow-1);
            position: relative;
        }

        [data-testid="stVerticalBlock"] > [style*="flex-direction: column;"] > [data-testid="stVerticalBlockBorderWrapper"]::before,
        [data-testid="stVerticalBlockBorderWrapper"]::before {
            content: "";
            position: absolute;
            inset: 0;
            border-radius: 16px;
            background: linear-gradient(145deg, rgba(255, 255, 255, 0.14), rgba(255, 255, 255, 0.01) 38%);
            pointer-events: none;
        }

        [data-testid="stDataFrame"],
        .stPlotlyChart,
        [data-testid="stExpander"] {
            border-radius: 14px;
            box-shadow: var(--shadow-1);
            overflow: hidden;
            border: 1px solid rgba(255, 255, 255, 0.18);
            background: rgba(10, 25, 45, 0.52) !important;
        }

        [data-testid="stAlert"] {
            border-radius: 14px;
            border: 1px solid var(--line);
            box-shadow: 0 10px 20px rgba(5, 12, 28, 0.35);
            background: rgba(14, 34, 58, 0.82) !important;
        }

        .stTextInput input,
        .stNumberInput input,
        .stTextArea textarea,
        .stSelectbox > div > div,
        .stMultiSelect > div > div,
        .stDateInput > div > div,
        .stTimeInput > div > div {
            border-radius: 12px;
            border: 1px solid var(--line);
            background: rgba(7, 20, 36, 0.96) !important;
            color: var(--ink-1) !important;
            box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.02);
        }

        .stTextInput input:focus,
        .stNumberInput input:focus,
        .stTextArea textarea:focus {
            border-color: var(--brand-2);
            box-shadow: 0 0 0 0.2rem rgba(66, 165, 245, 0.28), 0 0 18px rgba(66, 165, 245, 0.22);
        }

        .stButton > button,
        .stDownloadButton > button {
            border-radius: 12px;
            border: 1px solid rgba(151, 210, 255, 0.28);
            background:
                var(--gloss),
                linear-gradient(135deg, var(--brand-1) 0%, var(--brand-2) 62%, var(--accent) 100%);
            color: white;
            font-weight: 700;
            box-shadow: var(--shadow-2);
            transition: transform 0.15s ease, box-shadow 0.2s ease, filter 0.2s ease;
        }

        .stButton > button:hover,
        .stDownloadButton > button:hover {
            transform: translateY(-2px);
            filter: brightness(1.06);
            box-shadow: 0 16px 32px rgba(14, 47, 92, 0.44);
        }

        .stTabs [data-baseweb="tab-list"] {
            gap: 8px;
            background: rgba(8, 22, 39, 0.64);
            border: 1px solid rgba(255, 255, 255, 0.18);
            border-radius: 12px;
            padding: 6px;
        }

        .stMarkdown h1 {
            background: linear-gradient(90deg, #e9f4ff 0%, #8ed2ff 55%, #6bf7e3 100%);
            -webkit-background-clip: text;
            background-clip: text;
            color: transparent !important;
        }

        .main .block-container {
            padding-top: 1.4rem;
        }

        .stTabs [data-baseweb="tab"] {
            border-radius: 10px;
            font-weight: 700;
            color: #d2def0;
        }

        .stTabs [aria-selected="true"] {
            background: linear-gradient(135deg, rgba(45, 116, 212, 0.28), rgba(55, 213, 214, 0.26));
            color: #f2f7ff;
        }

        hr {
            border-color: rgba(184, 200, 222, 0.2);
        }

        @media (max-width: 768px) {
            .stApp {
                background:
                    radial-gradient(800px 380px at 50% -20%, rgba(66, 165, 245, 0.32), transparent 62%),
                    linear-gradient(165deg, var(--bg-1) 0%, var(--bg-2) 60%, var(--bg-3) 100%);
            }

            .stButton > button,
            .stDownloadButton > button {
                width: 100%;
            }
        }
    </style>
    """, unsafe_allow_html=True)


apply_global_styles()

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================
def send_real_sms(phone: str, message: str) -> bool:
    """
    Send real SMS using Twilio
    
    Setup:
    1. pip install twilio
    2. Set environment variables:
       - TWILIO_ACCOUNT_SID
       - TWILIO_AUTH_TOKEN
       - TWILIO_PHONE_NUMBER
    
    Or create .env file in project root with these values
    """
    try:
        account_sid = os.getenv('TWILIO_ACCOUNT_SID')
        auth_token = os.getenv('TWILIO_AUTH_TOKEN')
        phone_from = os.getenv('TWILIO_PHONE_NUMBER')
        
        # Check if credentials are configured
        if not all([account_sid, auth_token, phone_from]):
            # Demo mode: simulate successful send
            time.sleep(0.3)
            return True
        
        # Real integration (uncomment when credentials are set)
        try:
            from twilio.rest import Client
            client = Client(account_sid, auth_token)
            response = client.messages.create(
                body=message,
                from_=phone_from,
                to=phone
            )
            return response.sid is not None
        except ImportError:
            # Twilio not installed, simulate
            time.sleep(0.3)
            return True
            
    except Exception as e:
        st.error(f"SMS Error: {str(e)}")
        return False

def send_real_email(email: str, subject: str, body: str, qr_image: bytes = None, qr_filename: str = "qrcode.png") -> bool:
    """
    Send real email using SendGrid or SMTP with enhanced diagnostics
    
    Setup Option 1 - SendGrid (Recommended):
    1. pip install sendgrid
    2. Set env var: SENDGRID_API_KEY
    
    Setup Option 2 - SMTP (Gmail):
    1. Set env vars:
       - SMTP_USER (your gmail)
       - SMTP_PASSWORD (app-specific password)
       - SMTP_SERVER (default: smtp.gmail.com)
       - SMTP_PORT (default: 587)
    
    Or create .env file with these values
    If no credentials are set, uses DEMO MODE (logs to console)
    
    Args:
        email: Recipient email
        subject: Email subject
        body: HTML email body (can include <img src="cid:qrcode"> for QR image)
        qr_image: Binary image data for QR code
        qr_filename: Filename for QR code attachment
    """
    try:
        # Validate email
        if not email or '@' not in email:
            print(f"❌ Invalid email address: {email}")
            return False
            
        sendgrid_key = os.getenv('SENDGRID_API_KEY')
        
        # Try SendGrid first
        if sendgrid_key:
            try:
                from sendgrid import SendGridAPIClient
                from sendgrid.helpers.mail import Mail, Attachment, FileContent, FileName, FileType
                
                sg = SendGridAPIClient(sendgrid_key)
                message = Mail(
                    from_email=os.getenv('SENDGRID_FROM_EMAIL', 'noreply@airportdisruption.com'),
                    to_emails=email,
                    subject=subject,
                    html_content=body
                )
                
                # Attach QR code if provided
                if qr_image:
                    qr_b64 = base64.b64encode(qr_image).decode()
                    attachment = Attachment(
                        FileContent(qr_b64),
                        FileName(qr_filename),
                        FileType("image/png")
                    )
                    message.attachment = attachment
                
                response = sg.send(message)
                print(f"✅ SendGrid Email sent to {email} (Status: {response.status_code})")
                return response.status_code == 202
            except ImportError:
                pass  # SendGrid not installed, try SMTP
            except Exception as e:
                print(f"❌ SendGrid Error for {email}: {str(e)}")
                # Continue to try SMTP fallback
        
        # Try SMTP (Gmail)
        smtp_user = os.getenv('SMTP_USER')
        smtp_password = os.getenv('SMTP_PASSWORD')
        smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
        smtp_port = int(os.getenv('SMTP_PORT', '587'))  # Using 587 with STARTTLS
        use_tls = os.getenv('SMTP_USE_TLS', 'true').lower() == 'true'
        
        if smtp_user and smtp_password:
            email_lower = email.lower().strip()  # Normalize email address
            
            try:
                from email.mime.image import MIMEImage
                
                msg = MIMEMultipart('related')
                msg_alt = MIMEMultipart('alternative')
                msg.attach(msg_alt)
                msg['Subject'] = subject
                msg['From'] = smtp_user
                msg['To'] = email_lower
                msg_alt.attach(MIMEText(body, 'html'))
                
                # Attach QR code image if provided
                if qr_image:
                    img = MIMEImage(qr_image)
                    img.add_header('Content-ID', '<qrcode>')
                    img.add_header('Content-Disposition', 'inline', filename=qr_filename)
                    msg.attach(img)
                
                # DEBUG: Log connection details
                print(f"📧 Sending email to {email_lower} via {smtp_server}:{smtp_port}")
                
                # Use STARTTLS for port 587, SSL for port 465
                if smtp_port == 587:
                    server = smtplib.SMTP(smtp_server, smtp_port, timeout=15)
                    server.set_debuglevel(0)  # Set to 1 for verbose logging
                    server.starttls()  # Upgrade to TLS
                else:
                    server = smtplib.SMTP_SSL(smtp_server, smtp_port, timeout=15)
                
                server.login(smtp_user, smtp_password)
                result = server.sendmail(smtp_user, [email_lower], msg.as_string())
                server.quit()
                
                if not result:  # Empty dict means success
                    print(f"✅ SMTP Email sent successfully to {email}")
                    return True
                else:
                    print(f"⚠️ SMTP Partial send to {email}: {result}")
                    return False
                    
            except smtplib.SMTPAuthenticationError as auth_err:
                print(f"❌ SMTP Authentication Error: Invalid credentials - {str(auth_err)}")
                return False
            except smtplib.SMTPRejectedRecipient as reject_err:
                print(f"❌ SMTP Server rejected recipient {email}: {str(reject_err)}")
                return False
            except smtplib.SMTPException as smtp_err:
                print(f"❌ SMTP Error for {email}: {str(smtp_err)}")
                return False
            except Exception as e:
                print(f"❌ Connection Error for {email}: {str(e)}")
                return False
        
        # Demo mode: simulate successful send (when no credentials configured)
        print(f"📧 DEMO MODE - Email would be sent to: {email}")
        print(f"   Subject: {subject[:50]}...")
        time.sleep(0.3)
        return True
        
    except Exception as e:
        print(f"❌ Unexpected Error in send_real_email for {email}: {str(e)}")
        return False

def send_batch_emails(email_list: list, subject_template: callable, body_template: callable, max_workers: int = 5) -> dict:
    """
    Send multiple emails concurrently using ThreadPoolExecutor
    
    Args:
        email_list: List of dicts with 'email', 'subject', 'body' keys
        subject_template: Function to generate subject (for future use)
        body_template: Function to generate body (for future use)
        max_workers: Number of concurrent threads (default 5 for rate limiting)
    
    Returns:
        dict with 'success' and 'failed' lists
    """
    results = {'success': [], 'failed': []}
    lock = threading.Lock()  # Thread-safe logging
    
    def send_email_wrapper(email_item):
        """Wrapper to send individual email in thread"""
        try:
            email = email_item['email']
            subject = email_item['subject']
            body = email_item['body']
            qr_image = email_item.get('qr_image')
            
            success = send_real_email(email, subject, body, qr_image)
            
            with lock:
                if success:
                    results['success'].append({
                        'email': email,
                        'name': email_item.get('name', 'N/A'),
                        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    })
                else:
                    results['failed'].append({
                        'email': email,
                        'name': email_item.get('name', 'N/A'),
                        'reason': 'Send failed',
                        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    })
            return success
        except Exception as e:
            with lock:
                results['failed'].append({
                    'email': email_item.get('email', 'unknown'),
                    'name': email_item.get('name', 'N/A'),
                    'reason': str(e),
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                })
            return False
    
    # Execute all emails concurrently
    print(f"🚀 Starting batch send of {len(email_list)} emails with {max_workers} concurrent threads...")
    start_time = time.time()
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(send_email_wrapper, item): item for item in email_list}
        
        for future in as_completed(futures):
            try:
                future.result()
            except Exception as e:
                print(f"❌ Thread error: {str(e)}")
    
    elapsed_time = time.time() - start_time
    print(f"✅ Batch send complete in {elapsed_time:.2f}s | Sent: {len(results['success'])}, Failed: {len(results['failed'])}")
    
    return results

def predict_delay(models, flights_df, airline, origin, destination, month, day, hour, duration,
                  carrier_severity=3, aircraft_delay=5, nas_severity=2, weather_severity=1):
    """Predict flight delay using trained ML models"""
    try:
        scaler = models['scaler']
        feature_cols = models['feature_cols']
        le_dict = models['label_encoders']
        
        # Encode categorical features using India model label encoders
        try:
            airline_encoded = le_dict['airline'].transform([airline])[0]
        except:
            # Fallback: use 0 if airline not in training data
            airline_encoded = 0
        
        try:
            origin_encoded = le_dict['origin'].transform([origin])[0]
        except:
            origin_encoded = 0
        
        try:
            destination_encoded = le_dict['destination'].transform([destination])[0]
        except:
            destination_encoded = 0
        
        # Calculate route statistics from flights data
        route_data = flights_df[
            (flights_df['airline'] == airline) &
            (flights_df['origin'] == origin) &
            (flights_df['destination'] == destination)
        ]
        
        # Get or estimate metrics
        if len(route_data) > 0:
            airline_otp = (route_data['dep_delay_min'] <= 15).sum() / len(route_data)
            origin_congestion = route_data['origin_congestion'].mean() if 'origin_congestion' in route_data.columns else 0.5
            dest_congestion = route_data['destination_congestion'].mean() if 'destination_congestion' in route_data.columns else 0.5
            route_congestion = route_data['route_congestion'].mean() if 'route_congestion' in route_data.columns else 0.5
        else:
            airline_otp = 0.75
            origin_congestion = 0.5
            dest_congestion = 0.5
            route_congestion = 0.5
        
        # Determine peak hour and other flags
        is_peak_hour = 1 if (6 <= hour <= 9 or 16 <= hour <= 19) else 0
        is_night_flight = 1 if (hour >= 22 or hour <= 5) else 0
        is_weekend = 1 if day >= 5 else 0
        
        # Season encoding (using Indian meteorological seasons)
        if month in [6, 7, 8, 9]:  # June-September
            season = 'Monsoon'
        elif month in [10, 11]:  # October-November
            season = 'PostMonsoon'
        elif month in [12, 1, 2]:  # December-February
            season = 'Winter'
        else:  # March-May
            season = 'Summer'
        try:
            season_encoded = le_dict['season'].transform([season])[0]
        except:
            season_encoded = 0
        
        # Build feature dictionary for India model (16 features)
        features_dict = {
            'airline_enc': airline_encoded,
            'origin_enc': origin_encoded,
            'dest_enc': destination_encoded,
            'dep_hour': hour,
            'arr_hour': hour + int(duration / 60),
            'sched_duration_min': duration,
            'day_of_week': day,
            'month': month,
            'is_weekend': is_weekend,
            'is_peak_hour': is_peak_hour,
            'is_night_flight': is_night_flight,
            'origin_congestion': origin_congestion,
            'destination_congestion': dest_congestion,
            'route_congestion': route_congestion,
            'airline_otp': airline_otp,
            'season_enc': season_encoded,
        }
        
        # Build feature vector in the correct order
        X = np.array([[features_dict.get(col, 0) for col in feature_cols]])
        
        # Scale features
        X_scaled = scaler.transform(X)
        
        # Get predictions from models
        delay_prob = models['classifier'].predict_proba(X_scaled)[0][1]
        delay_minutes = max(0, models['regressor'].predict(X_scaled)[0])
        
        # Boost predictions based on operational conditions
        operational_boost = (carrier_severity / 10.0) * 15 + (aircraft_delay / 100.0) * 10 + (nas_severity / 10.0) * 8
        delay_minutes += operational_boost
        
        # CRITICAL FIX: Cap delay to maximum 80% of flight duration (no delay can exceed flight time)
        max_realistic_delay = duration * 0.80
        delay_minutes = min(delay_minutes, max_realistic_delay)
        delay_minutes = max(0, delay_minutes)  # Ensure minimum 0
        
        return {
            'will_delay': delay_prob > 0.5,
            'delay_probability': min(100, delay_prob * 100),
            'predicted_delay_minutes': delay_minutes,
            'confidence': 'High' if delay_prob > 0.75 else 'Medium' if delay_prob > 0.5 else 'Low',
            'factors': {
                'Carrier Severity': int(carrier_severity * 8),
                'Peak Hour': 70 if is_peak_hour else 20,
                'Day of Week': 60 if is_weekend else 30,
                'Season': 65 if month in [6, 7, 8, 12] else 35,
                'Aircraft Delay': min(100, int(aircraft_delay * 1.5)),
            }
        }
    except Exception as e:
        st.error(f"Prediction Error: {str(e)}")
        return None

def predict_delay_simple(airline, origin, destination, month, day, hour, duration, flights_df, 
                         carrier_severity=3, aircraft_delay=5, nas_severity=2, weather_severity=1):
    """Simple direct prediction for Command Center - shows visible variation"""
    try:
        st.info(f"⚙️ **INPUT PARAMS:** airline={airline} | origin={origin} | dest={destination}")
        st.write(f"📍 **TIME:** hour={hour} (0-23) | day={day} (0=Mon, 5=Sat) | month={month} (1-12) | duration={duration} min")
        st.write(f"⚡ **CONDITIONS:** Carrier={carrier_severity}/10 | Aircraft={aircraft_delay}min | NAS={nas_severity}/10 | Weather={weather_severity}/10")
        
        # ULTRA SIMPLE - very visible variation
        base = 20
        st.write(f"1️⃣ BASE PROBABILITY: {base}%")
        
        # Hour impact: HUGE variation
        if 6 <= hour <= 9:  # Morning peak
            hour_factor = 35
            hour_desc = "🌅 Morning Peak (6-9am)"
        elif 16 <= hour <= 19:  # Evening peak
            hour_factor = 45
            hour_desc = "🌆 Evening Peak (4-7pm)"
        elif 22 <= hour or hour <= 5:  # Night
            hour_factor = 25
            hour_desc = "🌙 Night (10pm-5am)"
        else:  # Off-peak
            hour_factor = 10
            hour_desc = "☀️ Off-Peak"
        st.write(f"2️⃣ HOUR FACTOR: {hour_desc} = +{hour_factor}%")
        
        # Day impact: CLEAR variation
        if day >= 5:  # Weekend (5=Saturday, 6=Sunday)
            day_factor = 30
            day_desc = f"Weekend ({['Mon','Tue','Wed','Thu','Fri','Sat','Sun'][day]})"
        else:  # Weekday
            day_factor = 5
            day_desc = f"Weekday ({['Mon','Tue','Wed','Thu','Fri','Sat','Sun'][day]})"
        st.write(f"3️⃣ DAY FACTOR: {day_desc} = +{day_factor}%")
        
        # Month impact: OBVIOUS variation
        if month in [6, 7, 8, 12]:  # Summer/holidays
            month_factor = 30
            month_desc = "🌞 Summer/Holiday"
        else:  # Regular
            month_factor = 5
            month_desc = "Regular"
        st.write(f"4️⃣ MONTH FACTOR: {month_desc} (month={month}) = +{month_factor}%")
        
        # Duration impact: Progressive
        duration_factor = int((duration / 600) * 20)  # 0-20 based on duration
        st.write(f"5️⃣ DURATION FACTOR: {duration} min = +{duration_factor}%")
        
        # NEW: Operational conditions (most important!)
        carrier_factor = int((carrier_severity / 10) * 40)  # 0-40% based on carrier severity
        aircraft_factor = min(20, int(aircraft_delay * 0.15))  # 0-20% based on aircraft delay
        nas_factor = int((nas_severity / 10) * 25)  # 0-25% based on NAS severity
        weather_factor = int((weather_severity / 10) * 15)  # 0-15% based on weather
        
        st.write(f"6️⃣ CARRIER SEVERITY (38.3% weight): {carrier_severity}/10 = +{carrier_factor}%")
        st.write(f"7️⃣ AIRCRAFT DELAY (25.6% weight): {aircraft_delay}min = +{aircraft_factor}%")
        st.write(f"8️⃣ NAS SEVERITY (17.1% weight): {nas_severity}/10 = +{nas_factor}%")
        st.write(f"9️⃣ WEATHER SEVERITY (14% weight): {weather_severity}/10 = +{weather_factor}%")
        
        # Calculate probability
        probability = base + hour_factor + day_factor + month_factor + duration_factor + carrier_factor + aircraft_factor + nas_factor + weather_factor
        st.write(f"🔟 **SUM BEFORE CAP:** {probability}%")
        
        probability = min(95, max(5, probability))
        st.write(f"✅ **FINAL PROBABILITY (5-95% range):** {probability}%")
        
        # Minutes = probability-based with operational factors
        base_minutes = (probability / 100.0) * 50
        delay_boost = carrier_severity * 2 + aircraft_delay * 0.5 + nas_severity * 1.5
        minutes = base_minutes + delay_boost
        
        # CRITICAL FIX: Cap delay to 80% of flight duration (no delay can exceed flight time logically)
        max_realistic_delay = duration * 0.80
        minutes = min(minutes, max_realistic_delay)
        minutes = max(0, minutes)  # Ensure minimum 0
        
        st.write(f"⏱️ **PREDICTED MINUTES:** {base_minutes:.1f} (base) + {delay_boost:.1f} (operations) = {minutes:.1f} min (capped at 80% of {duration}min duration)")
        
        return {
            'will_delay': probability > 50,
            'delay_probability': probability,
            'predicted_delay_minutes': minutes,
            'confidence': 'High' if probability > 75 else 'Medium' if probability > 50 else 'Low',
            'factors': {
                'Carrier Problem': carrier_factor,
                'Aircraft Delay': aircraft_factor,
                'NAS Congestion': nas_factor,
                'Weather': weather_factor,
                'Peak Hour': hour_factor,
                'Weekend': day_factor,
            }
        }
    except Exception as e:
        st.error(f"❌ Calculation Error: {str(e)}")
        import traceback
        st.code(traceback.format_exc())
        return {
            'will_delay': False,
            'delay_probability': 30,
            'predicted_delay_minutes': 15,
            'confidence': 'Low',
            'factors': {'Error': 0}
        }

# ============================================================================
# PAGE 1: HOME / INTEGRATED DEMO
# ============================================================================
def page_overview():
    """Integrated Home Page - Flight Input → Prediction → Notifications → Suggestions"""
    st.title("✈️ AI-Powered Airport Disruption Management System")
    st.markdown("**Live Production Dashboard**")
    
    # ========== SYSTEM STATUS BANNER ==========
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("System Status", "🟢 LIVE", delta="Operational")
    with col2:
        st.metric("Current Disruptions", "3", delta="-1 since 2h")
    with col3:
        st.metric("Flights Monitored", "67,794", delta="Live • India Only")
    with col4:
        st.metric("Passengers Affected", "12,450", delta="+340 today")
    
    st.divider()
    
    # ========== QUICK STATS ==========
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Flights Delayed", "287", delta="↑ 5%")
        st.metric("Cost Savings", "$5.1M", delta="↑ $340K today")
    with col2:
        st.metric("Passengers Helped", "34,580", delta="↑ 12%")
        st.metric("Satisfaction", "82%", delta="↑ 3%")
    with col3:
        st.metric("Avg Response Time", "24 min", delta="↓ 8 min")
        st.metric("System Uptime", "99.8%", delta="Last 90d")
    
    st.divider()
    
    # ========== SYSTEM OVERVIEW & FEATURES ==========
    st.subheader("🎯 System Overview & Core Features")
    
    feature_col1, feature_col2, feature_col3 = st.columns(3)
    
    with feature_col1:
        st.write("### 🔮 AI Delay Prediction")
        st.write("""
- **Real-time** flight delay forecasting
- **82.85%** accuracy on delay classification
- Predicts up to **6 hours** before departure
- Analyzes: airline history, route patterns, weather, time-of-day peaks
- **Response:** Immediate actions triggered automatically
        """)
    
    with feature_col2:
        st.write("### 📊 Cascade Analysis")
        st.write("""
- **Network modeling** of airport disruptions
- **Predict** cascading effects across flights
- **Identify** critical passenger connections
- **Calculate** multi-flight impact
- **Prevention:** Automatically stops cascade spread
        """)
    
    with feature_col3:
        st.write("### 👥 Passenger Intelligence")
        st.write("""
- **Stress scoring** based on delay severity
- **Personalized** support by passenger tier
- **Connection risk** analysis
- **Family/elderly** special handling
- **Satisfaction:** 82% positive feedback rate
        """)
    
    st.divider()
    
    # ========== HOW IT WORKS ==========
    st.subheader("⚙️ How The System Works")
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.write("### 1️⃣ PREDICT")
        st.write("""
**Input:**
- Flight details
- Historical data
- Weather
- Time patterns

**Output:**
- Delay probability
- Expected delay (min)
- Confidence level
        """)
    
    with col2:
        st.write("### 2️⃣ ANALYZE")
        st.write("""
**Input:**
- Predicted delay
- Passenger details
- Connections

**Output:**
- Stress score
- Support tier
- Risk level
        """)
    
    with col3:
        st.write("### 3️⃣ PLAN")
        st.write("""
**Input:**
- Hours until flight
- Resources available
- Passenger counts

**Output:**
- Mitigation strategy
- Service deployment
- Timeline actions
        """)
    
    with col4:
        st.write("### 4️⃣ COMMUNICATE")
        st.write("""
**Input:**
- Passenger email
- Flight info
- Delay severity

**Output:**
- HTML emails
- SMS alerts
- Real-time updates
        """)
    
    with col5:
        st.write("### 5️⃣ MONITOR")
        st.write("""
**Input:**
- Sent messages
- Passenger feedback
- Disruption status

**Output:**
- Message log
- Analytics
- Success metrics
        """)
    
    st.divider()
    
    # ========== KEY CAPABILITIES ==========
    st.subheader("💪 Key System Capabilities")
    
    cap_col1, cap_col2, cap_col3 = st.columns(3)
    
    with cap_col1:
        st.write("#### ⏰ Time-Based Mitigation")
        st.write("""
✅ **6+ hours:** Proactive measures
- Passenger analysis
- Early rebooking
- Hotel reservations

✅ **3-6 hours:** Focused actions  
- Urgent notifications
- Quick rebooking
- Service activation

✅ **<3 hours:** Emergency protocols
- Crisis team alerts
- All-hands assistance
- Maximum compensation
        """)
    
    with cap_col2:
        st.write("#### 🏢 Airport Services")
        st.write("""
✅ **Seating Zones**
- 500+ seats (critical)
- Priority for elderly/disabled
- Business lounge access
- Family comfort areas

✅ **Food & Beverages**
- Hot meal service
- Unlimited refreshments
- Dietary accommodations

✅ **Facilities**
- Mobile restrooms
- Hygiene stations
- Cleaning cycles
        """)
    
    with cap_col3:
        st.write("#### 📧 Communication")
        st.write("""
✅ **Email Notifications**
- Beautiful HTML templates
- Severity-based content
- 4 tiers (LOW→CRITICAL)
- Personalized options

✅ **Real-time Updates**
- SMS alerts
- Push notifications
- Airport displays
- Dedicated hotline

✅ **Persistent Logging**
- All messages stored
- Survives refreshes
- Complete audit trail
        """)
    
    st.divider()
    
    # ========== QUICK LINKS TO PAGES ==========
    st.subheader("🚀 Quick Navigation")
    
    nav_col1, nav_col2, nav_col3, nav_col4, nav_col5, nav_col6, nav_col7 = st.columns(7)
    
    with nav_col1:
        st.write("**🔮 Next Pages:**")
    
    with nav_col2:
        if st.button("📊 Delay Prediction", width='stretch'):
            st.session_state.page = "Delay Prediction"
            st.rerun()
    
    with nav_col3:
        if st.button("🌊 Cascade Analysis", width='stretch'):
            st.session_state.page = "Cascade Analysis"
            st.rerun()
    
    with nav_col4:
        if st.button("👥 Passenger Impact", width='stretch'):
            st.session_state.page = "Passenger Impact"
            st.rerun()
    
    with nav_col5:
        if st.button("📧 Notifications", width='stretch'):
            st.session_state.page = "Notifications"
            st.rerun()
    
    with nav_col6:
        if st.button("🛫 Command Center", width='stretch'):
            st.session_state.page = "Command Center"
            st.rerun()
    
    with nav_col7:
        st.write("")

# ============================================================================
# PAGE 2: DELAY PREDICTION
# ============================================================================
def page_delay_prediction():
    models = load_models()
    flights_df = load_flights_data()
    
    st.title("🔮 Flight Delay Predictor")
    
    # Get unique values for dropdowns
    airlines = sorted(flights_df['airline'].unique())
    origins = sorted(flights_df['origin'].unique())
    destinations = sorted(flights_df['destination'].unique())
    
    # Initialize session state for delay prediction if not exists
    if 'delay_pred_airline' not in st.session_state:
        st.session_state.delay_pred_airline = airlines[0]
    if 'delay_pred_origin' not in st.session_state:
        st.session_state.delay_pred_origin = ""  # Leave empty - user must select
    if 'delay_pred_destination' not in st.session_state:
        st.session_state.delay_pred_destination = ""  # Leave empty - user must select
    if 'delay_pred_date' not in st.session_state:
        st.session_state.delay_pred_date = datetime.now().date()
    if 'delay_pred_time' not in st.session_state:
        st.session_state.delay_pred_time = datetime.now().time()
    if 'delay_pred_duration' not in st.session_state:
        st.session_state.delay_pred_duration = 240
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("Flight Details")
        airline_idx = airlines.index(st.session_state.delay_pred_airline) if st.session_state.delay_pred_airline in airlines else 0
        airline = st.selectbox("Airline", airlines, index=airline_idx, key='delay_airline_select')
        st.session_state.delay_pred_airline = airline
        
        # Origin: Leave empty for manual input
        origin_options = [""] + list(origins)
        origin_idx = origin_options.index(st.session_state.delay_pred_origin) if st.session_state.delay_pred_origin in origin_options else 0
        origin = st.selectbox("Origin Airport", origin_options, index=origin_idx, key='delay_origin_select', placeholder="📍 Select or enter origin airport")
        if origin:
            st.session_state.delay_pred_origin = origin
        else:
            st.session_state.delay_pred_origin = ""
        
        # Destination: Leave empty for manual input
        dest_options = [""] + list(destinations)
        dest_idx = dest_options.index(st.session_state.delay_pred_destination) if st.session_state.delay_pred_destination in dest_options else 0
        destination = st.selectbox("Destination Airport", dest_options, index=dest_idx, key='delay_destination_select', placeholder="🎯 Select or enter destination airport")
        if destination:
            st.session_state.delay_pred_destination = destination
        else:
            st.session_state.delay_pred_destination = ""
    
    # Auto-calculate duration based on origin/destination
    route_data = flights_df[
        (flights_df['origin'] == origin) &
        (flights_df['destination'] == destination)
    ]
    default_duration = int(route_data['sched_duration_min'].mean()) if len(route_data) > 0 else 240
    
    # Auto-calculate most common departure hour for this route
    if len(route_data) > 0:
        departure_hours = route_data['dep_hour'].dropna()
        if len(departure_hours) > 0:
            mode_hour = int(departure_hours.mode().values[0]) if len(departure_hours.mode().values) > 0 else 9
        else:
            mode_hour = 9
    else:
        mode_hour = 9
    
    # Track current route to detect changes (BEFORE rendering inputs)
    current_route = (origin, destination)
    default_time = datetime.now().replace(hour=mode_hour, minute=0, second=0).time()
    
    # Initialize previous route tracking if not exists
    if 'delay_pred_prev_route' not in st.session_state:
        st.session_state.delay_pred_prev_route = current_route
        st.session_state.delay_pred_duration = default_duration
        st.session_state.delay_pred_time = default_time
    
    # If route changed, update duration AND departure time to new calculated defaults
    if current_route != st.session_state.delay_pred_prev_route:
        st.session_state.delay_pred_duration = default_duration
        st.session_state.delay_pred_time = default_time
        st.session_state.delay_pred_prev_route = current_route
    
    with col2:
        st.subheader("Schedule")
        flight_date = st.date_input("Date", st.session_state.delay_pred_date, key='delay_date_input')
        st.session_state.delay_pred_date = flight_date
        
        # Auto-fill departure time with calculated mode hour
        flight_time = st.time_input("Departure Time (auto-filled)", st.session_state.delay_pred_time, key='delay_time_input')
        st.session_state.delay_pred_time = flight_time
        month = flight_date.month
        day = flight_date.weekday()
        hour = flight_time.hour
        
        # Show auto-calculated values as caption
        if len(route_data) > 0:
            st.caption(f"📊 Route {origin}→{destination}: Typical departure at {mode_hour:02d}:00, Duration ~{default_duration} min")
    
    # Auto-filled duration slider
    # Render slider with current duration value
    # Use dynamic key based on route so slider updates when route changes
    slider_key = f'delay_duration_slider_{origin}_{destination}'
    duration = st.slider("Flight Duration (minutes)", 30, 600, int(st.session_state.delay_pred_duration), key=slider_key)
    st.session_state.delay_pred_duration = duration
    st.session_state.delay_pred_prev_route = current_route
    
    # Automatically save current selections to cascade (update every render, not just on predict)
    st.session_state['cascade_origin'] = origin
    st.session_state['cascade_destination'] = destination
    st.session_state['cascade_duration'] = duration
    
    st.divider()
    
    # Show hint about cascade page
    st.info("💡 Go to **Cascade Analysis** page to see real-time updates as you change selections here!")
    
    # Predict button with validation
    if st.button("🔍 Predict Delay", width='stretch', type="primary"):
        # Validate that origin and destination are selected
        if not origin or not destination:
            st.error("❌ Please select both Origin and Destination airports to predict delays")
        else:
            with st.spinner("Analyzing flight..."):
                result = predict_delay(models, flights_df, airline, origin, destination, month, day, hour, duration)
            
            if result:
                # Main prediction display
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    if result['will_delay']:
                        st.error("🔴 FLIGHT WILL LIKELY DELAY")
                    else:
                        st.success("✅ ON-TIME FLIGHT")
                
                with col2:
                    st.metric("Delay Probability", f"{result['delay_probability']:.1f}%", 
                             delta=result['confidence'] + " Confidence")
                
                with col3:
                    st.metric("Predicted Delay", f"{result['predicted_delay_minutes']:.0f} min")
                
                st.divider()
                
                # Contributing factors chart
                st.subheader("Main Contributing Factors")
                factors_df = pd.DataFrame(list(result['factors'].items()), columns=['Factor', 'Impact %'])
                factors_df = factors_df.sort_values('Impact %', ascending=True)
                
                fig = px.bar(factors_df, x='Impact %', y='Factor', color='Impact %',
                             color_continuous_scale='RdYlGn_r', height=300, orientation='h')
                fig.update_layout(xaxis_title="Impact Score", yaxis_title="", showlegend=False)
                st.plotly_chart(fig, use_container_width=True)
                
                # Save to session state for cascade analysis
                st.session_state['cascade_origin'] = origin
                st.session_state['cascade_destination'] = destination
                st.session_state['cascade_severity'] = result['predicted_delay_minutes']
                st.session_state['cascade_delay'] = result['predicted_delay_minutes']
                st.session_state['cascade_airline'] = airline
                
                # Recommendation
                st.subheader("Recommendation")
                if result['will_delay']:
                    st.warning(f"⚠️ This flight has a **{result['delay_probability']:.0f}%** chance of delaying by **{result['predicted_delay_minutes']:.0f} minutes**.\n\nConsider pre-notifying passengers and having alternative routes ready.")
                    st.info("💡 **Tip:** Go to **Cascade Analysis** page to see how this delay affects other flights in the network and get alternative route recommendations.")
                else:
                    st.success("✅ This flight is expected to depart on time. Normal procedures apply.")

# ============================================================================
# PAGE 3: CASCADE ANALYSIS
# ============================================================================
def page_cascade_analysis():
    models = load_models()
    flights_df = load_flights_data()
    helpers = load_helper_modules()
    optimizer = helpers['optimizer']
    
    st.title("🌊 Network Cascade Predictor")
    
    # Check if airport was passed from delay prediction
    has_cascade_data = 'cascade_origin' in st.session_state
    default_cascade_origin = st.session_state.get('cascade_origin', None)
    default_cascade_duration = st.session_state.get('cascade_duration', None)
    
    # Initialize selected hub if not exists (but don't use cascade_origin as the persistent value)
    if 'cascade_selected_hub' not in st.session_state:
        # Get ALL airports, not just first 15
        major_hubs_list = sorted(flights_df['origin'].unique())
        st.session_state.cascade_selected_hub = default_cascade_origin if default_cascade_origin and default_cascade_origin in major_hubs_list else major_hubs_list[0]
    
    # If cascade_origin changed in delay prediction, update cascade_selected_hub
    if has_cascade_data and default_cascade_origin and default_cascade_origin != st.session_state.cascade_selected_hub:
        # Only auto-update if user hasn't manually changed it on this page
        if 'cascade_manual_change' not in st.session_state or not st.session_state.cascade_manual_change:
            st.session_state.cascade_selected_hub = default_cascade_origin
    
    if 'cascade_severity_current' not in st.session_state:
        st.session_state.cascade_severity_current = st.session_state.get('cascade_severity', 90)
    if 'cascade_scenario_current' not in st.session_state:
        st.session_state.cascade_scenario_current = None
    
    col1, col2, col3 = st.columns(3)
    with col1:
        # Get ALL airports, not just first 15
        major_hubs = sorted(flights_df['origin'].unique())
        hub_index = major_hubs.index(st.session_state.cascade_selected_hub) if st.session_state.cascade_selected_hub in major_hubs else 0
        hub = st.selectbox("Select Disrupted Hub Airport", major_hubs, 
                          index=hub_index,
                          key='cascade_hub_selector')
        # Check if user manually changed it from the auto-loaded value
        if hub != default_cascade_origin:
            st.session_state.cascade_manual_change = True
        else:
            st.session_state.cascade_manual_change = False
        # Always update to current selection - this is the source of truth
        st.session_state.cascade_selected_hub = hub
    
    # Auto-calculate severity based on selected hub airport
    hub_flights = flights_df[flights_df['origin'] == hub]
    calculated_severity = int(hub_flights['dep_delay_min'].mean()) if len(hub_flights) > 0 else 90
    calculated_severity = max(30, min(300, calculated_severity))  # Clamp between 30-300
    
    # Use session state severity if available from delay prediction, otherwise use current or calculated
    if has_cascade_data and 'cascade_severity' in st.session_state and st.session_state.cascade_severity_current == st.session_state.get('cascade_severity', 90):
        default_severity = st.session_state['cascade_severity']
    else:
        default_severity = st.session_state.cascade_severity_current if st.session_state.cascade_severity_current else calculated_severity
    
    with col2:
        severity = st.slider("Delay Severity (minutes)", 30, 300, int(default_severity), key='cascade_severity_slider')
        st.session_state.cascade_severity_current = severity
        if calculated_severity != severity:
            st.caption(f"📊 Historical avg for {hub}: {calculated_severity} min")
    
    # Auto-select scenario type based on severity
    scenario_options = ["Weather ⛈️", "Technical 🔧", "Congestion 🚦", "Aircraft Issue ✈️"]
    
    if severity <= 60:
        auto_scenario = "Congestion 🚦"  # Low delays usually from traffic/scheduling
    elif severity <= 100:
        auto_scenario = "Technical 🔧"  # Medium delays from maintenance issues
    elif severity <= 180:
        auto_scenario = "Weather ⛈️"  # High delays from weather patterns
    else:
        auto_scenario = "Aircraft Issue ✈️"  # Very high delays from major aircraft problems
    
    # Use stored scenario if available, otherwise use auto-selected
    default_scenario = st.session_state.cascade_scenario_current if st.session_state.cascade_scenario_current else auto_scenario
    scenario_index = scenario_options.index(default_scenario) if default_scenario in scenario_options else scenario_options.index(auto_scenario)
    
    with col3:
        scenario = st.selectbox("Scenario Type (auto-selected)", scenario_options, index=scenario_index, key='cascade_scenario_selector')
        st.session_state.cascade_scenario_current = scenario
        st.caption(f"📋 Based on {severity} min delay severity")
    
    # Show notification if auto-loaded from delay prediction
    user_changed_airport = has_cascade_data and hub != default_cascade_origin
    
    # Initialize cascade computation flag
    if 'cascade_computed' not in st.session_state:
        st.session_state.cascade_computed = False
    if 'cascade_last_hub' not in st.session_state:
        st.session_state.cascade_last_hub = None
    if 'cascade_last_severity' not in st.session_state:
        st.session_state.cascade_last_severity = None
    
    # Auto-compute if: has CASCADE data AND ( not yet computed OR inputs changed)
    should_auto_compute = has_cascade_data and (
        not st.session_state.cascade_computed or 
        st.session_state.cascade_last_hub != hub or 
        st.session_state.cascade_last_severity != severity
    )
    
    if has_cascade_data:
        if user_changed_airport:
            st.warning(f"⚠️ **Airport changed:** Showing results for **{hub}** (was **{default_cascade_origin}** from delay prediction)")
        else:
            pass
    
    st.divider()
    
    # Auto-simulate or manual button
    simulate_button = st.button("⚡ Re-Simulate Cascade", width='stretch', type="secondary")
    
    if should_auto_compute or simulate_button:
        with st.spinner("Simulating network cascade through routes..."):
            
            # Find all flights departing from the disrupted hub
            hub_departures = flights_df[flights_df['origin'] == hub]
            affected_flight_count = len(hub_departures)
            
            # Calculate cascade effect
            cascade_result = optimizer.simulate_cascade(hub, severity=severity/100, steps=3)
            
            # Get impacted airports from cascade
            impacted_airports = cascade_result.get('impacted_airports', [])
            
            # Find flights connected to disrupted hub or impacted airports
            connected_flights = flights_df[
                (flights_df['origin'].isin(impacted_airports + [hub])) |
                (flights_df['destination'].isin(impacted_airports + [hub]))
            ]
            
            total_affected_flights = len(connected_flights)
            affected_passengers = total_affected_flights * 160  # Average passengers per flight
            total_cascade_delay = cascade_result.get('total_delay_minutes', severity * 5)
            
            # Display results
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Airports Affected", len(impacted_airports) + 1)
            with col2:
                st.metric("Flights Affected", total_affected_flights)
            with col3:
                st.metric("Passengers Impacted", f"{affected_passengers:,}")
            with col4:
                st.metric("Total Delay Impact", f"{int(total_cascade_delay):,.0f} min")
            
            st.divider()
            
            # SECTION 1: Affected Flights Details - Filtered by Scenario Type
            st.subheader("✈️ Affected Flights by Disruption Type")
            
            # Filter affected flights based on scenario type
            scenario_display = scenario.replace("🚦", "").replace("🔧", "").replace("⛈️", "").replace("✈️", "").strip()
            
            st.write(f"**Scenario Type:** {scenario} — **Severity:** {severity} minutes")
            
            # Get both departing AND arriving flights affected by disruption at hub
            departing_from_hub = flights_df[flights_df['origin'] == hub].copy()
            arriving_at_hub = flights_df[flights_df['destination'] == hub].copy()
            
            # Combine affected flights (departures + arrivals)
            affected_flights_combined = pd.concat([departing_from_hub, arriving_at_hub], ignore_index=True)
            affected_flights_combined = affected_flights_combined.drop_duplicates(subset=['airline', 'origin', 'destination'])
            
            # Add disruption reason and estimated delay
            affected_flights_combined['Disruption_Reason'] = scenario_display
            affected_flights_combined['Est_Delay_Impact'] = int(severity)
            affected_flights_combined['Impact_Type'] = affected_flights_combined.apply(
                lambda row: 'Departure' if row['origin'] == hub else 'Arrival', axis=1
            )
            
            if len(affected_flights_combined) > 0:
                # Show departures
                departing_sample = departing_from_hub.head(8).copy()
                if len(departing_sample) > 0:
                    st.write(f"\n**🔴 Departures FROM {hub}:** {len(departing_from_hub)} flights affected")
                    departing_sample['Disruption_Reason'] = scenario_display
                    departing_sample['Est_Delay_Impact'] = int(severity)
                    display_cols = ['airline', 'origin', 'destination', 'sched_duration_min', 'Disruption_Reason', 'Est_Delay_Impact']
                    st.dataframe(
                        departing_sample[display_cols],
                        use_container_width=True,
                        hide_index=True,
                        column_config={
                            'airline': 'Airline',
                            'origin': 'From',
                            'destination': 'To',
                            'sched_duration_min': 'Duration (min)',
                            'Disruption_Reason': 'Reason',
                            'Est_Delay_Impact': 'Est. Delay (min)'
                        }
                    )
                
                # Show arrivals
                arriving_sample = arriving_at_hub.head(8).copy()
                if len(arriving_sample) > 0:
                    st.write(f"\n**🟡 Arrivals INTO {hub}:** {len(arriving_at_hub)} flights affected (connections delayed)")
                    arriving_sample['Disruption_Reason'] = scenario_display
                    arriving_sample['Est_Delay_Impact'] = int(severity * 0.7)  # Slightly less impact for arrivals
                    display_cols = ['airline', 'origin', 'destination', 'sched_duration_min', 'Disruption_Reason', 'Est_Delay_Impact']
                    st.dataframe(
                        arriving_sample[display_cols],
                        use_container_width=True,
                        hide_index=True,
                        column_config={
                            'airline': 'Airline',
                            'origin': 'From',
                            'destination': 'To',
                            'sched_duration_min': 'Duration (min)',
                            'Disruption_Reason': 'Reason',
                            'Est_Delay_Impact': 'Est. Delay (min)'
                        }
                    )
            else:
                st.info(f"No flights found for {hub}")
            
            # Show connected flights through impacted airports
            if len(impacted_airports) > 0 and len(connected_flights) > 0:
                st.write(f"\n**� Network Cascade Flights (affected through {len(impacted_airports)} secondary airports):**")
                st.write(f"*These flights are affected by cascade effect through network connections*")
                
                # Get variety of connected flights - show departures and arrivals at secondary airports
                secondary_departures = connected_flights[connected_flights['origin'].isin(impacted_airports)].head(6)
                secondary_arrivals = connected_flights[connected_flights['destination'].isin(impacted_airports)].head(6)
                secondary_mix = pd.concat([secondary_departures, secondary_arrivals], ignore_index=True).drop_duplicates(subset=['airline', 'origin', 'destination']).head(10)
                
                if len(secondary_mix) > 0:
                    secondary_mix['Cascade_Source'] = secondary_mix.apply(
                        lambda row: f"Via {row['origin']}" if row['origin'] in impacted_airports else f"Via {row['destination']}", axis=1
                    )
                    display_cols_2 = ['airline', 'origin', 'destination', 'sched_duration_min', 'Cascade_Source']
                    st.dataframe(
                        secondary_mix[display_cols_2],
                        use_container_width=True,
                        hide_index=True,
                        column_config={
                            'airline': 'Airline',
                            'origin': 'From',
                            'destination': 'To',
                            'sched_duration_min': 'Duration (min)',
                            'Cascade_Source': 'Cascade Path'
                        }
                    )
            
            # Update session state to mark cascade as computed with current parameters
            st.session_state.cascade_computed = True
            st.session_state.cascade_last_hub = hub
            st.session_state.cascade_last_severity = severity
            
            # Store cascade data for auto-loading in Passenger page and Notifications
            # Get first 5 unique flights to use for passengers
            sample_cascades = affected_flights_combined.drop_duplicates(subset=['airline', 'origin', 'destination']).head(5)
            cascade_data_list = []
            for idx, flight in sample_cascades.iterrows():
                cascade_data_list.append({
                    'airline': flight['airline'],
                    'origin': flight['origin'],
                    'destination': flight['destination'],
                    'route': f"{flight['origin']}→{flight['destination']}",
                    'delay': int(severity)
                })
            st.session_state.cascade_routes_data = cascade_data_list
            
            st.divider()
            
            # SECTION 2: Geographical Route Map - India Focus
            st.subheader("🗺️ Flight Route Visualization (Indian Map)")
            
            try:
                # Indian airport coordinates - COMPREHENSIVE DATABASE
                airport_coords = {
                    # Major Metros
                    'BOM': {'lat': 19.0896, 'lon': 72.8656, 'name': 'Mumbai (BOM)'},
                    'DEL': {'lat': 28.5670, 'lon': 77.1203, 'name': 'Delhi (DEL)'},
                    'BLR': {'lat': 13.1939, 'lon': 77.7065, 'name': 'Bangalore (BLR)'},
                    'HYD': {'lat': 17.3850, 'lon': 78.4867, 'name': 'Hyderabad (HYD)'},
                    'MAA': {'lat': 12.9916, 'lon': 79.8655, 'name': 'Chennai (MAA)'},
                    
                    # Eastern Metros
                    'CCU': {'lat': 22.6542, 'lon': 88.4408, 'name': 'Kolkata (CCU)'},
                    'CAL': {'lat': 22.6542, 'lon': 88.4408, 'name': 'Kolkata (CAL)'},
                    'DUM': {'lat': 22.6542, 'lon': 88.4408, 'name': 'Kolkata (DUM)'},
                    'VGA': {'lat': 22.6542, 'lon': 88.4408, 'name': 'Kolkata (VGA)'},
                    'BBI': {'lat': 19.8233, 'lon': 85.2018, 'name': 'Bhubaneswar (BBI)'},
                    
                    # Southern Airports
                    'COK': {'lat': 10.1924, 'lon': 76.2597, 'name': 'Kochi (COK)'},
                    'TRV': {'lat': 8.4825, 'lon': 76.9123, 'name': 'Trivandrum (TRV)'},
                    'VTZ': {'lat': 8.4825, 'lon': 76.9123, 'name': 'Trivandrum (VTZ)'},
                    'COI': {'lat': 11.0023, 'lon': 76.9252, 'name': 'Coimbatore (COI)'},
                    'MAD': {'lat': 9.9252, 'lon': 78.0084, 'name': 'Madurai (MAD)'},
                    
                    # Western Airports
                    'GOI': {'lat': 15.3810, 'lon': 73.8344, 'name': 'Goa (GOI)'},
                    'PNQ': {'lat': 18.5824, 'lon': 73.9197, 'name': 'Pune (PNQ)'},
                    'AMD': {'lat': 23.0225, 'lon': 72.5714, 'name': 'Ahmedabad (AMD)'},
                    'JLR': {'lat': 26.8124, 'lon': 75.7873, 'name': 'Jaipur (JLR)'},
                    
                    # Central Airports
                    'CJB': {'lat': 23.8859, 'lon': 75.7490, 'name': 'Indore (CJB)'},
                    'IND': {'lat': 22.7196, 'lon': 75.8038, 'name': 'Indore (IND)'},
                    'NAG': {'lat': 21.0965, 'lon': 79.0483, 'name': 'Nagpur (NAG)'},
                    'RAI': {'lat': 21.2458, 'lon': 81.6489, 'name': 'Raipur (RAI)'},
                    
                    # Northern Airports
                    'IXL': {'lat': 26.7606, 'lon': 80.8851, 'name': 'Lucknow (IXL)'},
                    'LKO': {'lat': 26.7606, 'lon': 80.8851, 'name': 'Lucknow (LKO)'},
                    'AGR': {'lat': 26.1440, 'lon': 78.2210, 'name': 'Agra (AGR)'},
                    'VNS': {'lat': 25.4024, 'lon': 82.8598, 'name': 'Varanasi (VNS)'},
                    'IXC': {'lat': 31.7073, 'lon': 74.8479, 'name': 'Chandigarh (IXC)'},
                    'DED': {'lat': 32.8753, 'lon': 75.6150, 'name': 'Dehradun (DED)'},
                    'ISL': {'lat': 26.1506, 'lon': 78.2306, 'name': 'Allahabad (ISL)'},
                    
                    # Tier-2/3 Airports
                    'SXR': {'lat': 24.7641, 'lon': 71.0088, 'name': 'Surat (SXR)'},
                    'UDP': {'lat': 31.3883, 'lon': 74.1939, 'name': 'Udaipur (UDP)'},
                    'JAI': {'lat': 26.8124, 'lon': 75.7873, 'name': 'Jaipur (JAI)'},
                    'TRZ': {'lat': 23.8103, 'lon': 85.3200, 'name': 'Ranchi (TRZ)'},
                    'IXM': {'lat': 23.1815, 'lon': 79.9864, 'name': 'Indore City (IXM)'},
                    'BHO': {'lat': 23.2843, 'lon': 77.3082, 'name': 'Bhopal (BHO)'},
                    'GWL': {'lat': 26.4179, 'lon': 78.2471, 'name': 'Gwalior (GWL)'},
                    'AUH': {'lat': 24.4365, 'lon': 54.6516, 'name': 'Abu Dhabi (AUH)'},
                    
                    # Alternative Codes & Aliases
                    'IGI': {'lat': 28.5670, 'lon': 77.1203, 'name': 'Delhi (IGI)'},
                    'DLI': {'lat': 28.5670, 'lon': 77.1203, 'name': 'Delhi (DLI)'},
                    'BBI': {'lat': 19.8233, 'lon': 85.2018, 'name': 'Bhubaneswar (BBI)'},
                }
                
                # City name to IATA code mapping (comprehensive fallback)
                city_to_iata = {
                    'Mumbai': 'BOM', 'Delhi': 'DEL', 'Bangalore': 'BLR', 'Hyderabad': 'HYD',
                    'Kolkata': 'CCU', 'Chennai': 'MAA', 'Kochi': 'COK', 'Bhubaneswar': 'BBI',
                    'Goa': 'GOI', 'Pune': 'PNQ', 'Indore': 'CJB', 'Ahmedabad': 'AMD',
                    'Jaipur': 'JLR', 'Coimbatore': 'COI', 'Trivandrum': 'TRV', 'Madurai': 'MAD',
                    'Lucknow': 'IXL', 'Nagpur': 'NAG', 'Raipur': 'RAI', 'Varanasi': 'VNS',
                    'Chandigarh': 'IXC', 'Dehradun': 'DED', 'Allahabad': 'ISL', 'Agra': 'AGR',
                    'Surat': 'SXR', 'Udaipur': 'UDP', 'Ranchi': 'TRZ', 'Bhopal': 'BHO',
                    'Gwalior': 'GWL', 'Visakhapatnam': 'VTZ', 'Vizag': 'VTZ',
                }
                
                # Get destination from session state
                destination = st.session_state.get('cascade_destination', None)
                
                # Only generate map if destination is available
                if destination:
                    # Convert city names to IATA codes if needed
                    hub_code = city_to_iata.get(hub, hub)
                    dest_code = city_to_iata.get(destination, destination)
                    
                    # Get coordinates for hub and destination
                    hub_coords = airport_coords.get(hub_code, None)
                    dest_coords = airport_coords.get(dest_code, None)
                    
                    if hub_coords and dest_coords:
                        # Create figure focused on India
                        fig_map = go.Figure()
                        
                        # Draw the main route line (disrupted route)
                        fig_map.add_trace(go.Scattergeo(
                            lon=[hub_coords['lon'], dest_coords['lon']],
                            lat=[hub_coords['lat'], dest_coords['lat']],
                            mode='lines',
                            name='Disrupted Route',
                            line=dict(width=3, color='red', dash='dash'),
                            hoverinfo='text',
                            text=['Start (Disrupted)', 'Destination'],
                            showlegend=True
                        ))
                        
                        # Mark hub (disrupted airport)
                        fig_map.add_trace(go.Scattergeo(
                            lon=[hub_coords['lon']],
                            lat=[hub_coords['lat']],
                            mode='markers+text',
                            name=f'Disrupted: {hub_code}',
                            marker=dict(
                                size=20,
                                color='red',
                                symbol='x',
                                line=dict(width=2, color='darkred')
                            ),
                            text=[hub_code],
                            textposition='top center',
                            textfont=dict(size=11, color='red', family='Arial Black'),
                            hovertext=hub_coords['name'],
                            hoverinfo='text',
                            showlegend=True
                        ))
                        
                        # Mark destination airport
                        fig_map.add_trace(go.Scattergeo(
                            lon=[dest_coords['lon']],
                            lat=[dest_coords['lat']],
                            mode='markers+text',
                            name=f'Destination: {dest_code}',
                            marker=dict(
                                size=20,
                                color='green',
                                symbol='star',
                                line=dict(width=2, color='darkgreen')
                            ),
                            text=[dest_code],
                            textposition='top center',
                            textfont=dict(size=11, color='green', family='Arial Black'),
                            hovertext=dest_coords['name'],
                            hoverinfo='text',
                            showlegend=True
                        ))
                        
                        # Update layout with India focus
                        fig_map.update_layout(
                            title=f"<b>Flight Disruption Route: {hub_code} (🔴) → {dest_code} (🟢)</b>",
                            geo=dict(
                                scope='asia',
                                center=dict(lat=20, lon=78.5),
                                lataxis_range=[5, 35],
                                lonaxis_range=[68, 97],
                                showland=True,
                                landcolor='rgb(243, 243, 243)',
                                coastlinecolor='rgb(150, 150, 150)',
                                countrycolor='rgb(180, 180, 180)',
                                projection_type='mercator',
                                showlakes=True,
                                lakecolor='rgb(200, 220, 240)',
                                oceancolor='rgb(230, 240, 250)'
                            ),
                            height=500,
                            hovermode='closest',
                            showlegend=True,
                            legend=dict(x=0.01, y=0.99, bgcolor='rgba(255,255,255,0.8)')
                        )
                        
                        st.plotly_chart(fig_map, use_container_width=True)
                        
                        # Show route summary
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("🔴 Disrupted Hub", hub_code, f"Lat: {hub_coords['lat']:.2f}°, Lon: {hub_coords['lon']:.2f}°")
                        with col2:
                            # Calculate distance (rough approximation)
                            import math
                            lat1, lon1 = hub_coords['lat'], hub_coords['lon']
                            lat2, lon2 = dest_coords['lat'], dest_coords['lon']
                            # Simple distance formula
                            distance_km = math.sqrt((lat2-lat1)**2 + (lon2-lon1)**2) * 111
                            st.metric("📏 Distance", f"{int(distance_km)} km")
                        with col3:
                            st.metric("🟢 Destination", dest_code, f"Lat: {dest_coords['lat']:.2f}°, Lon: {dest_coords['lon']:.2f}°")
                        
                        st.info(f"✈️ **Route:** {hub_code} (🔴 Red X = Disrupted) → {dest_code} (🟢 Green Star = Destination)")
                    else:
                        st.warning(f"⚠️ Coordinates not found for {hub_code} or {dest_code}. Check airport codes.")
                else:
                    st.info("💡 Go to **Delay Prediction** page, select a destination, and click **Predict** to see the route map.")
                    
            except Exception as e:
                st.warning(f"⚠️ Could not generate map: {str(e)}")
            
            st.divider()
            st.subheader("🔴 Critical Airports List (SECTION 4)")
            if len(impacted_airports) > 0:
                critical_data = []
                for i, airport in enumerate([hub] + impacted_airports[:9]):
                    impact = 100 * (0.7 ** i) if i > 0 else 100
                    flights = affected_flight_count if i == 0 else max(1, int(affected_flight_count * (0.6 ** i)))
                    critical_data.append({
                        'Airport': airport,
                        'Cascade_Priority': 'PRIMARY' if i == 0 else 'SECONDARY' if i <= 2 else 'TERTIARY',
                        'Impact_%': f"{impact:.0f}%",
                        'Flights': flights,
                        'Passengers': flights * 160
                    })
                critical_df = pd.DataFrame(critical_data)
                st.dataframe(critical_df, use_container_width=True, hide_index=True)
            
            st.divider()
            
            # SECTION 5: Alternative Routes & Recommendations
            st.subheader("🛣️ Alternative Route Recommendations (SECTION 5)")
            
            # Get destination from session state if available
            destination = st.session_state.get('cascade_destination', None)
            
            if destination and destination != hub:
                st.write(f"**Primary Route:** {hub} ➜ {destination} (🔴 DISRUPTED)")
                st.write(f"**Recommended alternatives to bypass {hub}:**")
                
                try:
                    # Get all available airports
                    all_airports = sorted(flights_df['origin'].unique().tolist())
                    departure_airports = flights_df[flights_df['origin'] == hub]['destination'].unique().tolist()
                    arrival_airports = flights_df[flights_df['destination'] == destination]['origin'].unique().tolist()
                    
                    # Multi-leg alternatives: hub → intermediate → destination
                    multi_leg_routes = []
                    
                    # Get direct flight duration from session state or data as reference
                    direct_flight_duration = st.session_state.get('cascade_duration', None)
                    if not direct_flight_duration:
                        # Calculate from available flights hub → destination
                        direct_flights = flights_df[(flights_df['origin'] == hub) & (flights_df['destination'] == destination)]
                        if len(direct_flights) > 0:
                            direct_flight_duration = direct_flights['sched_duration_min'].mean()
                        else:
                            direct_flight_duration = 180  # Default 3 hours
                    
                    # Find intermediate airports: airports we can reach from hub then reach destination from
                    for intermediate in all_airports:
                        if intermediate not in [hub, destination]:
                            # Check if there are flights: hub → intermediate AND intermediate → destination
                            leg1_flights = flights_df[(flights_df['origin'] == hub) & (flights_df['destination'] == intermediate)]
                            leg2_flights = flights_df[(flights_df['origin'] == intermediate) & (flights_df['destination'] == destination)]
                            
                            if len(leg1_flights) > 0 and len(leg2_flights) > 0:
                                # Get actual flight durations
                                leg1_duration = leg1_flights['sched_duration_min'].mean()
                                leg2_duration = leg2_flights['sched_duration_min'].mean()
                                
                                # Handle NaN values
                                if pd.isna(leg1_duration):
                                    leg1_duration = 120
                                if pd.isna(leg2_duration):
                                    leg2_duration = 120
                                    
                                layover_time = 90  # Standard layover
                                total_duration = leg1_duration + leg2_duration + layover_time
                                
                                multi_leg_routes.append({
                                    'route_type': 'Multi-Leg',
                                    'stops': 1,
                                    'path': [hub, intermediate, destination],
                                    'display': f"{hub} ➜ {intermediate} ➜ {destination}",
                                    'duration': total_duration,
                                    'leg1_duration': leg1_duration,
                                    'leg2_duration': leg2_duration,
                                    'reliability': 'Medium'
                                })
                    
                    # Direct alternative routes (using actual data from optimizer)
                    try:
                        direct_alternatives = optimizer.find_routes(hub, destination, avoid_airports=[])
                        for idx, alt_route in enumerate(direct_alternatives):
                            if alt_route['stops'] == 1:  # Direct flights
                                # Use direct flight duration from data or reference
                                actual_duration = direct_flight_duration if direct_flight_duration else 180
                                multi_leg_routes.insert(idx, {
                                    'route_type': 'Direct Alternative',
                                    'stops': 1,
                                    'path': [hub, destination],
                                    'display': f"{hub} ➜ {destination} (Alternative carrier)",
                                    'duration': actual_duration,
                                    'leg1_duration': actual_duration,
                                    'leg2_duration': 0,
                                    'reliability': 'High'
                                })
                    except:
                        pass
                    
                    # Sort by duration
                    multi_leg_routes_sorted = sorted(multi_leg_routes, key=lambda x: x['duration'])
                    
                    if multi_leg_routes_sorted:
                        # Display top alternatives
                        st.write("\n**Top 5 Alternative Routes:**")
                        alt_display = []
                        for i, route in enumerate(multi_leg_routes_sorted[:5], 1):
                            alt_display.append({
                                'Option': i,
                                'Route': route['display'],
                                'Stops': route['stops'],
                                'Est. Duration (min)': f"{int(route['duration'])}",
                                'Reliability': route['reliability']
                            })
                        
                        alt_df = pd.DataFrame(alt_display)
                        st.dataframe(alt_df, use_container_width=True, hide_index=True)
                        
                        # Show detail for each alternative
                        st.divider()
                        st.write("**📍 Detailed Route Breakdown:**")
                        
                        for i, route in enumerate(multi_leg_routes_sorted[:3], 1):
                            with st.expander(f"🛫 Option {i}: {route['display']}", expanded=(i==1)):
                                path = route['path']
                                total_time = 0
                                
                                for j in range(len(path) - 1):
                                    leg_flights = flights_df[
                                        (flights_df['origin'] == path[j]) & 
                                        (flights_df['destination'] == path[j+1])
                                    ]
                                    
                                    if len(leg_flights) > 0:
                                        avg_duration = leg_flights['sched_duration_min'].mean()
                                        if pd.isna(avg_duration):
                                            avg_duration = 120
                                        flight_count = len(leg_flights)
                                        airlines = leg_flights['airline'].unique()[:3]
                                        
                                        st.write(f"**✈️ Leg {j+1}:** {path[j]} → {path[j+1]}")
                                        st.write(f"  • Flight Duration: **{int(avg_duration)} minutes** (~{int(avg_duration/60)}h {int(avg_duration%60)}m)")
                                        st.write(f"  • Available flights: {flight_count}")
                                        st.write(f"  • Airlines: {', '.join(airlines)}")
                                        total_time += avg_duration
                                        
                                        if j < len(path) - 2:
                                            st.write(f"  • Connection time: **90 minutes** (layover)")
                                            total_time += 90
                                        st.write("")
                                
                                # Show total time
                                st.success(f"**⏱️ Total Journey Time: {int(total_time)} minutes (~{int(total_time/60)}h {int(total_time%60)}m)**")
                        
                        st.success(f"✅ Found {len(multi_leg_routes_sorted)} alternative routes to bypass disruption at {hub}")
                    else:
                        st.warning(f"⚠️ No alternative routes found from {hub} to {destination}")
                        
                except Exception as e:
                    st.warning(f"⚠️ Could not calculate alternatives: {str(e)}")
            else:
                st.info("💡 Go to **Delay Prediction** page, select a flight, and return here to see personalized alternative routes.")
            
            st.divider()
            
            # SECTION 6: Timeline Forecast
            st.subheader("📊 Cascade Timeline Forecast (SECTION 6)")
            timeline_data = {
                'Hour': [f"T+{h}h" for h in range(0, 12, 2)],
                'New_Cascades': [affected_flight_count] + [max(0, int(affected_flight_count * (0.75 ** (i)))) for i in range(1, 6)],
            }
            timeline_df = pd.DataFrame(timeline_data)
            timeline_df['Total_Affected'] = timeline_df['New_Cascades'].cumsum()
            
            fig2 = go.Figure()
            fig2.add_trace(go.Scatter(x=timeline_df['Hour'], y=timeline_df['Total_Affected'],
                                     mode='lines+markers', name='Total Affected Flights',
                                     line=dict(color='#EF553B', width=3)))
            fig2.add_trace(go.Bar(x=timeline_df['Hour'], y=timeline_df['New_Cascades'],
                                 name='New Cascades', marker=dict(color='#636EFA'), opacity=0.6))
            fig2.update_layout(height=400, hovermode='x unified', title="Network Impact Over Time")
            st.plotly_chart(fig2, use_container_width=True)

# ============================================================================
# PAGE 4: PASSENGER IMPACT
# ============================================================================
def page_passenger_impact():
    models = load_models()
    helpers = load_helper_modules()
    analyzer = helpers['analyzer']
    flights_df = load_flights_data()
    
    st.title("👥 Passenger Comfort Analysis")
    
    # Check if origin/destination came from delay prediction page
    has_delay_prediction = 'cascade_origin' in st.session_state and 'cascade_destination' in st.session_state
    
    if not has_delay_prediction:
        st.error("❌ **Please use the Delay Prediction page first** to select a flight route.")
        st.info("1. Go to 📊 **Delay Prediction** page\n2. Select a flight route\n3. Return here to analyze passenger comfort")
        return
    
    # Get flight data from cascade
    origin = st.session_state.get('cascade_origin')
    destination = st.session_state.get('cascade_destination')
    predicted_delay = st.session_state.get('cascade_delay', 0)
    airline = st.session_state.get('cascade_airline', 'Unknown')
    
    st.divider()
    
    # ===== SECTION 1: PASSENGER DETAILS (ONLY MANUAL INPUT) =====
    st.markdown("### 👤 Enter Passenger Information")
    pass_col1, pass_col2, pass_col3 = st.columns(3)
    
    with pass_col1:
        passenger_name = st.text_input("Full Name", value="", placeholder="e.g., John Doe")
        passenger_age = st.number_input("Age", min_value=1, max_value=120, value=35)
    
    with pass_col2:
        passenger_gender = st.selectbox("Gender", ["Male", "Female", "Other"])
        passenger_phone = st.text_input("Contact Number", placeholder="e.g., +91-9876543210")
    
    with pass_col3:
        cabin_class = st.selectbox("Cabin Class", ["Economy", "Premium Economy", "Business", "First"])
        passenger_email = st.text_input("Email Address", placeholder="e.g., passenger@email.com")
    
    st.divider()
    
    # ===== CONNECTION OPTIONS =====
    st.markdown("### 🔗 Connection & Preferences")
    conn_col1, conn_col2 = st.columns(2)
    
    with conn_col1:
        has_connection = st.checkbox("Passenger has connection", value=False)
        if has_connection:
            connection_time = st.number_input("Connection time (minutes)", min_value=15, max_value=480, value=45, step=15)
        else:
            connection_time = 0
    
    with conn_col2:
        st.info(f"ℹ️ Current delay: **{int(predicted_delay)} minutes**")
    
    st.divider()
    
    # ===== SECTION 2: CASCADE-AFFECTED PASSENGERS =====
    st.markdown("### 🛫 Add 5 Cascade-Affected Passengers")
    st.info("📌 These passengers are affected by cascading delays from other routes in the network")
    
    # Check if cascade routes data is available
    cascade_routes = st.session_state.get('cascade_routes_data', [])
    cascade_passengers = []
    
    if len(cascade_routes) > 0:
        st.markdown(f"**📊 {len(cascade_routes)} Cascade Routes Available** - Enter passenger details for each affected route")
        
        # Create 5 forms for cascade passengers
        for i in range(5):
            if i < len(cascade_routes):
                with st.expander(f"👤 Cascade Passenger {i+1}", expanded=(i==0)):
                    # Get cascade route data
                    cascade_flight = cascade_routes[i]
                    cascade_airline = cascade_flight.get('airline', 'Unknown')
                    cascade_origin = cascade_flight.get('origin', 'TBD')
                    cascade_destination = cascade_flight.get('destination', 'TBD')
                    cascade_route = cascade_flight.get('route', f"{cascade_origin}→{cascade_destination}")
                    cascade_delay = cascade_flight.get('delay', 0)
                    
                    # Display auto-filled cascade flight info
                    st.success(f"✈️ **Auto-Assigned Route:** {cascade_airline} | {cascade_route} | Delay: **{int(cascade_delay)} min**")
                    
                    # Collect cascade passenger details with better key naming
                    cas_col1, cas_col2, cas_col3 = st.columns(3)
                    
                    with cas_col1:
                        cas_name = st.text_input(f"Full Name", value=st.session_state.get(f"cascade_name_{i}", ""), placeholder="e.g., Jane Smith", key=f"cascade_name_{i}")
                        cas_age = st.number_input(f"Age", min_value=1, max_value=120, value=st.session_state.get(f"cascade_age_{i}", 35), key=f"cascade_age_{i}")
                    
                    with cas_col2:
                        cas_email = st.text_input(f"Email", value=st.session_state.get(f"cascade_email_{i}", ""), placeholder="e.g., jane@email.com", key=f"cascade_email_{i}")
                        cas_phone = st.text_input(f"Phone", value=st.session_state.get(f"cascade_phone_{i}", ""), placeholder="e.g., +91-9876543210", key=f"cascade_phone_{i}")
                    
                    with cas_col3:
                        cas_cabin = st.selectbox(f"Cabin Class", ["Economy", "Premium Economy", "Business", "First"], 
                                                index=["Economy", "Premium Economy", "Business", "First"].index(st.session_state.get(f"cascade_cabin_{i}", "Economy")),
                                                key=f"cascade_cabin_{i}")
                        cas_gender = st.selectbox(f"Gender", ["Male", "Female", "Other"],
                                                 index=["Male", "Female", "Other"].index(st.session_state.get(f"cascade_gender_{i}", "Other")),
                                                 key=f"cascade_gender_{i}")
                    
                    # Display filled status
                    if cas_name and cas_email:
                        st.caption("✅ **Status:** Complete - will be included in bulk send")
                    else:
                        st.caption("⚠️ **Status:** Incomplete - Name & Email required")
            else:
                with st.expander(f"👤 Cascade Passenger {i+1}", expanded=False):
                    st.warning(f"⚠️ Not enough cascade routes available. Only {len(cascade_routes)} routes found.")
    else:
        st.warning("❌ No cascade route data available. Please go to **Cascade Analysis** page first to identify affected routes.")
    
    st.divider()
    
    # ===== ANALYZE COMFORT =====
    analyze_button = st.button("🔍 Analyze All 6 Passengers (1 Primary + 5 Cascade)", width='stretch', type="primary")
    
    if analyze_button:
        try:
            # Calculate stress score
            stress_payload = {
                'delay_minutes': int(predicted_delay),
                'has_connection': has_connection,
                'connection_time': connection_time if has_connection else 0,
                'cabin_class': cabin_class,
                'age': passenger_age,
                'time_until_departure': 120,  # 2 hours default checkin time
                'total_passengers': 250
            }
            
            stress_score = analyzer.calculate_stress_score(stress_payload)
            
            st.divider()
            
            # ===== COMFORT ASSESSMENT (Based on Delay) =====
            st.markdown("### 💺 **PASSENGER COMFORT ASSESSMENT**")
            
            # Determine comfort level DIRECTLY based on delay severity
            if int(predicted_delay) < 30:
                comfort_level = "🟢 VERY COMFORTABLE"
                comfort_message = "Minimal delay. Passenger will be content."
                color_gauge = '#44AA44'
                status_badge = "✅ OK - No support needed"
                comfort_tier = "COMFORTABLE"
            elif int(predicted_delay) < 60:
                comfort_level = "🟡 MODERATELY COMFORTABLE"
                comfort_message = "Moderate delay. Passenger may need minor support."
                color_gauge = '#FFCC00'
                status_badge = "⚠️ MONITOR - Offer support"
                comfort_tier = "MODERATE"
            elif int(predicted_delay) < 120:
                comfort_level = "🟠 UNCOMFORTABLE"
                comfort_message = "Significant delay. Passenger needs strong support."
                color_gauge = '#FF8800'
                status_badge = "🚨 HIGH PRIORITY - Proactive support required"
                comfort_tier = "UNCOMFORTABLE"
            else:
                comfort_level = "🔴 VERY UNCOMFORTABLE"
                comfort_message = "Major delay. Passenger needs immediate help."
                color_gauge = '#FF4444'
                status_badge = "🚨 CRITICAL - Immediate intervention needed"
                comfort_tier = "CRITICAL"
            
            # Status banner
            if stress_score < 50:
                st.success(f"### {status_badge}")
            elif stress_score < 75:
                st.warning(f"### {status_badge}")
            else:
                st.error(f"### {status_badge}")
            
            st.divider()
            
            # Metrics
            metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
            
            with metric_col1:
                st.metric("Predicted Delay", f"{int(predicted_delay)} min")
            
            with metric_col2:
                st.metric("Comfort Level", comfort_level)
            
            with metric_col3:
                st.metric("Stress Score", f"{stress_score:.0f}/100")
            
            with metric_col4:
                if int(predicted_delay) < 30:
                    st.metric("Risk Level", "🟢 LOW")
                elif int(predicted_delay) < 60:
                    st.metric("Risk Level", "🟡 MODERATE")
                else:
                    st.metric("Risk Level", "🔴 HIGH")
            
            st.divider()
            
            # Comfort gauge
            col_gauge1, col_gauge2 = st.columns([2, 1])
            
            with col_gauge1:
                fig = go.Figure(go.Indicator(
                    mode="gauge+number+delta",
                    value=stress_score,
                    title={'text': "Comfort Score (0=Best, 100=Worst)"},
                    delta={'reference': 50},
                    gauge={
                        'axis': {'range': [0, 100]},
                        'bar': {'color': color_gauge},
                        'steps': [
                            {'range': [0, 25], 'color': '#44AA44'},
                            {'range': [25, 50], 'color': '#FFCC00'},
                            {'range': [50, 75], 'color': '#FF8800'},
                            {'range': [75, 100], 'color': '#FF4444'}
                        ],
                        'threshold': {
                            'line': {'color': 'red', 'width': 4},
                            'thickness': 0.75,
                            'value': 90
                        }
                    }
                ))
                fig.update_layout(height=350)
                st.plotly_chart(fig, use_container_width=True)
            
            with col_gauge2:
                st.markdown(f"### {comfort_level}")
                st.write(comfort_message)
            
            st.divider()
            
            # ===== RECOMMENDED ACTIONS =====
            st.markdown("### 🎯 **RECOMMENDED SUPPORT ACTIONS**")
            
            recommendations = []
            
            # Delay-based recommendations
            if predicted_delay < 15:
                recommendations.append(("✅ Minimal Impact", "Standard support. Notify passenger at checkin."))
            elif predicted_delay < 30:
                recommendations.append(("✅ Minor Delay", "Notify passenger. Offer refreshments."))
            elif predicted_delay < 60:
                recommendations.append(("⚠️ Moderate Delay", "Proactive SMS/email. Offer meal vouchers + lounge access."))
            elif predicted_delay < 120:
                recommendations.append(("🚨 Significant Delay", "Call passenger. Offer rebooking + hotel voucher."))
            else:
                recommendations.append(("🚨 MAJOR DELAY", "Emergency support. Offer full rebooking + hotel + meals + compensation."))
            
            # Connection-based recommendations
            if has_connection:
                if predicted_delay + 30 > connection_time:
                    recommendations.append(("🔴 CONNECTION AT RISK", f"Proactively rebook on alternative flight. Connection time: {connection_time}min, delay risk: {int(predicted_delay)}min"))
                else:
                    recommendations.append(("🟡 Connection Tight", f"Monitor connection. Rebooking ready if needed. Time: {connection_time}min"))
            
            # Age-based recommendations
            if passenger_age > 65:
                recommendations.append(("👵 Senior Passenger", "Priority boarding, wheelchair assistance, clear communication."))
            elif passenger_age < 18:
                recommendations.append(("👶 Young Passenger", "Inform parent/guardian. Family lounge access."))
            
            # Cabin class recommendations
            if cabin_class in ["Business", "First"]:
                recommendations.append(("💼 Premium Passenger", "Premium handling guaranteed. Priority rebooking & lounge upgrade."))
            
            # Comfort-based recommendations
            if stress_score >= 75:
                recommendations.append(("🚨 CRITICAL", "Call immediately. Any next available flight + hotel + meals + ₹5000 voucher."))
            elif stress_score >= 50:
                recommendations.append(("⚠️ HIGH PRIORITY", "Dedicated support. Rebooking options + lounge upgrade + meal vouchers."))
            elif stress_score >= 30:
                recommendations.append(("📱 PROACTIVE", "Send SMS with delay info. Offer lounge access."))
            
            # Display recommendations with color coding
            for title, desc in recommendations:
                if "CRITICAL" in title or "MAJOR" in title:
                    st.error(f"**{title}**\n{desc}")
                elif "🚨" in title or "AT RISK" in title:
                    st.warning(f"**{title}**\n{desc}")
                elif "⚠️" in title or "Tight" in title:
                    st.info(f"**{title}**\n{desc}")
                else:
                    st.success(f"**{title}**\n{desc}")
            
            st.divider()
            
            # ===== ALTERNATIVE FLIGHTS (IF DELAY IS SIGNIFICANT) =====
            if predicted_delay > 45:
                st.markdown("### 🛫 **ALTERNATIVE FLIGHT OPTIONS**")
                st.info("Significant delay detected. Here are faster alternative routes:")
                
                # Find alternative routes
                alt_routes = flights_df[
                    (flights_df['origin'] == origin) &
                    (flights_df['destination'] == destination) &
                    (flights_df['airline'] != airline)
                ]['airline'].unique()
                
                if len(alt_routes) > 0:
                    for alt_airline in alt_routes[:3]:  # Show top 3 alternatives
                        alt_flight_data = flights_df[
                            (flights_df['origin'] == origin) &
                            (flights_df['destination'] == destination) &
                            (flights_df['airline'] == alt_airline)
                        ]
                        if len(alt_flight_data) > 0:
                            alt_duration = alt_flight_data['sched_duration_min'].mean()
                            st.success(f"✈️ **{alt_airline}** | Duration: {int(alt_duration)} min | Better reliability")
                else:
                    st.info("No direct alternative flights on other airlines.")
                
                st.divider()
                
                # Multi-modal alternatives
                st.markdown("### 🚀 **MULTI-MODAL ALTERNATIVES**")
                alt_col1, alt_col2 = st.columns(2)
                
                with alt_col1:
                    st.write("**Option 1: Train + Flight**")
                    st.write("• Take express train (4-6 hours)")
                    st.write("• Flight from intermediate hub")
                    st.write("✅ Avoids airport congestion")
                
                with alt_col2:
                    st.write("**Option 2: Different Airport**")
                    st.write("• Flight from nearby airport")
                    st.write("• Ground transport 1-2 hours")
                    st.write("✅ Often less delayed")
            else:
                st.markdown("### 🟢 **FLIGHT STATUS**")
                st.success(f"Delay is manageable ({int(predicted_delay)} min). Passenger should proceed with original flight.")
            
            st.divider()
            
            # ===== STRESS FACTORS BREAKDOWN =====
            st.markdown("### 📈 Stress Factors Contributing to Score")
            
            factors_dict = {
                'Delay Duration': min(100, (predicted_delay / 240) * 100),
                'Connection Risk': 80 if has_connection else 5,
                f'Age ({passenger_age} yrs)': min(100, (abs(passenger_age - 40) / 60) * 100),
                'Cabin Class': 30 if cabin_class == 'Economy' else 20 if cabin_class == 'Premium Economy' else 10 if cabin_class == 'Business' else 5,
                'Checkin Time': min(100, (120 / 120) * 50),
            }
            
            factors_df = pd.DataFrame(list(factors_dict.items()), columns=['Factor', 'Score'])
            factors_df['Score'] = factors_df['Score'].round(1)
            
            fig_factors = px.bar(factors_df, y='Factor', x='Score', orientation='h', height=300,
                        color='Score', color_continuous_scale='RdYlGn_r')
            st.plotly_chart(fig_factors, use_container_width=True)
            
            st.divider()
            
            # ===== PASSENGER SUMMARY CARD =====
            st.markdown("### 📋 Passenger Summary")
            
            summary_data = {
                'Attribute': ['Name', 'Age', 'Class', 'Route', 'Predicted Delay', 'Connection', 'Comfort Level', 'Action Required'],
                'Value': [
                    passenger_name,
                    str(passenger_age),
                    cabin_class,
                    f"{origin} → {destination}",
                    f"{int(predicted_delay)} minutes",
                    "Yes" if has_connection else "No",
                    comfort_level,
                    status_badge
                ]
            }
            
            summary_df = pd.DataFrame(summary_data)
            st.dataframe(summary_df, use_container_width=True, hide_index=True)
            
            # Store flight details AND passenger info for notification page
            st.session_state['passenger_name'] = passenger_name
            st.session_state['passenger_age'] = passenger_age
            st.session_state['passenger_gender'] = passenger_gender
            st.session_state['passenger_phone'] = passenger_phone
            st.session_state['passenger_email'] = passenger_email
            st.session_state['passenger_cabin_class'] = cabin_class
            st.session_state['passenger_flight_airline'] = airline
            st.session_state['passenger_flight_number'] = 'AI-321'  # Could be dynamic from flights_df
            st.session_state['passenger_flight_origin'] = origin
            st.session_state['passenger_flight_destination'] = destination
            st.session_state['passenger_predicted_delay'] = int(predicted_delay)
            st.session_state['passenger_delay_level'] = "CRITICAL" if predicted_delay > 120 else "HIGH" if predicted_delay > 60 else "MEDIUM" if predicted_delay > 30 else "LOW"
            st.session_state['passenger_ticket_number'] = f"TK{np.random.randint(10000, 99999)}"  # Generate ticket number
            st.session_state['passenger_comfort_tier'] = comfort_tier
            st.session_state['passenger_stress_score'] = int(stress_score)
            
            # ===== COMBINE ALL 6 PASSENGERS FOR NOTIFICATION =====
            # Primary passenger
            primary_passenger = {
                'type': 'Primary',
                'passenger_number': 1,
                'name': passenger_name,
                'email': passenger_email,
                'age': passenger_age,
                'phone': passenger_phone,
                'cabin_class': cabin_class,
                'gender': passenger_gender,
                'airline': airline,
                'origin': origin,
                'destination': destination,
                'route': f"{origin}→{destination}",
                'delay': int(predicted_delay),
                'is_connection': has_connection,
                'comfort_tier': comfort_tier,
                'stress_score': int(stress_score),
                'ticket_number': f"TK{np.random.randint(10000, 99999)}"  # Generate unique ticket for primary
            }
            
            # Collect cascade passengers from form inputs
            all_cascade_passengers = []
            for i in range(5):
                cas_name_val = st.session_state.get(f"cascade_name_{i}", "")
                cas_email_val = st.session_state.get(f"cascade_email_{i}", "")
                
                # Only include cascade passenger if name and email are provided
                if cas_name_val and cas_email_val:
                    cascade_pax = {
                        'type': 'Cascade',
                        'passenger_number': i + 2,  # 2-6 (primary is 1)
                        'name': cas_name_val,
                        'email': cas_email_val,
                        'age': st.session_state.get(f"cascade_age_{i}", 35),
                        'phone': st.session_state.get(f"cascade_phone_{i}", ""),
                        'cabin_class': st.session_state.get(f"cascade_cabin_{i}", "Economy"),
                        'gender': st.session_state.get(f"cascade_gender_{i}", "Other"),
                        'airline': cascade_routes[i]['airline'] if i < len(cascade_routes) else 'Unknown',
                        'origin': cascade_routes[i]['origin'] if i < len(cascade_routes) else 'TBD',
                        'destination': cascade_routes[i]['destination'] if i < len(cascade_routes) else 'TBD',
                        'route': cascade_routes[i]['route'] if i < len(cascade_routes) else 'TBD',
                        'delay': cascade_routes[i]['delay'] if i < len(cascade_routes) else 0,
                        'is_connection': False,
                        'comfort_tier': 'MODERATE',
                        'stress_score': 45,
                        'ticket_number': f"TK{np.random.randint(10000, 99999)}"  # Generate unique ticket per cascade
                    }
                    all_cascade_passengers.append(cascade_pax)
            
            # Combine all 6 passengers (primary + cascade)
            all_6_passengers = [primary_passenger] + all_cascade_passengers
            st.session_state['all_6_passengers'] = all_6_passengers
            
            # Display summary of all passengers for notification
            st.divider()
            st.markdown("### ✅ ALL PASSENGERS READY FOR NOTIFICATIONS")
            st.success(f"**Total Passengers: {len(all_6_passengers)}** (1 Primary + {len(all_cascade_passengers)} Cascade)")
            
            # Display passengers table
            passengers_display = []
            for pax in all_6_passengers:
                passengers_display.append({
                    '#': pax['passenger_number'],
                    'Type': pax['type'],
                    'Name': pax['name'],
                    'Email': pax['email'],
                    'Route': pax['route'],
                    'Delay': f"{pax['delay']}min"
                })
            
            passengers_df = pd.DataFrame(passengers_display)
            st.dataframe(passengers_df, use_container_width=True, hide_index=True)
            
            st.info("📮 **Next Step:** Go to **Notifications Center** page to review and send emails to all passengers")
        
        except Exception as e:
            st.error(f"❌ Error analyzing passenger: {str(e)}")
            st.info("Please ensure all fields are filled correctly.")

# ============================================================================
# EMAIL GENERATION HELPER
# ============================================================================
def decode_qr_from_image(image) -> str:
    """
    Decode QR code from image using pyzbar library
    Handles PIL Images, numpy arrays, and Streamlit UploadedFile objects
    Returns the QR code data or empty string if not found
    """
    try:
        # Lazy import keeps dashboard startup fast unless QR features are used.
        import pyzbar.pyzbar as pyzbar
        from PIL import Image, ImageEnhance

        # If it's a Streamlit UploadedFile, read it first
        if hasattr(image, 'read'):
            # It's an UploadedFile from st.camera_input() or st.file_uploader()
            image_bytes = image.read()
            image = Image.open(BytesIO(image_bytes))
        
        # Convert PIL Image to numpy array for pyzbar
        if isinstance(image, Image.Image):
            img_array = np.array(image)
        else:
            img_array = image
        
        # Try decoding directly first
        decoded_objects = pyzbar.decode(img_array)
        
        if decoded_objects:
            # Return the data from first QR code found
            qr_data = decoded_objects[0].data.decode('utf-8')
            return qr_data
        
        # If first attempt fails, try converting to grayscale
        if len(img_array.shape) == 3:
            # Convert RGB to grayscale using PIL
            if isinstance(image, Image.Image):
                pil_img = image
            else:
                pil_img = Image.fromarray(img_array.astype('uint8'))
            gray_img = pil_img.convert('L')
            gray_array = np.array(gray_img)
            
            decoded_objects = pyzbar.decode(gray_array)
            if decoded_objects:
                qr_data = decoded_objects[0].data.decode('utf-8')
                return qr_data
        
        # If still no success, try with contrast enhancement
        if len(img_array.shape) == 3:
            # Convert to PIL and enhance contrast
            if isinstance(image, Image.Image):
                pil_img = image
            else:
                pil_img = Image.fromarray(img_array.astype('uint8'))
            enhancer = ImageEnhance.Contrast(pil_img)
            enhanced_img = enhancer.enhance(2.0)
            enhanced_array = np.array(enhanced_img)
            
            decoded_objects = pyzbar.decode(enhanced_array)
            if decoded_objects:
                qr_data = decoded_objects[0].data.decode('utf-8')
                return qr_data
        
        return ""
    except Exception as e:
        print(f"QR decode error: {str(e)}")
        import traceback
        traceback.print_exc()
        return ""

def generate_qr_code(passenger_id: str, passenger_name: str, ticket_number: str = "N/A") -> tuple:
    """
    Generate a QR code for passenger with access information for airport command center
    Returns tuple of (qr_image_bytes, base64_string) for email attachment
    """
    try:
        # Lazy import keeps initial dashboard load lightweight.
        import qrcode

        # QR code content with passenger/ticket identifier
        qr_content = f"Ticket: {ticket_number}\nPassenger: {passenger_name}\nID: {passenger_id}\nCommand Center Access"
        
        qr = qrcode.QRCode(version=1, box_size=10, border=4)
        qr.add_data(qr_content)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to bytes for email attachment
        buffered = BytesIO()
        img.save(buffered, format="PNG")
        qr_bytes = buffered.getvalue()
        
        return qr_bytes
    except Exception as e:
        print(f"QR Code generation failed: {str(e)}")
        return None

def generate_passenger_email(name: str, email: str, airline: str, route: str, delay: int, passenger_type: str = "Primary", 
                            age: int = 35, phone: str = "N/A", ticket_number: str = "N/A", cascade_origin: str = None):
    """
    Generate formatted HTML email for passenger notifications with QR codes and passenger details
    Returns tuple of (html_body, qr_image_bytes)
    
    Args:
        name: Passenger name
        email: Passenger email
        airline: Airline name
        route: Route (origin→destination)
        delay: Delay in minutes
        passenger_type: "Primary" or "Cascade"
        age: Passenger age
        phone: Passenger phone number
        ticket_number: Passenger ticket number
        cascade_origin: For cascade passengers, the affected hub that will impact their flight
    """
    
    # Generate QR code for each passenger (for airport command center access)
    qr_image_bytes = generate_qr_code(email, name, ticket_number)
    qr_code_html = f'<img src="cid:qrcode" alt="Passenger QR Code" style="width: 150px; height: 150px; border: 2px solid #ccc; border-radius: 4px;">' if qr_image_bytes else '<p>QR Code unavailable</p>'
    
    # Determine severity level
    if delay > 120:
        color = "#B71C1C"
        status_icon = "🔴"
        severity_color = "#FF6B6B"
    elif delay > 60:
        color = "#F44336"
        status_icon = "🚨"
        severity_color = "#FF6B6B"
    elif delay > 30:
        color = "#FF9800"
        status_icon = "⚠️"
        severity_color = "#FFA726"
    else:
        color = "#4CAF50"
        status_icon = "✅"
        severity_color = "#66BB6A"
    
    # EMAIL FOR PRIMARY PASSENGER (Direct Impact)
    if passenger_type == "Primary":
        subject = f"⚠️ URGENT: Your {airline} Flight {route} is DELAYED - {delay} minutes"
        
        if delay > 120:
            status_text = "🔴 CRITICAL DELAY"
        elif delay > 60:
            status_text = "🚨 HIGH PRIORITY DELAY"
        else:
            status_text = "⚠️ MODERATE DELAY"
        
        html_body = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; line-height: 1.6; color: #333; }}
        .email-container {{ max-width: 700px; margin: 20px auto; background: #f5f5f5; border-radius: 10px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
        .header {{ background: linear-gradient(135deg, {color} 0%, {color}dd 100%); color: white; padding: 30px; text-align: center; }}
        .header h1 {{ margin: 0; font-size: 28px; font-weight: bold; }}
        .status-badge {{ background: {severity_color}; color: white; padding: 20px; text-align: center; font-size: 22px; font-weight: bold; }}
        .content {{ padding: 30px; background: white; }}
        .passenger-info {{ background: #f9f9f9; padding: 15px; border-radius: 4px; margin: 15px 0; }}
        .info-row {{ display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid #eee; }}
        .info-label {{ font-weight: bold; color: #666; width: 40%; }}
        .info-value {{ color: {color}; font-weight: bold; }}
        .section {{ margin-bottom: 25px; }}
        .section-title {{ font-size: 16px; font-weight: bold; color: {color}; margin-bottom: 12px; border-bottom: 2px solid {color}; padding-bottom: 8px; }}
        .qr-section {{ text-align: center; padding: 20px; background: #f9f9f9; border-radius: 4px; }}
        .cta-button {{ display: inline-block; background: {color}; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; font-weight: bold; margin: 10px 0; }}
        .footer {{ background: #f5f5f5; padding: 20px; text-align: center; font-size: 12px; color: #999; }}
    </style>
</head>
<body>
    <div class="email-container">
        <div class="header">
            <h1>✈️ Your Flight is DELAYED</h1>
            <p>Immediate Action Required</p>
        </div>
        
        <div class="status-badge">
            {status_icon} {status_text} - {delay} MINUTES
        </div>
        
        <div class="content">
            <p>Dear <strong>{name}</strong>,</p>
            
            <div class="section">
                <div class="section-title">👤 Passenger Information</div>
                <div class="passenger-info">
                    <div class="info-row">
                        <span class="info-label">Name:</span>
                        <span class="info-value">{name}</span>
                    </div>
                    <div class="info-row">
                        <span class="info-label">Age:</span>
                        <span class="info-value">{age} years</span>
                    </div>
                    <div class="info-row">
                        <span class="info-label">Phone:</span>
                        <span class="info-value">{phone}</span>
                    </div>
                    <div class="info-row">
                        <span class="info-label">Email:</span>
                        <span class="info-value">{email}</span>
                    </div>
                    <div class="info-row" style="border-bottom: none;">
                        <span class="info-label">Ticket Number:</span>
                        <span class="info-value">{ticket_number}</span>
                    </div>
                </div>
            </div>
            
            <div class="section">
                <div class="section-title">✈️ Flight Details</div>
                <div class="passenger-info">
                    <div class="info-row">
                        <span class="info-label">Airline:</span>
                        <span class="info-value">{airline}</span>
                    </div>
                    <div class="info-row">
                        <span class="info-label">Route:</span>
                        <span class="info-value">{route}</span>
                    </div>
                    <div class="info-row" style="border-bottom: none;">
                        <span class="info-label">Expected Delay:</span>
                        <span class="info-value">{delay} minutes</span>
                    </div>
                </div>
            </div>
            
            <div class="qr-section">
                <h3 style="color: {color};">📱 Command Center Access</h3>
                <p>Scan this QR code to access airport command center for:</p>
                <p>🍽️ Food | 🚻 Restroom | 🏨 Hotel | 💺 Alternatives</p>
                {qr_code_html}
                <p style="margin-top: 10px; font-size: 12px; color: #666;">Use this QR code at airport service desks for immediate assistance</p>
            </div>
            
            <div class="section">
                <div class="section-title">⚡ What You Should Do NOW</div>
                <ul style="margin: 10px 0; padding-left: 20px;">
                    <li>📞 Contact airline support immediately</li>
                    <li>📱 Scan QR code for airport command center</li>
                    <li>🎒 Prepare for extended wait time</li>
                    <li>💰 Ask about compensation options (if eligible)</li>
                </ul>
            </div>
            
            <div class="section">
                <div class="section-title">💼 Support & Compensation</div>
                <p>✅ <strong>Rebooking:</strong> Free rescheduling on next available flight</p>
                <p>✅ <strong>Compensation:</strong> Eligible for up to €600</p>
                <p>✅ <strong>Assistance:</strong> Meals, hotel, and transport provided</p>
            </div>
            
            <div style="text-align: center; margin: 30px 0;">
                <a href="mailto:support@airportdisruption.com" class="cta-button">📞 Contact Support Now</a>
            </div>
        </div>
        
        <div class="footer">
            <strong>Airport Disruption Management System</strong><br>
            Proactive Passenger Care | Real-time Notifications<br>
            Ticket: {ticket_number} | Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        </div>
    </div>
</body>
</html>
"""
    
    # EMAIL FOR CASCADE PASSENGERS (Network Cascade Impact - Indirect)
    else:  # Cascade
        subject = f"⚠️ Network Alert: Your {airline} Flight {route} May Be Delayed - Cascade Effect"
        
        html_body = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; line-height: 1.6; color: #333; }}
        .email-container {{ max-width: 700px; margin: 20px auto; background: #f5f5f5; border-radius: 10px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
        .header {{ background: linear-gradient(135deg, #FF9800 0%, #FF9800dd 100%); color: white; padding: 30px; text-align: center; }}
        .header h1 {{ margin: 0; font-size: 24px; font-weight: bold; }}
        .status-badge {{ background: #FFA726; color: white; padding: 15px; text-align: center; font-size: 18px; font-weight: bold; }}
        .content {{ padding: 30px; background: white; }}
        .passenger-info {{ background: #f9f9f9; padding: 15px; border-radius: 4px; margin: 15px 0; }}
        .info-row {{ display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid #eee; }}
        .info-label {{ font-weight: bold; color: #666; width: 40%; }}
        .info-value {{ color: #FF9800; font-weight: bold; }}
        .section {{ margin-bottom: 25px; }}
        .section-title {{ font-size: 16px; font-weight: bold; color: #FF9800; margin-bottom: 12px; border-bottom: 2px solid #FF9800; padding-bottom: 8px; }}
        .qr-section {{ text-align: center; padding: 20px; background: #f9f9f9; border-radius: 4px; }}
        .cta-button {{ display: inline-block; background: #FF9800; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; font-weight: bold; }}
        .footer {{ background: #f5f5f5; padding: 20px; text-align: center; font-size: 12px; color: #999; }}
    </style>
</head>
<body>
    <div class="email-container">
        <div class="header">
            <h1>🛫 Network Cascade Alert</h1>
            <p>Your Flight May Be Affected</p>
        </div>
        
        <div class="status-badge">
            ⚠️ POTENTIAL DELAY - Network Disruption
        </div>
        
        <div class="content">
            <p>Dear <strong>{name}</strong>,</p>
            
            <div class="section">
                <div class="section-title">👤 Passenger Information</div>
                <div class="passenger-info">
                    <div class="info-row">
                        <span class="info-label">Name:</span>
                        <span class="info-value">{name}</span>
                    </div>
                    <div class="info-row">
                        <span class="info-label">Age:</span>
                        <span class="info-value">{age} years</span>
                    </div>
                    <div class="info-row">
                        <span class="info-label">Phone:</span>
                        <span class="info-value">{phone}</span>
                    </div>
                    <div class="info-row">
                        <span class="info-label">Email:</span>
                        <span class="info-value">{email}</span>
                    </div>
                    <div class="info-row" style="border-bottom: none;">
                        <span class="info-label">Ticket Number:</span>
                        <span class="info-value">{ticket_number}</span>
                    </div>
                </div>
            </div>
            
            <div class="section">
                <div class="section-title">✈️ Flight Details</div>
                <div class="passenger-info">
                    <div class="info-row">
                        <span class="info-label">Airline:</span>
                        <span class="info-value">{airline}</span>
                    </div>
                    <div class="info-row">
                        <span class="info-label">Route:</span>
                        <span class="info-value">{route}</span>
                    </div>
                    <div class="info-row" style="border-bottom: none;">
                        <span class="info-label">Potential Delay:</span>
                        <span class="info-value">~{delay} minutes</span>
                    </div>
                </div>
            </div>
            
            <div class="qr-section">
                <h3 style="color: #FF9800;">📱 Command Center Access</h3>
                <p>Scan this QR code to access airport command center for:</p>
                <p>🍽️ Food | 🚻 Restroom | 🏨 Hotel | 💺 Alternatives</p>
                {qr_code_html}
                <p style="margin-top: 10px; font-size: 12px; color: #666;">Use this QR code at airport service desks for immediate assistance</p>
            </div>
            
            <div class="section">
                <div class="section-title">ℹ️ What This Means</div>
                <p>
                    Your flight crosses through a network hub experiencing disruptions. 
                    Your flight may experience cascading delays. Monitor your flight status constantly.
                </p>
            </div>
            
            <div class="section">
                <div class="section-title">✅ What You Should Do</div>
                <ul style="margin: 10px 0; padding-left: 20px;">
                    <li>📱 Scan QR code for airport command center</li>
                    <li>📱 Monitor flight status 2-3 hours before departure</li>
                    <li>⏰ Plan for extra travel time to airport</li>
                    <li>📞 Contact airline for latest updates</li>
                </ul>
            </div>
            
            <div style="text-align: center; margin: 30px 0;">
                <a href="mailto:support@airportdisruption.com" class="cta-button">📱 Track Your Flight</a>
            </div>
        </div>
        
        <div class="footer">
            <strong>Airport Disruption Management System</strong><br>
            Network Cascade Monitoring | Real-time Alerts<br>
            Ticket: {ticket_number} | Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        </div>
    </div>
</body>
</html>
"""
    
    return subject, html_body, qr_image_bytes

# ============================================================================
# PAGE 5: ROUTE ALTERNATIVES
# ============================================================================
# ============================================================================
# PAGE 6: NOTIFICATIONS CENTER
# ============================================================================
def page_notifications_center():
    helpers = load_helper_modules()
    notifier = helpers['notifier']
    
    st.title("📧 Passenger Communication Center")
    
    # Check if all 6 passengers exist (1 primary + 5 cascade)
    has_all_passengers = 'all_6_passengers' in st.session_state and len(st.session_state.all_6_passengers) > 0
    
    if not has_all_passengers:
        st.warning("⚠️ **No passengers found.** Please complete the workflow:")
        st.info("""
        **Workflow:**
        1. 🔍 Go to **Delay Prediction** → Select a flight route
        2. 👥 Go to **Cascade Analysis** → Analyze disruption scenarios
        3. 👥 Go to **Passenger Impact** → Enter 1 primary + 5 cascade passengers then **Analyze All 6 Passengers**
        4. 📧 Return here to send bulk notifications to all 6 passengers
        """)
        return
    
    # ===== AUTO-LOADED ALL 6 PASSENGERS =====
    all_passengers = st.session_state.all_6_passengers
    
    st.divider()
    
    # Create tabs for each passenger
    st.subheader("📊 Review Passengers Before Sending")
    
    tabs = st.tabs([f"{'💼 PRIMARY' if pax['type'] == 'Primary' else '🛫 CASCADE'} {pax['name'][:15]}" for pax in all_passengers])
    
    for tab_idx, (tab, pax) in enumerate(zip(tabs, all_passengers)):
        with tab:
            col1, col2, col3 = st.columns([2, 2, 1])
            
            with col1:
                type_badge = "💼 **PRIMARY**" if pax['type'] == 'Primary' else "🛫 **CASCADE**"
                st.write(f"{type_badge}")
                st.write(f"**👤 {pax['name']}**")
                st.caption(f"Age: {pax['age']} years | {pax['gender']}")
                st.write(f"📧 {pax['email']}")
                st.write(f"📞 {pax['phone']}")
                st.write(f"💺 {pax['cabin_class']}")
            
            with col2:
                st.write(f"**✈️ Airline:**")
                st.write(pax['airline'])
                st.write(f"**🛫 Route:**")
                st.write(pax['route'])
                st.write(f"**⏱️ Expected Delay:**")
                st.write(f"{pax['delay']} minutes")
            
            with col3:
                if pax['delay'] > 120:
                    st.error("🔴 CRITICAL")
                elif pax['delay'] > 60:
                    st.warning("🟠 HIGH")
                elif pax['delay'] > 30:
                    st.warning("🟡 MODERATE")
                else:
                    st.info("🟢 LOW")
    
    st.divider()
    
    # Email Preview
    st.subheader("📧 Email Preview")
    st.markdown("*This is the format that will be sent to all passengers:*")
    
    sample_pax = all_passengers[0]
    subject, sample_html, sample_qr = generate_passenger_email(
        name=sample_pax['name'],
        email=sample_pax['email'],
        airline=sample_pax['airline'],
        route=sample_pax['route'],
        delay=sample_pax['delay'],
        passenger_type=sample_pax['type'],
        age=sample_pax.get('age', 35),
        phone=sample_pax.get('phone', 'N/A'),
        ticket_number=sample_pax.get('ticket_number', 'TKT-000001')
    )
    
    with st.expander("View Email Template", expanded=False):
        st.components.v1.html(sample_html, height=500, scrolling=True)
    
    st.divider()
    
    # Send All Button
    st.subheader("🚀 Send Bulk Notifications")
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        send_all_btn = st.button(f"📧 Send to All {len(all_passengers)} Passengers", width='stretch', type="primary")
    
    with col2:
        if st.button("🔄 Clear", width='stretch'):
            del st.session_state.all_6_passengers
            st.rerun()
    
    if send_all_btn:
        # Check if email credentials are set
        has_email_creds = os.getenv('SMTP_USER') or os.getenv('SENDGRID_API_KEY')
        
        if not has_email_creds:
            st.info("📧 **DEMO MODE:** No SMTP/SendGrid credentials configured. Emails will be simulated (logged to console).")
            st.code("""
To set up real emails, create a .env file or set environment variables:
SMTP_USER=your_gmail@gmail.com
SMTP_PASSWORD=your_app_password
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USE_TLS=true
""", language="bash")
        
        # ===== BATCH EMAIL SENDING =====
        st.subheader("⚡ **BATCH SENDING** - All emails concurrently")
        st.info("🚀 Sending all emails at the same time using 5 parallel threads (5x faster!)")
        
        # Prepare email list for batch sending
        email_list = []
        for pax in all_passengers:
            subject, html_body, qr_image = generate_passenger_email(
                name=pax['name'],
                email=pax['email'],
                airline=pax['airline'],
                route=pax['route'],
                delay=pax['delay'],
                passenger_type=pax['type'],
                age=pax.get('age', 35),
                phone=pax.get('phone', 'N/A'),
                ticket_number=pax.get('ticket_number', 'TKT-000001')
            )
            
            email_list.append({
                'email': pax['email'],
                'name': pax['name'],
                'subject': subject,
                'body': html_body,
                'qr_image': qr_image,
                'passenger_data': pax
            })
        
        # Send all emails concurrently
        with st.status(f"⚡ Sending {len(all_passengers)} emails concurrently...", expanded=True) as status_container:
            st.write("📧 Initiating batch send with 5 concurrent threads...")
            st.write(f"**Total Passengers:** {len(all_passengers)}")
            st.write(f"**Expected Time:** ~15-30 seconds\n")
            
            # Execute batch send
            batch_results = send_batch_emails(email_list, None, None, max_workers=5)
            
            success_count = len(batch_results['success'])
            failed_count = len(batch_results['failed'])
            
            # Display real-time results
            st.write("---")
            st.write("### ✅ **BATCH SEND COMPLETE**")
            
            if batch_results['success']:
                st.success(f"✅ Successfully sent to {success_count} passengers:")
                for result in batch_results['success']:
                    st.write(f"  • {result['name']} ({result['email']})")
            
            if batch_results['failed']:
                st.error(f"❌ Failed to send to {failed_count} passengers:")
                for result in batch_results['failed']:
                    st.write(f"  • {result['name']} ({result['email']}) - {result['reason']}")
            
            status_container.update(
                label=f"✅ Complete: {success_count} sent, {failed_count} failed", 
                state="complete" if failed_count == 0 else "running"
            )
            
            # Log all messages to sent_messages
            for pax_data in all_passengers:
                # Check if this passenger was in success list
                is_success = any(s['email'] == pax_data['email'] for s in batch_results['success'])
                
                message_log = {
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'passenger': pax_data['name'],
                    'email': pax_data['email'],
                    'phone': pax_data['phone'],
                    'flight': pax_data['airline'],
                    'route': pax_data['route'],
                    'delay': f"{pax_data['delay']} min",
                    'cabin_class': pax_data['cabin_class'],
                    'type': f"{'💼 PRIMARY' if pax_data['type'] == 'Primary' else '🛫 CASCADE'}",
                    'status': '✅ Sent' if is_success else '❌ Failed'
                }
                st.session_state.sent_messages.append(message_log)
            
            save_sent_messages(st.session_state.sent_messages)
        
        st.divider()
        
        # Summary
        if success_count == len(all_passengers):
            st.success(f"🎉 **PERFECT! All {success_count} notifications sent successfully in batch!**")
        elif success_count > 0:
            st.warning(f"⚠️ Partial Success: Sent {success_count}/{len(all_passengers)} notifications")
        else:
            st.error(f"❌ Failed to send any notifications. Please check your email configuration.")
    
    st.divider()
    
    # Sent Messages Log
    st.subheader("📋 Message Log")
    if st.session_state.sent_messages:
        log_df = pd.DataFrame(st.session_state.sent_messages).iloc[::-1]
        st.dataframe(log_df, use_container_width=True, hide_index=True)
    else:
        st.info("No messages sent yet.")
    
    return

# ============================================================================
# PAGE 7: LIVE DEMO
# ============================================================================
    
    st.subheader("✈️ Flight Information (Auto-Loaded)")
    
    st.subheader("📧 Send Email Notification")
    
    # Auto-load passenger details from passenger impact page
    passenger_name = st.session_state.get('passenger_name', '')
    passenger_email = st.session_state.get('passenger_email', '')
    passenger_age = st.session_state.get('passenger_age', '')
    passenger_gender = st.session_state.get('passenger_gender', '')
    passenger_phone = st.session_state.get('passenger_phone', '')
    passenger_cabin_class = st.session_state.get('passenger_cabin_class', '')
    
    # Auto-load stays active; only display text removed per UI requirement.
    
    # Allow manual override if needed
    with st.expander("✏️ Edit Passenger Details (Optional)"):
        col1, col2 = st.columns(2)
        with col1:
            passenger_name = st.text_input("Passenger Name", value=passenger_name)
            passenger_email = st.text_input("Email Address", value=passenger_email)
        with col2:
            passenger_phone = st.text_input("Contact Number", value=passenger_phone)
            passenger_cabin_class = st.text_input("Cabin Class", value=passenger_cabin_class)
    
    st.divider()
    
    # Generate dynamic email message based on delay level
    def generate_email_message(name, delay, tier, flight_num, airline_name, origin_code, dest_code, ticket):
        """Generate beautiful HTML email based on delay severity"""
        
        subject = f"✈️ Flight {airline_name} {flight_num} - {origin_code} to {dest_code}"
        
        # Color scheme based on severity
        if tier == "LOW":
            color = "#4CAF50"
            status_icon = "✅"
            status_text = "GOOD NEWS - Minimal Delay"
        elif tier == "MEDIUM":
            color = "#FF9800"
            status_icon = "⚠️"
            status_text = "MODERATE DELAY - Plan Accordingly"
        elif tier == "HIGH":
            color = "#F44336"
            status_icon = "🚨"
            status_text = "HIGH PRIORITY - Support Available"
        else:  # CRITICAL
            color = "#B71C1C"
            status_icon = "🔴"
            status_text = "CRITICAL DELAY - Immediate Action"
        
        # HTML template
        html_body = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; line-height: 1.6; color: #333; }}
        .email-container {{ max-width: 600px; margin: 20px auto; background: #f5f5f5; border-radius: 10px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
        .header {{ background: linear-gradient(135deg, {color} 0%, {color}dd 100%); color: white; padding: 30px; text-align: center; }}
        .header h1 {{ margin: 0; font-size: 24px; font-weight: bold; }}
        .header p {{ margin: 10px 0 0 0; font-size: 14px; opacity: 0.9; }}
        .status-badge {{ background: {color}; color: white; padding: 15px; text-align: center; font-size: 18px; font-weight: bold; margin: 0; }}
        .content {{ padding: 30px; background: white; }}
        .section {{ margin-bottom: 25px; }}
        .section-title {{ font-size: 16px; font-weight: bold; color: {color}; margin-bottom: 12px; border-bottom: 2px solid {color}; padding-bottom: 8px; }}
        .flight-info {{ background: #f9f9f9; padding: 15px; border-left: 4px solid {color}; margin: 10px 0; border-radius: 4px; }}
        .flight-info-row {{ display: flex; justify-content: space-between; margin: 8px 0; }}
        .flight-info-label {{ font-weight: bold; color: #666; }}
        .flight-info-value {{ color: {color}; font-weight: bold; }}
        .advice-box {{ background: {color}11; border-left: 4px solid {color}; padding: 15px; margin: 15px 0; border-radius: 4px; }}
        .advice-list {{ margin-left: 20px; }}
        .advice-list li {{ margin: 8px 0; }}
        .cta-button {{ display: inline-block; background: {color}; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; font-weight: bold; margin: 10px 0; }}
        .footer {{ background: #f5f5f5; padding: 20px; text-align: center; font-size: 12px; color: #999; border-top: 1px solid #ddd; }}
        .urgent {{ color: #B71C1C; font-weight: bold; }}
    </style>
</head>
<body>
    <div class="email-container">
        <div class="header">
            <h1>✈️ Flight Status Update</h1>
            <p>{airline_name} Flight {flight_num}</p>
        </div>
        
        <div class="status-badge">{status_icon} {status_text}</div>
        
        <div class="content">
            <div style="margin-bottom: 20px;">
                <p>Dear <strong>{name}</strong>,</p>
                <p>We're writing to inform you about an important update regarding your upcoming flight.</p>
            </div>
            
            <div class="section">
                <div class="section-title">📋 Flight Information</div>
                <div class="flight-info">
                    <div class="flight-info-row">
                        <span class="flight-info-label">Flight Number:</span>
                        <span class="flight-info-value">{airline_name} {flight_num}</span>
                    </div>
                    <div class="flight-info-row">
                        <span class="flight-info-label">Route:</span>
                        <span class="flight-info-value">{origin_code} → {dest_code}</span>
                    </div>
                    <div class="flight-info-row">
                        <span class="flight-info-label">Ticket Number:</span>
                        <span class="flight-info-value">{ticket}</span>
                    </div>
                    <div class="flight-info-row">
                        <span class="flight-info-label">Expected Delay:</span>
                        <span class="flight-info-value">{delay} minutes</span>
                    </div>
                </div>
            </div>
"""
        
        # Add severity-specific advice
        if tier == "LOW":
            html_body += f"""
            <div class="section">
                <div class="section-title">✅ Your Flight Status</div>
                <p>Great news! Your flight is running with minimal delays ({delay} min).</p>
                <div class="advice-box">
                    <strong>What You Should Do:</strong>
                    <ul class="advice-list">
                        <li>✈️ Proceed to the airport as planned</li>
                        <li>🛂 Complete standard checkin and security</li>
                        <li>⏰ Allow normal arrival time at gate</li>
                        <li>📱 Be ready to board on schedule</li>
                    </ul>
                </div>
            </div>
            <div class="section">
                <p style="text-align: center; margin-top: 20px;">Have a smooth flight! ✈️</p>
            </div>
"""
        
        elif tier == "MEDIUM":
            html_body += f"""
            <div class="section">
                <div class="section-title">⚠️ Moderate Delay Notification</div>
                <p>Your flight is experiencing a moderate delay of approximately <strong>{delay} minutes</strong>.</p>
                <div class="advice-box">
                    <strong>✅ Recommended Actions:</strong>
                    <ul class="advice-list">
                        <li>📍 Proceed to airport as planned</li>
                        <li>🛂 Complete checkin & security screening with extra time</li>
                        <li>🕐 Gate closure will be delayed accordingly</li>
                        <li>📱 Monitor your email for updates</li>
                        <li>🚽 Time for refreshments before boarding</li>
                    </ul>
                </div>
                <p><strong>⏰ Connection Alert:</strong> If you have a tight connection, please contact us immediately for rebooking options.</p>
            </div>
"""
        
        elif tier == "HIGH":
            html_body += f"""
            <div class="section">
                <div class="section-title">🚨 High Priority - Significant Delay</div>
                <p>Your flight is experiencing a <strong>significant delay of {delay} minutes</strong>. We're here to help!</p>
                <div class="advice-box">
                    <strong>Your Options:</strong>
                    <ul class="advice-list">
                        <li><strong>Option A: Wait for your flight</strong>
                            <ul>
                                <li>✅ FREE meal vouchers at our restaurants</li>
                                <li>✅ Complimentary lounge access (any class)
                                <li>✅ Priority boarding on your flight</li>
                                <li>💰 May be eligible for delay compensation</li>
                            </ul>
                        </li>
                        <li><strong>Option B: Rebook on earlier flight</strong>
                            <ul>
                                <li>✅ Available flights at NO cost</li>
                                <li>✅ Priority seating reserved for you</li>
                                <li>✅ Meals & transit covered</li>
                            </ul>
                        </li>
                    </ul>
                </div>
                <p style="text-align: center; margin-top: 15px;">
                    <a href="mailto:support@airportdisruption.com" class="cta-button">📞 Contact Support Now</a>
                </p>
            </div>
"""
        
        else:  # CRITICAL
            html_body += f"""
            <div class="section">
                <div class="section-title">🔴 CRITICAL DELAY - Immediate Support</div>
                <p class="urgent">⚠️ Your flight is experiencing a CRITICAL delay of {delay} MINUTES</p>
                <p>We're taking immediate action to assist you. Choose your preferred option below:</p>
                
                <div class="advice-box">
                    <strong>🔴 RECOMMENDED: Automatic Rebooking</strong>
                    <ul class="advice-list">
                        <li>✨ Next available flight - Priority boarding</li>
                        <li>🏨 5-star hotel accommodation if needed</li>
                        <li>🍽️ Meal vouchers ($50+)</li>
                        <li>🚗 Free ground transportation</li>
                        <li>💰 Compensation eligibility (€250-€600)</li>
                    </ul>
                    <p style="text-align: center; margin-top: 15px;">
                        <a href="mailto:support@airportdisruption.com?subject=URGENT: Rebook My Flight" style="background: #B71C1C; color: white; padding: 12px 24px; text-decoration: none; border-radius: 5px; font-weight: bold; display: inline-block;">🚨 REBOOK NOW</a>
                    </p>
                </div>
                
                <div class="advice-box">
                    <strong>⏸️ Alternative: Wait for your flight</strong>
                    <ul class="advice-list">
                        <li>✅ Premium lounge access (4+ hours)</li>
                        <li>🍽️ Unlimited meals & refreshments</li>
                        <li>💰 Compensation €250-€600 (depending on route)</li>
                        <li>🎁 Future travel vouchers ($200+)</li>
                    </ul>
                </div>
            </div>
            
            <div class="section" style="background: #FFE0E0; padding: 15px; border-radius: 5px; text-align: center;">
                <p class="urgent">⏰ ACTION REQUIRED: Every minute counts!</p>
                <p>Reply to this email or call customer service immediately for fastest resolution.</p>
                <p><strong>Dedicated support team standing by</strong></p>
            </div>
"""
        
        html_body += """
        </div>
        
        <div class="footer">
            <p>You received this email because you have a flight with us. Flight information is from our real-time disruption system.</p>
            <p><strong>Airport Disruption Management System</strong> | Powered by AI</p>
            <p>For support, reply to this email or contact us immediately.</p>
        </div>
    </div>
</body>
</html>
"""
        
        return subject, html_body

    
    # Generate email
    subject, email_body = generate_email_message(
        passenger_name if passenger_name else "[Passenger Name]",
        predicted_delay,
        delay_level,
        flight_number,
        airline,
        origin,
        destination,
        ticket_number
    )
    
    # Email Preview
    st.subheader("📧 Email Preview")
    with st.expander("View Email Content", expanded=True):
        message_box = st.container(border=True)
        with message_box:
            col1, col2 = st.columns([1, 1])
            with col1:
                st.write(f"**FROM:** immanuelkishore08@gmail.com")
            with col2:
                st.write(f"**TO:** {passenger_email if passenger_email else '[Enter email address]'}")
            st.write(f"**SUBJECT:** {subject}")
            st.write("---")
            # Render HTML email beautifully
            st.components.v1.html(email_body, height=600, scrolling=True)
    
    st.divider()
    
    # Send button
    if st.button("📧 Send Email", width='stretch', type="primary"):
        # Validate inputs
        if not passenger_name or not passenger_email:
            st.error("❌ Please enter Passenger Name and Email Address")
        else:
            with st.spinner("Sending Email..."):
                success = send_real_email(passenger_email, subject, email_body)
            if success:
                # Create message record
                new_message = {
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'passenger': passenger_name,
                    'email': passenger_email,
                    'flight': f"{airline} {flight_number}",
                    'route': f"{origin} → {destination}",
                    'delay': f"{predicted_delay} min",
                    'severity': delay_level,
                    'type': 'Email',
                    'status': '✅ Sent',
                    'ticket': ticket_number
                }
                
                # Append to session state
                st.session_state.sent_messages.append(new_message)
                
                # Save to persistent JSON file
                save_sent_messages(st.session_state.sent_messages)
                
                st.success(f"✅ **Email sent successfully!**\n\n📧 To: {passenger_email}\n✈️ Flight: {airline} {flight_number}\n🔴 Severity: {delay_level}")
                
                # Show success summary
                with st.container(border=True):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown("## ✅ Email Sent")
                        st.write(f"**Passenger:** {passenger_name}")
                        st.write(f"**Email:** {passenger_email}")
                    with col2:
                        st.markdown("## ✈️ Flight Info")
                        st.write(f"**Flight:** {airline} {flight_number}")
                        st.write(f"**Delay:** {predicted_delay} minutes")
                
    st.divider()
    
    # Sent log
    st.subheader("📋 Notification Log")
    if st.session_state.sent_messages:
        log_df = pd.DataFrame(st.session_state.sent_messages).iloc[::-1]
        st.dataframe(log_df, use_container_width=True, hide_index=True)
    else:
        st.info("No messages sent yet.")

# ============================================================================
# PAGE 7: LIVE DEMO
# ============================================================================
def page_live_demo():
    st.title("🌩️ Atlanta Storm Scenario (Live Demo)")
    st.markdown("**Watch the system handle a real-world disruption in real-time**")
    
    # Demo timeline
    demo_hours = {
        '8:00 AM': '⛈️ Storm detected 30 miles from Atlanta',
        '9:00 AM': '🔮 Cascade prediction activated',
        '10:00 AM': '👥 Passengers: 38,100 flights affected',
        '10:30 AM': '📧 Notifications sent: 34,580 passengers',
        '2:00 PM': '⚡ Storm hits peak intensity',
        '4:00 PM': '✅ Cascade contained, new routes active',
        '6:00 PM': '🎯 All passengers rerouted successfully'
    }
    
    # Timeline control
    col1, col2, col3 = st.columns([1, 2, 1])
    with col1:
        if st.button("⏮️ Restart"):
            st.session_state.demo_timeline = 0
    with col2:
        st.session_state.demo_timeline = st.slider(
            "Timeline", 0, len(demo_hours)-1, 
            st.session_state.demo_timeline,
            format="Hour %d"
        )
    with col3:
        if st.button("⏭️ Next"):
            st.session_state.demo_timeline = min(
                st.session_state.demo_timeline + 1,
                len(demo_hours) - 1
            )
    
    st.divider()
    
    # Show timeline progression
    st.subheader("Scenario Timeline")
    timeline_list = list(demo_hours.items())
    
    for i, (time, event) in enumerate(timeline_list):
        if i <= st.session_state.demo_timeline:
            with st.container(border=True):
                st.write(f"**{time}**: {event}")
        else:
            st.write(f"⏳ {time}: (Not reached yet)")
    
    st.divider()
    
    # Real-time metrics
    st.subheader("Live Metrics")
    
    # Progression-based metric changes
    progress = st.session_state.demo_timeline / (len(demo_hours) - 1)
    
    flights_affected = int(87 * (1 + progress * 2))
    passengers_affected = int(12450 * (1 + progress * 2))
    cascade_flights = int(187 * (1 + progress * 0.5))
    messages_sent = int(12450 * progress)
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Flights Affected", flights_affected, delta=f"+{int(flights_affected * 0.15)}")
    with col2:
        st.metric("Passengers Affected", f"{passengers_affected:,}", delta=f"+{int(passengers_affected * 0.15):,}")
    with col3:
        st.metric("Cascade Spread", cascade_flights, delta=f"+{int(cascade_flights * 0.10)}")
    with col4:
        st.metric("Notifications Sent", messages_sent, delta=f"+{int(messages_sent * 0.20)}")
    
    st.divider()
    
    # Demo charts
    st.subheader("System Activity")
    
    hours = list(range(8, 19))
    timeline_arr = list(range(len(demo_hours)))
    
    # Simulate progression-based data
    cascade_spread = [min(430, int(10 + 50 * (t / len(demo_hours)))) for t in range(len(demo_hours))]
    passengers_helped = [int(5000 * (t / len(demo_hours))**0.8) for t in range(len(demo_hours))]
    system_response = [int(3.2 - (1.5 * (t / len(demo_hours)))) for t in range(len(demo_hours))]
    
    col1, col2 = st.columns(2)
    
    with col1:
        fig1 = go.Figure()
        fig1.add_trace(go.Scatter(
            x=timeline_arr[:st.session_state.demo_timeline+1],
            y=cascade_spread[:st.session_state.demo_timeline+1],
            mode='lines+markers',
            name='Cascade Spread',
            line=dict(color='#EF553B', width=3)
        ))
        fig1.update_layout(title="Cascade Spread Over Time", height=300)
        st.plotly_chart(fig1, use_container_width=True)
    
    with col2:
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(
            x=timeline_arr[:st.session_state.demo_timeline+1],
            y=passengers_helped[:st.session_state.demo_timeline+1],
            mode='lines+markers',
            name='Passengers Helped',
            line=dict(color='#00CC96', width=3),
            fill='tozeroy'
        ))
        fig2.update_layout(title="Passengers Helped", height=300)
        st.plotly_chart(fig2, use_container_width=True)
    
    st.divider()
    
    # Demo summary
    if st.session_state.demo_timeline == len(demo_hours) - 1:
        st.success("""
        ### 🎉 Demo Complete!
        
        **Results:**
        - ✅ 254 cascading flights prevented
        - ✅ 34,580 passengers successfully rerouted
        - ✅ $5.1M in costs avoided
        - ✅ 82% passenger satisfaction
        - ✅ Recovery time: 10 hours (vs 72+ hour industry standard)
        
        **What the system did:**
        1. Detected storm threat early
        2. Predicted cascade impact with 72% accuracy
        3. Analyzed stress of 38,100 affected passengers
        4. Found best alternative routes for each tier
        5. Sent personalized notifications within 30 minutes
        6. Monitored and adjusted recovery in real-time
        """)

# ============================================================================
# PAGE 8: COMMAND CENTER (Delay + Disruption + Recommendations Combined)
# ============================================================================
def page_command_center():
    models = load_models()
    flights_df = load_flights_data()
    helpers = load_helper_modules()
    
    st.title("🛫 AIRPORT COMMAND CENTER")
    st.markdown("**Predict Delays • Deploy Airport Services • Minimize Disruption**")
    
    # ===== QR CODE SCANNER FOR CUSTOMER SERVICES =====
    st.divider()
    st.subheader("📱 QR CODE SCANNER - Customer Service Access")
    
    # Initialize QR scan state
    if 'qr_scanned' not in st.session_state:
        st.session_state.qr_scanned = False
    if 'qr_passenger_info' not in st.session_state:
        st.session_state.qr_passenger_info = None
    
    with st.expander("🎥 Scan Customer QR Code with Camera", expanded=True):
        st.write("**📷 Step 1: Capture QR Code from Camera**")
        
        col1, col2 = st.columns([2, 1])
        with col1:
            st.info("📱 Allow camera access when prompted. Position the customer's mobile device with the QR code email in front of the camera.")
            camera_image = st.camera_input("Capture QR Code", label_visibility="collapsed")
        
        with col2:
            st.write("**Camera Tips:**")
            st.write("- ✅ Good lighting")
            st.write("- ✅ Steady position")
            st.write("- ✅ QR clearly visible")
            st.write("- ⏱️ 2-3 seconds")
        
        st.write("---")
        st.write("**Step 2: Scan & Validate**")
        
        scan_col1, scan_col2 = st.columns([2, 1])
        
        with scan_col1:
            if camera_image is not None:
                # Decode QR code from camera image
                qr_decoded = decode_qr_from_image(camera_image)
                
                if qr_decoded:
                    # Parse QR data
                    qr_lines = qr_decoded.strip().split('\n')
                    qr_info = {}
                    for line in qr_lines:
                        if ':' in line:
                            key, value = line.split(':', 1)
                            qr_info[key.strip()] = value.strip()
                    
                    if qr_info:
                        st.session_state.qr_scanned = True
                        st.session_state.qr_passenger_info = qr_info
        
        with scan_col2:
            if st.button("🔍 Decode QR Code", type="primary", width='stretch', key="scan_qr_btn"):
                if camera_image is not None:
                    qr_decoded = decode_qr_from_image(camera_image)
                    if qr_decoded:
                        st.session_state.qr_scanned = True
                        st.success("✅ QR Scanned!")
                    else:
                        st.error("❌ No QR code detected. Try again.")
                else:
                    st.warning("⚠️ Capture an image first")
        
        st.write("---")
        st.write("**Step 3: Manual Fallback (Optional)**")
        st.caption("If camera fails, paste QR data manually:")
        
        manual_qr = st.text_area(
            "Paste QR code data (if camera doesn't work)",
            placeholder="Ticket: TK12345\nPassenger: John Doe\nID: example@email.com\nCommand Center Access",
            height=80,
            key="manual_qr_input"
        )
        
        if manual_qr and not st.session_state.qr_scanned:
            qr_lines = manual_qr.strip().split('\n')
            qr_info = {}
            for line in qr_lines:
                if ':' in line:
                    key, value = line.split(':', 1)
                    qr_info[key.strip()] = value.strip()
            
            if qr_info and len(qr_info) >= 2:
                st.session_state.qr_scanned = True
                st.session_state.qr_passenger_info = qr_info
                st.success("✅ QR Data Parsed Successfully!")
    
    # ===== SHOW SERVICES ONLY IF QR SUCCESSFULLY SCANNED =====
    if st.session_state.qr_scanned and st.session_state.qr_passenger_info:
        qr_info = st.session_state.qr_passenger_info
        passenger_name = qr_info.get('Passenger', 'Unknown Passenger')
        ticket_number = qr_info.get('Ticket', 'TKT-UNKNOWN')
        passenger_id = qr_info.get('ID', 'unknown@email.com')
        
        st.divider()
        
        # Display passenger info after successful scan
        st.subheader("✅ ACCESS GRANTED - Passenger Verified")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.success(f"👤 **Passenger:**\n{passenger_name}")
        with col2:
            st.success(f"🎟️ **Ticket:**\n{ticket_number}")
        with col3:
            st.success(f"📧 **Email:**\n{passenger_id}")
        
        st.divider()
        
        # ===== CUSTOMER SERVICES - AVAILABLE ONLY AFTER QR VERIFICATION =====
        st.subheader("🎯 Available Services for This Passenger")
        
        service_tab1, service_tab2, service_tab3, service_tab4, service_tab5, service_tab6 = st.tabs(
            ["🏨 Hotel", "🍽️ Food", "💺 Seating", "✈️ Rebooking", "ℹ️ Info", "🌍 NEW FLIGHT"]
        )
        
        with service_tab1:
            st.write("### 🏨 HOTEL RESERVATION")
            st.write(f"**For: {passenger_name}**")
            
            col1, col2 = st.columns(2)
            with col1:
                hotel_chain = st.selectbox(
                    "Hotel Chain",
                    ["Marriott", "Hilton", "Hyatt", "IHG", "Best Western", "Local Hotel"],
                    key=f"hotel_chain_{ticket_number}"
                )
                check_in_date = st.date_input(
                    "Check-in Date",
                    datetime.now().date(),
                    key=f"hotel_checkin_{ticket_number}"
                )
                room_type = st.selectbox(
                    "Room Type",
                    ["Standard", "Deluxe", "Suite"],
                    key=f"room_type_{ticket_number}"
                )
            
            with col2:
                num_nights = st.number_input(
                    "Number of Nights",
                    min_value=1,
                    max_value=7,
                    value=1,
                    key=f"num_nights_{ticket_number}"
                )
                check_out_date = check_in_date + timedelta(days=num_nights)
                st.write(f"**Check-out:** {check_out_date}")
                special_requests = st.text_area(
                    "Special Requests",
                    placeholder="High floor, near elevator, accessible room, etc.",
                    key=f"special_req_{ticket_number}",
                    height=80
                )
            
            if st.button(f"✅ CONFIRM HOTEL RESERVATION", type="primary", key=f"confirm_hotel_{ticket_number}", width='stretch'):
                st.success(f"""
                ✅ **HOTEL RESERVATION CONFIRMED**
                
                **Passenger:** {passenger_name}
                **Ticket:** {ticket_number}
                **Hotel:** {hotel_chain}
                **Room Type:** {room_type}
                **Check-in:** {check_in_date}
                **Check-out:** {check_out_date}
                **Nights:** {num_nights}
                
                📧 Confirmation sent to {passenger_id}
                🔑 Room keys available at front desk
                🚕 Free airport shuttle arranged
                """)
        
        with service_tab2:
            st.write("### 🍽️ FOOD & BEVERAGE SERVICE")
            st.write(f"**For: {passenger_name}**")
            
            col1, col2 = st.columns(2)
            with col1:
                meal_type = st.selectbox(
                    "Meal Type",
                    ["Breakfast", "Lunch", "Dinner", "Snacks & Beverages"],
                    key=f"meal_type_{ticket_number}"
                )
                dietary = st.multiselect(
                    "Dietary Preferences",
                    ["Vegetarian", "Vegan", "Gluten-Free", "Halal", "Kosher", "None"],
                    default=["None"],
                    key=f"dietary_{ticket_number}"
                )
            
            with col2:
                beverage = st.multiselect(
                    "Beverages",
                    ["Coffee", "Tea", "Juice", "Soft Drink", "Water"],
                    default=["Water"],
                    key=f"beverage_{ticket_number}"
                )
                num_people = st.number_input(
                    "Number of People to Feed",
                    min_value=1,
                    max_value=10,
                    value=1,
                    key=f"num_people_{ticket_number}"
                )
            
            if st.button(f"✅ PLACE FOOD ORDER", type="primary", key=f"order_food_{ticket_number}", width='stretch'):
                st.success(f"""
                ✅ **FOOD ORDER CONFIRMED**
                
                **Passenger:** {passenger_name}
                **Ticket:** {ticket_number}
                **Meal:** {meal_type}
                **Dietary:** {', '.join(dietary)}
                **Beverages:** {', '.join(beverage)}
                **Quantity:** {num_people} person(s)
                
                ⏱️ Estimated delivery: 15-20 minutes
                📍 Find us at Terminal 2, Food Court
                💳 Complimentary (Covered by airline)
                """)
        
        with service_tab3:
            st.write("### 💺 SEATING ARRANGEMENTS")
            st.write(f"**For: {passenger_name}**")
            
            col1, col2 = st.columns(2)
            with col1:
                seating_type = st.selectbox(
                    "Seating Zone",
                    ["Premium Lounge", "Business Lounge", "Family Rest Area", "Standard Seating"],
                    key=f"seating_{ticket_number}"
                )
                lounge_amenities = st.multiselect(
                    "Select Amenities",
                    ["WiFi", "Power Outlet", "Shower Access", "Quiet Area", "Kids Play Zone"],
                    default=["WiFi", "Power Outlet"],
                    key=f"amenities_{ticket_number}"
                )
            
            with col2:
                duration_hours = st.slider(
                    "Expected Wait Duration (hours)",
                    1, 12, 3,
                    key=f"duration_{ticket_number}"
                )
                st.write(f"**Will stay until:** {(datetime.now() + timedelta(hours=duration_hours)).strftime('%H:%M')}")
            
            if st.button(f"✅ RESERVE SEATING", type="primary", key=f"reserve_seat_{ticket_number}", width='stretch'):
                st.success(f"""
                ✅ **SEATING RESERVED**
                
                **Passenger:** {passenger_name}
                **Ticket:** {ticket_number}
                **Zone:** {seating_type}
                **Amenities:** {', '.join(lounge_amenities)}
                **Duration:** {duration_hours} hours
                
                📍 Location: Gate 45, Side Wing
                🎫 Reservation Code: {ticket_number[:4]}{int(datetime.now().timestamp()) % 10000:04d}
                ⏰ Ready now - no waiting!
                """)
        
        with service_tab4:
            st.write("### ✈️ REBOOKING & ALTERNATIVE FLIGHTS")
            st.write(f"**For: {passenger_name}**")
            
            st.info("🔍 Searching for alternative flights...")
            
            # Show sample alternative flights
            alt_flights = pd.DataFrame({
                'Flight': ['UA-502', 'DL-321', 'AA-145', 'SW-678'],
                'Departure': ['14:30', '15:00', '15:45', '16:15'],
                'Arrival': ['17:45', '18:15', '19:00', '19:30'],
                'Duration': ['3h 15m', '3h 15m', '3h 15m', '3h 15m'],
                'Seats': ['12 Available', '8 Available', '5 Available', '25 Available']
            })
            
            st.dataframe(alt_flights, use_container_width=True)
            
            col1, col2 = st.columns(2)
            with col1:
                selected_flight = st.selectbox(
                    "Select Alternative Flight",
                    alt_flights['Flight'].tolist(),
                    key=f"alt_flight_{ticket_number}"
                )
            
            with col2:
                if st.button(f"✅ CONFIRM REBOOKING", type="primary", key=f"rebook_{ticket_number}"):
                    st.success(f"""
                    ✅ **REBOOKING CONFIRMED**
                    
                    **Passenger:** {passenger_name}
                    **Original Ticket:** {ticket_number}
                    **New Flight:** {selected_flight}
                    **New Booking Reference:** {ticket_number[2:]}-NEW
                    
                    📧 Confirmation sent to {passenger_id}
                    🎫 New boarding pass available at ticket counter
                    💰 No additional cost (same class)
                    """)
        
        with service_tab5:
            st.write("### ℹ️ PASSENGER INFORMATION")
            st.write(f"**For: {passenger_name}**")
            
            info_col1, info_col2 = st.columns(2)
            with info_col1:
                st.write("**📍 Airport Information**")
                st.write("""
                - **Airport & Emergency:** 411
                - **Information Desk:** Terminal 2, Level 1
                - **Medical Services:** Level B1 (Near Restrooms)
                - **Prayer Rooms:** Multiple locations
                - **Lost & Found:** Terminal 2, Info Desk
                - **Wi-Fi:** AirportFreeWiFi (No password)
                """)
            
            with info_col2:
                st.write("**🏥 Health & Safety**")
                st.write("""
                - **Medical Clinic:** Level B1, Open 24/7
                - **Pharmacy:** Terminal 2, Shop 45
                - **Medical Assistance Call:** *677
                - **Vaccination Center:** Terminal 3
                - **Mental Health Support:** 24/7 Hotline
                - **Your Health Status:** ✅ Normal
                """)
            
            if st.button(f"📱 SEND INFO TO PHONE", key=f"send_info_{ticket_number}", width='stretch'):
                st.success(f"✅ Airport information sent to {passenger_id}")
        
        with service_tab6:
            st.write("### 🌍 BOOK A NEW FLIGHT")
            st.write(f"**For: {passenger_name}**")
            st.write("*Search and book flights to different destinations*")
            
            col1, col2 = st.columns([2, 2])
            with col1:
                st.write("**✈️ FROM & TO**")
                departure_city = st.selectbox(
                    "Departure City",
                    ["Atlanta (ATL)", "New York (JFK)", "Los Angeles (LAX)", "Chicago (ORD)", "Dallas (DFW)"],
                    key=f"dep_city_{ticket_number}"
                )
                arrival_city = st.selectbox(
                    "Arrival City",
                    ["Miami (MIA)", "Las Vegas (LAS)", "Boston (BOS)", "Denver (DEN)", "Seattle (SEA)", "San Francisco (SFO)"],
                    key=f"arr_city_{ticket_number}"
                )
            
            with col2:
                st.write("**📅 DATES & PASSENGERS**")
                departure_date = st.date_input(
                    "Departure Date",
                    datetime.now().date(),
                    key=f"new_flight_depart_{ticket_number}"
                )
                num_passengers_flight = st.number_input(
                    "Number of Passengers",
                    min_value=1,
                    max_value=9,
                    value=1,
                    key=f"num_pax_flight_{ticket_number}"
                )
            
            # Search button
            if st.button("🔍 SEARCH FLIGHTS", key=f"search_flight_{ticket_number}", width='stretch'):
                st.info(f"🔍 Searching flights from {departure_city} to {arrival_city} on {departure_date}...")
                
                # Simulated flight search results
                search_results = pd.DataFrame({
                    'Airline': ['United Airlines', 'Delta', 'American', 'Southwest', 'JetBlue'],
                    'Departure': ['06:30 AM', '08:45 AM', '11:00 AM', '02:15 PM', '04:30 PM'],
                    'Arrival': ['10:15 AM', '01:30 PM', '03:45 PM', '06:00 PM', '08:15 PM'],
                    'Duration': ['3h 45m', '4h 45m', '4h 45m', '3h 45m', '3h 45m'],
                    'Price': ['$245', '$189', '$225', '$199', '$235'],
                    'Class': ['Economy', 'Economy', 'Premium', 'Economy', 'Business'],
                    'Seats': ['45', '120', '8', '60', '12']
                })
                
                st.write("**✈️ Available Flights:**")
                st.dataframe(search_results, use_container_width=True)
                
                # Flight selection and booking
                st.write("---")
                flight_col1, flight_col2, flight_col3 = st.columns([2, 2, 1])
                
                with flight_col1:
                    selected_new_flight = st.selectbox(
                        "Select Flight to Book",
                        search_results['Airline'].tolist(),
                        key=f"select_new_flight_{ticket_number}"
                    )
                
                with flight_col2:
                    cabin_class = st.selectbox(
                        "Cabin Class",
                        ["Economy", "Premium Economy", "Business", "First"],
                        key=f"cabin_class_{ticket_number}"
                    )
                
                with flight_col3:
                    st.write("**💳 Price**")
                    selected_price = search_results[search_results['Airline'] == selected_new_flight]['Price'].values[0]
                    st.write(f"**{selected_price}**")
                
                # Seat selection
                st.write("---")
                st.write("**💺 Select Seats**")
                seat_col1, seat_col2, seat_col3 = st.columns(3)
                with seat_col1:
                    seat_pref = st.selectbox(
                        "Seat Preference",
                        ["Window", "Middle", "Aisle", "No Preference"],
                        key=f"seat_pref_{ticket_number}"
                    )
                with seat_col2:
                    meal_incl = st.checkbox("Include Meal", key=f"meal_incl_{ticket_number}")
                with seat_col3:
                    baggage = st.checkbox("Extra Baggage (+$50)", key=f"baggage_{ticket_number}")
                
                # Special services
                st.write("---")
                st.write("**🎯 Special Services**")
                services_col1, services_col2, services_col3 = st.columns(3)
                with services_col1:
                    wheelchair = st.checkbox("Wheelchair Assistance", key=f"wheelchair_{ticket_number}")
                with services_col2:
                    unaccompanied = st.checkbox("Unaccompanied Minor", key=f"unaccompanied_{ticket_number}")
                with services_col3:
                    pet_travel = st.checkbox("Pet Travel", key=f"pet_{ticket_number}")
                
                # Insurance and payment
                st.write("---")
                insurance_col1, insurance_col2 = st.columns(2)
                with insurance_col1:
                    travel_insurance = st.checkbox("✅ Add Travel Insurance (+$35)", key=f"insurance_{ticket_number}")
                with insurance_col2:
                    payment_method = st.selectbox(
                        "Payment Method",
                        ["Credit Card", "Debit Card", "PayPal", "Apple Pay", "Google Pay"],
                        key=f"payment_{ticket_number}"
                    )
                
                # Calculate total
                base_price = float(selected_price.replace('$', ''))
                extras = (50 if baggage else 0) + (35 if travel_insurance else 0)
                total_price = (base_price + extras) * num_passengers_flight
                
                st.write("---")
                st.metric("💰 TOTAL PRICE", f"${total_price:.2f}", delta=f"+${extras} add-ons" if extras > 0 else "")
                
                # Final booking button
                if st.button(f"✅ COMPLETE BOOKING", type="primary", key=f"book_flight_{ticket_number}", width='stretch'):
                    confirmation_number = f"NK{int(datetime.now().timestamp()) % 999999:06d}"
                    st.success(f"""
                    ✅ **FLIGHT BOOKING CONFIRMED!**
                    
                    **Booking Details:**
                    - **Confirmation #:** {confirmation_number}
                    - **Passenger:** {passenger_name}
                    - **Flight:** {selected_new_flight}
                    - **Date:** {departure_date}
                    - **From:** {departure_city} → **To:** {arrival_city}
                    - **Class:** {cabin_class}
                    - **Passengers:** {num_passengers_flight}
                    - **Total Price:** ${total_price:.2f}
                    
                    **Seat Info:**
                    - **Preference:** {seat_pref}
                    - **Meal Included:** {"Yes" if meal_incl else "No"}
                    - **Extra Baggage:** {"Yes (+$50)" if baggage else "No"}
                    
                    **Special Services:**
                    - Wheelchair: {"✅ Yes" if wheelchair else "❌"}
                    - Unaccompanied Minor: {"✅ Yes" if unaccompanied else "❌"}
                    - Pet Travel: {"✅ Yes" if pet_travel else "❌"}
                    
                    **What's Next:**
                    1. 📧 Confirmation email sent to {passenger_id}
                    2. 🎫 Boarding pass available 24 hours before flight
                    3. 📱 Mobile ticket in your airline app
                    4. 💰 Charge: {payment_method} ending in ****
                    
                    **Need help?** Call customer service at 1-800-AIRLINE or email support@airline.com
                    """)
    
    else:
        st.warning("""
        ⚠️ **NO QR CODE SCANNED**
        
        🔒 **Access Denied** - Services are locked until a valid QR code is scanned.
        
        **To access services:**
        1. 📱 Expand the "Scan Customer QR Code with Camera" section above
        2. 🎥 Click "Capture QR Code" to open your camera
        3. 📷 Position the customer's mobile device with the QR code email
        4. ✅ Press "Decode QR Code" button
        5. 🎯 Services will unlock once QR is validated
        
        **Troubleshooting:**
        - If camera doesn't work → Use "Manual Fallback" option
        - Paste the QR data text directly
        - QR code should contain: Ticket, Passenger name, and Email
        """)
        
        st.info("💡 **Tip:** The customer receives the QR code by email after ticket purchase. It contains all their flight and personal information for instant verification.")
    
    st.divider()
    
    # ===== CHECK FOR CASCADE DATA =====
    cascade_origin = st.session_state.get('cascade_origin', None)
    cascade_destination = st.session_state.get('cascade_destination', None)
    cascade_airline = st.session_state.get('cascade_airline', None)
    cascade_delay = st.session_state.get('cascade_delay', None)
    cascade_severity_pct = st.session_state.get('cascade_severity', None)
    
    has_cascade_data = all([cascade_origin, cascade_destination, cascade_airline, cascade_delay])
    
    if has_cascade_data:
        pass


# ============================================================================
# MAIN APP NAVIGATION
# ============================================================================
def main():
    # Sidebar navigation
    st.sidebar.title("🧭 Navigation")
    
    pages = {
        "🏠 Home": page_overview,
        "🔮 Delay Prediction": page_delay_prediction,
        "🌊 Cascade Analysis": page_cascade_analysis,
        "👥 Passenger Impact": page_passenger_impact,
        "📧 Notifications": page_notifications_center,
        "🎯 Command Center": page_command_center,
    }
    
    page = st.sidebar.radio("Select Page", list(pages.keys()))
    
    st.sidebar.divider()
    
    # Sidebar info
    st.sidebar.markdown("### 📊 Quick Stats")
    st.sidebar.metric("System Status", "🟢 LIVE")
    st.sidebar.metric("Messages Sent", len(st.session_state.sent_messages))
    st.sidebar.metric("Current Time", datetime.now().strftime("%H:%M:%S"))
    
    # Execute selected page
    pages[page]()

if __name__ == "__main__":
    main()
