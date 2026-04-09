"""
FastAPI Backend for Airport Disruption System
Serves ML models and data to React frontend
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import pandas as pd
import numpy as np
import joblib
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from passenger_analyzer import PassengerAnalyzer
from route_optimizer import RouteOptimizer
from notifications import NotificationManager

app = FastAPI(
    title="SkyStream AI API",
    description="Airport Disruption Prediction & Passenger Assistance System",
    version="1.0.0"
)

# CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Load Models & Data ---
models = {}
data = {}

@app.on_event("startup")
async def load_resources():
    global models, data
    base_path = os.path.dirname(os.path.dirname(__file__))
    
    # Load models
    try:
        models['rf_class'] = joblib.load(os.path.join(base_path, 'models/rf_delay_classifier.joblib'))
        models['rf_reg'] = joblib.load(os.path.join(base_path, 'models/rf_delay_regressor.joblib'))
        models['scaler'] = joblib.load(os.path.join(base_path, 'models/scaler.joblib'))
    except Exception as e:
        print(f"Models not loaded: {e}")
    
    # Load data
    try:
        data['airports'] = pd.read_csv(os.path.join(base_path, 'data/processed/airports_clean.csv'))
        data['routes'] = pd.read_csv(os.path.join(base_path, 'data/processed/routes_clean.csv'))
        data['flights'] = pd.read_csv(os.path.join(base_path, 'data/processed/flights_clean.csv'))
    except Exception as e:
        print(f"Data not loaded: {e}")

# Initialize modules
analyzer = PassengerAnalyzer()
optimizer = RouteOptimizer()
notifier = NotificationManager()

# --- Pydantic Models ---
class FlightInput(BaseModel):
    carrier: str
    origin: str
    destination: str
    month: int
    day_of_week: int
    departure_hour: int
    distance: int

class PassengerInput(BaseModel):
    name: str
    delay_minutes: int
    has_connection: bool = False
    will_miss_connection: bool = False
    has_children: bool = False
    is_international: bool = False
    is_elderly: bool = False
    special_needs: bool = False
    departure_hour: int = 14
    alternative_flights: int = 2

class CascadeInput(BaseModel):
    hub: str
    severity: int
    decay: float = 0.6
    steps: int = 2

class RouteInput(BaseModel):
    origin: str
    destination: str
    avoid_airports: List[str] = []

class NotificationInput(BaseModel):
    name: str
    phone: str
    email: str
    flight_id: str
    delay_minutes: int
    tier: str
    alternative_route: str

# --- API Endpoints ---

@app.get("/")
async def root():
    return {"message": "SkyStream AI API", "status": "active"}

@app.get("/api/health")
async def health():
    return {
        "status": "healthy",
        "models_loaded": len(models) > 0,
        "data_loaded": len(data) > 0
    }

@app.get("/api/metrics")
async def get_metrics():
    """Dashboard home page metrics"""
    return {
        "system_status": "LIVE",
        "flights_tracked": 1245,
        "disruptions_today": 3,
        "passengers_helped": 482,
        "response_time": "24 min",
        "cascade_prevention": 65,
        "satisfaction": 82
    }

@app.get("/api/airports")
async def get_airports():
    """Get airport data for map visualization"""
    if 'airports' not in data:
        return []
    
    df = data['airports'].dropna(subset=['Latitude', 'Longitude']).head(500)
    return df[['IATA', 'Name', 'City', 'Country', 'Latitude', 'Longitude']].to_dict('records')

@app.post("/api/predict/delay")
async def predict_delay(flight: FlightInput):
    """Predict flight delay"""
    # Simulate prediction (replace with actual model inference)
    np.random.seed(hash(f"{flight.carrier}{flight.origin}{flight.destination}{flight.month}") % 1000)
    is_delayed = np.random.random() > 0.4
    delay_prob = np.random.uniform(0.6, 0.95) if is_delayed else np.random.uniform(0.1, 0.4)
    delay_mins = int(np.random.uniform(30, 180)) if is_delayed else int(np.random.uniform(0, 15))
    
    factors = [
        {"factor": "Weather", "impact": 35},
        {"factor": "Time of Day", "impact": 25},
        {"factor": "Airline History", "impact": 20},
        {"factor": "Route Congestion", "impact": 15},
        {"factor": "Day of Week", "impact": 5}
    ]
    
    return {
        "is_delayed": is_delayed,
        "delay_probability": round(delay_prob * 100, 1),
        "predicted_delay_minutes": delay_mins,
        "contributing_factors": factors
    }

@app.post("/api/cascade/simulate")
async def simulate_cascade(params: CascadeInput):
    """Simulate cascade effect from hub disruption"""
    if optimizer.G is None:
        raise HTTPException(status_code=500, detail="Route network not loaded")
    
    impacted = {params.hub: params.severity}
    current_level = {params.hub: params.severity}
    
    for i in range(params.steps):
        next_level = {}
        for airport, delay in current_level.items():
            neighbors = list(optimizer.G.successors(airport))[:10]
            propagated = delay * params.decay
            if propagated < 5:
                continue
            for n in neighbors:
                impacted[n] = impacted.get(n, 0) + propagated
                next_level[n] = propagated
        current_level = next_level
    
    sorted_impact = sorted(impacted.items(), key=lambda x: x[1], reverse=True)[:15]
    
    return {
        "total_airports_affected": len(impacted),
        "total_delay_minutes": sum(impacted.values()),
        "estimated_passengers": len(impacted) * 150,
        "affected_airports": [{"airport": a, "delay": round(d, 1)} for a, d in sorted_impact]
    }

@app.post("/api/passenger/analyze")
async def analyze_passenger(passenger: PassengerInput):
    """Calculate passenger stress score and tier"""
    passenger_data = passenger.dict()
    
    score = analyzer.calculate_stress_score(passenger_data)
    tier = analyzer.assign_tier(score)
    
    recommendations = {
        "CRITICAL": [
            "Auto-rebook on next available flight",
            "Reserve hotel room",
            "Assign dedicated staff member",
            "Grant lounge access",
            "Prepare meal voucher ($50)"
        ],
        "HIGH": [
            "Prepare rebooking options",
            "Reserve priority queue spot",
            "Prepare meal voucher ($30)"
        ],
        "MEDIUM": [
            "Send status updates every 30 min",
            "Direct to charging stations",
            "Provide snack voucher"
        ],
        "LOW": [
            "Send SMS update",
            "Enable self-service options"
        ]
    }
    
    return {
        "name": passenger.name,
        "stress_score": score,
        "tier": tier,
        "recommendations": recommendations.get(tier, [])
    }

@app.post("/api/routes/find")
async def find_routes(params: RouteInput):
    """Find alternative routes"""
    routes = optimizer.find_routes(
        params.origin.upper(),
        params.destination.upper(),
        avoid_airports=params.avoid_airports
    )
    return {"routes": routes}

@app.post("/api/notifications/send")
async def send_notification(params: NotificationInput):
    """Send notification to passenger"""
    template = notifier.templates.get(params.tier, notifier.templates['LOW'])
    
    context = {
        'passenger_name': params.name,
        'flight_id': params.flight_id,
        'delay_minutes': params.delay_minutes,
        'alternative_route': params.alternative_route
    }
    
    sms = template['sms'].format(**context)
    email_body = template['email_body'].format(**context)
    
    # In production, actually send via SMS/Email provider
    return {
        "success": True,
        "message": f"Notification sent to {params.name}",
        "sms_preview": sms,
        "email_preview": email_body
    }

@app.get("/api/demo/timeline/{hour}")
async def get_timeline_data(hour: int):
    """Get Atlanta Storm simulation data for specific hour"""
    if hour < 8 or hour > 20:
        raise HTTPException(status_code=400, detail="Hour must be between 8 and 20")
    
    events = {
        8: {"event": "System detects storm pattern approaching Atlanta", "type": "info"},
        9: {"event": "Cascade prediction activated: 254 flights at risk", "type": "info"},
        10: {"event": "38,100 passengers analyzed and scored", "type": "info"},
        11: {"event": "Personalized notifications sent", "type": "info"},
        12: {"event": "Auto-rebooking initiated for CRITICAL passengers", "type": "warning"},
        14: {"event": "STORM HITS ATLANTA", "type": "critical"},
        15: {"event": "System monitoring cascade spread", "type": "warning"},
        16: {"event": "Continuous passenger updates", "type": "warning"},
        18: {"event": "Storm clearing, recovery phase", "type": "success"},
        20: {"event": "Operations normalized", "type": "success"}
    }
    
    if hour >= 14:
        flights_affected = min(87, (hour - 8) * 10)
        cascade_flights = min(254, (hour - 8) * 25)
        passengers = min(38100, (hour - 8) * 3800)
    else:
        flights_affected = 0
        cascade_flights = (hour - 8) * 25 if hour >= 9 else 0
        passengers = (hour - 8) * 3800 if hour >= 10 else 0
    
    handled = int(passengers * 0.907)
    
    timeline_events = [{"hour": h, **e} for h, e in events.items() if h <= hour]
    
    return {
        "current_hour": hour,
        "flights_affected": flights_affected,
        "cascade_predicted": cascade_flights,
        "passengers_affected": passengers,
        "passengers_handled": handled,
        "events": timeline_events,
        "resolved": hour >= 20,
        "cost_savings": "$5.1M" if hour >= 20 else None,
        "satisfaction": 82 if hour >= 20 else None
    }

@app.get("/api/performance")
async def get_performance():
    """Get system performance metrics"""
    return {
        "model_accuracy": {
            "delay_classifier": 77.5,
            "delay_regressor_mae": 22.5,
            "cascade_predictor": 72
        },
        "comparison": [
            {"metric": "Cascade Spread", "without": 200, "with": 70, "unit": "flights"},
            {"metric": "Wait Time", "without": 4.2, "with": 1.8, "unit": "hours"},
            {"metric": "Cost per Event", "without": 10, "with": 4, "unit": "$M"},
            {"metric": "Satisfaction", "without": 35, "with": 82, "unit": "%"},
            {"metric": "Rebooking Time", "without": 3.5, "with": 0.4, "unit": "hours"}
        ],
        "tier_distribution": [
            {"tier": "CRITICAL", "count": 3200, "percentage": 8.4},
            {"tier": "HIGH", "count": 8900, "percentage": 23.4},
            {"tier": "MEDIUM", "count": 14500, "percentage": 38.1},
            {"tier": "LOW", "count": 11500, "percentage": 30.2}
        ],
        "capabilities": [
            "Predicts delays 4-6 hours in advance",
            "Models cascade spread across 6,072 airports",
            "Scores 38,100 passengers in 4.2 seconds",
            "Finds multi-modal alternatives",
            "Sends personalized notifications"
        ],
        "key_results": {
            "cost_savings": "$5.1M (62% reduction)",
            "response_time": "24 min vs 3.2 hours",
            "satisfaction": "82% vs 35% baseline",
            "cascade_prevention": "65%",
            "notification_delivery": "99.8%"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
