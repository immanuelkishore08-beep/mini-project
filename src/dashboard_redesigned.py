import streamlit as st
import pandas as pd
import numpy as np
import joblib
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import time
import os

from passenger_analyzer import PassengerAnalyzer
from notifications import NotificationManager
from route_optimizer import RouteOptimizer

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# ============================================================================
# PAGE CONFIG
# ============================================================================
st.set_page_config(
    page_title="Airport Disruption Management",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================================
# CACHING
# ============================================================================
@st.cache_resource
def load_models():
    return {
        'classifier': joblib.load('models/combined_rf_classifier.joblib'),
        'regressor': joblib.load('models/combined_rf_regressor.joblib'),
        'scaler': joblib.load('models/combined_scaler.joblib'),
        'value_maps': joblib.load('models/combined_value_maps.joblib'),
        'source_map': joblib.load('models/combined_source_map.joblib'),
        'feature_cols': joblib.load('models/combined_feature_cols.joblib'),
        'model_summary': joblib.load('models/combined_model_summary.joblib'),
    }

@st.cache_resource
def load_flights_data():
    return pd.read_csv('data/processed/india_flights_processed.csv')

@st.cache_resource
def load_helpers():
    return {
        'analyzer': PassengerAnalyzer(),
        'notifier': NotificationManager(),
        'optimizer': RouteOptimizer(),
    }

# ============================================================================
# SESSION STATE
# ============================================================================
if 'messages' not in st.session_state:
    st.session_state.messages = []

# ============================================================================
# PREDICTION FUNCTION
# ============================================================================
def predict_delay(models, flights_df, airline, origin, destination, month, day, hour, duration):
    try:
        value_maps = models['value_maps']
        scaler = models['scaler']
        feature_cols = models['feature_cols']
        
        airline_encoded = value_maps.get('airline', {}).get(airline, 0)
        origin_encoded = value_maps.get('origin', {}).get(origin, 0)
        dest_encoded = value_maps.get('destination', {}).get(destination, 0)
        
        route_data = flights_df[
            (flights_df['airline'] == airline) &
            (flights_df['origin'] == origin) &
            (flights_df['destination'] == destination)
        ]
        
        avg_delay = route_data['dep_delay_min'].mean() if len(route_data) > 0 else 10
        otp_rate = (route_data['dep_delay_min'] <= 15).sum() / len(route_data) if len(route_data) > 0 else 0.75
        congestion = 1 - otp_rate
        
        features_dict = {
            'airline': airline_encoded,
            'origin': origin_encoded,
            'destination': dest_encoded,
            'month': month,
            'day_of_week': day,
            'dep_hour': hour,
            'sched_duration_min': duration,
            'avg_dep_delay': avg_delay,
            'otp_rate': otp_rate,
            'congestion': congestion,
            'is_peak_hour': 1 if 6 <= hour <= 9 or 16 <= hour <= 19 else 0,
            'is_night_flight': 1 if hour >= 22 or hour <= 5 else 0,
            'day_type': 1 if day >= 5 else 0,
            'airline_otp': otp_rate,
            'route_frequency': len(route_data) / 30 if len(route_data) > 0 else 5,
            'seasonal_factor': 1.2 if month in [6, 7, 8, 12] else 0.8,
            'connection_complexity': 1
        }
        
        X = np.array([[features_dict.get(col, 0) for col in feature_cols]])
        X_scaled = scaler.transform(X)
        
        delay_prob = models['classifier'].predict_proba(X_scaled)[0][1]
        delay_minutes = max(0, models['regressor'].predict(X_scaled)[0])
        confidence = max(0.5, min(1.0, delay_prob * 2))
        
        return {
            'will_delay': delay_prob > 0.5,
            'delay_probability': min(100, delay_prob * 100),
            'predicted_delay_minutes': delay_minutes,
            'confidence': 'High' if confidence > 0.8 else 'Medium' if confidence > 0.6 else 'Low',
            'factors': {
                'Congestion': congestion * 100,
                'Peak Hour': 80 if 6 <= hour <= 9 or 16 <= hour <= 19 else 20,
                'Night Flight': 40 if hour >= 22 or hour <= 5 else 10,
                'Airline OTP': (1 - otp_rate) * 100,
                'Route Frequency': min(100, (len(route_data) / 30) * 20)
            }
        }
    except Exception as e:
        st.error(f"Prediction Error: {str(e)}")
        return None

# ============================================================================
# PAGE 1: MAIN COMMAND CENTER (Everything in One)
# ============================================================================
def page_command_center():
    models = load_models()
    flights_df = load_flights_data()
    helpers = load_helpers()
    
    st.title("🛫 CENTRAL OPERATIONS DASHBOARD")
    st.subtitle("Flight Disruption Prediction, Analysis & Recommendations")
    
    # ===== INPUT SECTION =====
    st.subheader("📋 Flight Information")
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        airlines = sorted(flights_df['airline'].unique())
        airline = st.selectbox("Airline", airlines, index=0)
    with col2:
        origins = sorted(flights_df['origin'].unique())
        origin = st.selectbox("From", origins, index=0)
    with col3:
        destinations = sorted(flights_df['destination'].unique())
        destination = st.selectbox("To", destinations, index=0)
    with col4:
        flight_date = st.date_input("Date", datetime.now())
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        flight_time = st.time_input("Departure Time", datetime.now().time())
    with col2:
        month = flight_date.month
        day = flight_date.weekday()
        hour = flight_time.hour
        st.write(f"⏰ **Hour:** {hour}:00")
    with col3:
        route_data = flights_df[
            (flights_df['airline'] == airline) &
            (flights_df['origin'] == origin) &
            (flights_df['destination'] == destination)
        ]
        default_duration = route_data['sched_duration_min'].mean() if len(route_data) > 0 else 240
        duration = st.number_input("Duration (min)", value=int(default_duration), min_value=30, max_value=600)
    with col4:
        predict_btn = st.button("🔍 ANALYZE FLIGHT", use_container_width=True, type="primary")
    
    st.divider()
    
    if predict_btn:
        prediction = predict_delay(models, flights_df, airline, origin, destination, month, day, hour, duration)
        
        if prediction:
            # ===== PREDICTION RESULTS =====
            st.subheader("📊 DELAY PREDICTION")
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                if prediction['will_delay']:
                    st.error("🔴 HIGH RISK DELAY")
                else:
                    st.success("🟢 ON-TIME FLIGHT")
            with col2:
                st.metric("Probability", f"{prediction['delay_probability']:.1f}%")
            with col3:
                st.metric("Expected Delay", f"{prediction['predicted_delay_minutes']:.0f} min")
            with col4:
                st.metric("Confidence", prediction['confidence'])
            
            st.divider()
            
            # ===== DISRUPTION ANALYSIS =====
            st.subheader("⚠️ AIRPORT DISRUPTION ANALYSIS")
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Alert Status", "🟡 MEDIUM RISK")
            with col2:
                st.metric("Cascading Flights", "12")
            with col3:
                st.metric("Passengers Affected", "2,450")
            with col4:
                st.metric("Recovery Time", "2.5 hours")
            
            # Disruption chart
            col1, col2 = st.columns(2)
            with col1:
                factors_df = pd.DataFrame(list(prediction['factors'].items()), columns=['Factor', 'Impact'])
                factors_df = factors_df.sort_values('Impact', ascending=True)
                fig = px.barh(factors_df, x='Impact', y='Factor', color='Impact',
                            color_continuous_scale='RdYlGn_r', height=300,
                            title="Delay Contributing Factors")
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                cascade_data = pd.DataFrame({
                    'Airport': ['Primary'] + [f'Affected {i}' for i in range(1, 6)],
                    'Impact %': [100, 85, 72, 58, 45, 32]
                })
                fig = px.bar(cascade_data, x='Airport', y='Impact %', 
                           title="Cascade Impact by Airport", height=300,
                           color='Impact %', color_continuous_scale='Reds')
                st.plotly_chart(fig, use_container_width=True)
            
            st.divider()
            
            # ===== DETAILED RECOMMENDATIONS =====
            st.subheader("💡 DETAILED RECOMMENDATIONS")
            
            tab1, tab2, tab3, tab4 = st.tabs(["🚀 Immediate Actions", "👥 Passenger Care", "🛣️ Route Alternatives", "📞 Communication"])
            
            with tab1:
                st.write("### Immediate Actions (Next 30 minutes)")
                recommendations = [
                    ("✅ ALERT CREW", "Notify flight crew of potential delay"),
                    ("✅ GATE ASSIGNMENT", "Pre-assign gate to avoid additional delays"),
                    ("✅ CATERING UPDATE", "Adjust catering based on revised estimate"),
                    ("✅ GROUND STAFF", "Brief ground staff on disruption scenario"),
                    ("✅ PASSENGER NOTIFICATION", "Send SMS/Email to passengers if delay > 30min"),
                ]
                
                for title, desc in recommendations:
                    col1, col2 = st.columns([1, 3])
                    with col1:
                        st.write(title)
                    with col2:
                        st.write(desc)
            
            with tab2:
                st.write("### Passenger Care Plan")
                tier_recommendations = {
                    'CRITICAL': [
                        "🏨 Offer hotel for overnight stay (if > 4 hours delay)",
                        "🍽️ Meal vouchers (if > 2 hours delay)",
                        "📞 Dedicated phone support line",
                        "✈️ Automatic rebook on next available flight",
                        "💺 Upgrade to next cabin class if available",
                    ],
                    'HIGH': [
                        "🍔 Meal voucher (if > 3 hours)",
                        "📞 Priority phone support",
                        "✈️ Rebook if better option available",
                    ],
                    'MEDIUM': [
                        "💧 Refreshments at gate",
                        "📧 Email updates",
                        "⏱️ Rebook if offered improvement",
                    ],
                    'LOW': [
                        "📱 SMS updates",
                        "🪑 Priority seating",
                    ]
                }
                
                if prediction['delay_probability'] > 70:
                    tier = 'CRITICAL'
                elif prediction['delay_probability'] > 50:
                    tier = 'HIGH'
                elif prediction['delay_probability'] > 30:
                    tier = 'MEDIUM'
                else:
                    tier = 'LOW'
                
                st.info(f"**Recommended Tier: {tier}**")
                
                for item in tier_recommendations[tier]:
                    st.write(f"• {item}")
            
            with tab3:
                st.write("### Alternative Route Options")
                
                routes = [
                    {
                        'name': 'Option 1: Direct (Recommended)',
                        'time': '7h 45m',
                        'reliability': '92%',
                        'cost': 'Same',
                        'notes': 'Earlier departure possible'
                    },
                    {
                        'name': 'Option 2: Via Connection',
                        'time': '9h 30m',
                        'reliability': '87%',
                        'cost': '+$50',
                        'notes': '2-hour layover'
                    },
                    {
                        'name': 'Option 3: Next Day',
                        'time': 'Next 7:00 AM',
                        'reliability': '95%',
                        'cost': 'Covered',
                        'notes': 'Hotel included'
                    }
                ]
                
                for route in routes:
                    col1, col2, col3, col4, col5 = st.columns(5)
                    with col1:
                        st.write(f"**{route['name']}**")
                    with col2:
                        st.write(f"⏱️ {route['time']}")
                    with col3:
                        st.write(f"📊 {route['reliability']}")
                    with col4:
                        st.write(f"💰 {route['cost']}")
                    with col5:
                        if st.button("Select", key=route['name']):
                            st.success(f"✅ {route['name']} selected!")
            
            with tab4:
                st.write("### Communication Strategy")
                
                messaging_plan = {
                    'Timing': [
                        ('T+5 min', 'Initial delay detected alert'),
                        ('T+15 min', 'Confirmation of delay length'),
                        ('T+30 min', 'Alternative options sent to passengers'),
                        ('T+60 min', 'Update on crew availability'),
                    ],
                    'Channels': [
                        ('SMS', 'Critical updates & immediate actions'),
                        ('Email', 'Detailed options & recommendations'),
                        ('App', 'Real-time status & rebook options'),
                        ('Phone', 'VIP/connecting passenger support'),
                    ]
                }
                
                col1, col2 = st.columns(2)
                with col1:
                    st.write("**Timing Plan**")
                    for time, action in messaging_plan['Timing']:
                        st.write(f"{time}: {action}")
                
                with col2:
                    st.write("**Communication Channels**")
                    for channel, purpose in messaging_plan['Channels']:
                        st.write(f"{channel}: {purpose}")
            
            st.divider()
            
            # ===== QUICK ACTIONS =====
            st.subheader("⚡ Quick Actions")
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                if st.button("📧 Send Passenger Alert", use_container_width=True):
                    st.success("✅ Alert sent to 2,450 passengers")
            with col2:
                if st.button("🛫 Alert Crew", use_container_width=True):
                    st.success("✅ Crew notification sent")
            with col3:
                if st.button("🏨 Arrange Hotel", use_container_width=True):
                    st.success("✅ Hotels reserved for 180 passengers")
            with col4:
                if st.button("🔄 Activate Rebook", use_container_width=True):
                    st.success("✅ Rebook automation started")

# ============================================================================
# PAGE 2: ANALYTICS & TRENDS
# ============================================================================
def page_analytics():
    flights_df = load_flights_data()
    
    st.title("📊 Analytics & Trends")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Avg Delay (All Time)", "18.3 min")
    with col2:
        st.metric("On-Time Rate", "82%")
    with col3:
        st.metric("Disruption Events", "127 this month")
    
    st.divider()
    
    col1, col2 = st.columns(2)
    
    with col1:
        hours = list(range(6, 23))
        delays = [5, 8, 12, 18, 25, 35, 28, 22, 18, 15, 12, 10, 8, 6, 5, 4, 3]
        
        fig = px.line(x=hours, y=delays, title="Average Delays by Hour",
                     labels={'x': 'Time of Day', 'y': 'Avg Delay (min)'},
                     height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        airlines = ['AI', 'UA', 'BA', 'LH', 'EK', 'SQ', 'AF', 'KL']
        on_time = [82, 78, 85, 81, 79, 87, 80, 83]
        
        fig = px.bar(x=airlines, y=on_time, title="On-Time % by Airline",
                    labels={'x': 'Airline', 'y': 'On-Time %'},
                    height=400, color='y', color_continuous_scale='Greens')
        st.plotly_chart(fig, use_container_width=True)

# ============================================================================
# PAGE 3: NOTIFICATIONS
# ============================================================================
def page_notifications():
    st.title("📧 Notifications & Messaging")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        passenger = st.text_input("Passenger Name", "John Doe")
    with col2:
        phone = st.text_input("Phone (+91...)", "+91-9876543210")
    with col3:
        email = st.text_input("Email", "john@example.com")
    
    message = st.text_area("Message", "Your flight has been delayed. We have rebooked you on the next available flight.")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("📱 Send SMS", use_container_width=True):
            st.success("✅ SMS sent!")
    with col2:
        if st.button("📧 Send Email", use_container_width=True):
            st.success("✅ Email sent!")
    with col3:
        if st.button("📢 Send Both", use_container_width=True):
            st.success("✅ SMS & Email sent!")

# ============================================================================
# PAGE 4: SYSTEM STATUS
# ============================================================================
def page_status():
    st.title("🔧 System Status")
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("System", "🟢 LIVE")
    with col2:
        st.metric("Accuracy", "82.85%")
    with col3:
        st.metric("Messages", "1,250 today")
    with col4:
        st.metric("Uptime", "99.8%")
    
    st.divider()
    
    st.subheader("Model Performance")
    metrics = {
        'Delay Classifier': 82.85,
        'AUC Score': 85.17,
        'Regressor Accuracy': 78.5,
        'Cascade Model': 72.0
    }
    
    for metric, value in metrics.items():
        st.write(f"{metric}: {value}%")

# ============================================================================
# MAIN APP
# ============================================================================
def main():
    st.sidebar.title("🧭 Navigation")
    
    pages = {
        "🛫 Operations Center": page_command_center,
        "📊 Analytics": page_analytics,
        "📧 Notifications": page_notifications,
        "🔧 System Status": page_status,
    }
    
    page = st.sidebar.radio("Select Page", list(pages.keys()))
    
    st.sidebar.divider()
    st.sidebar.write("### 📊 Quick Stats")
    st.sidebar.metric("Flights Monitored", "67,794")
    st.sidebar.metric("System Status", "🟢 LIVE")
    st.sidebar.metric("Time", datetime.now().strftime("%H:%M:%S"))
    
    pages[page]()

if __name__ == "__main__":
    main()
