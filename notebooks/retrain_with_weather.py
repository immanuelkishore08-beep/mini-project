#!/usr/bin/env python3
"""
RETRAIN FLIGHT DELAY MODEL WITH WEATHER & AIRLINE PROBLEM DATA
This script retrains the Random Forest models using:
- Weather delays (WeatherDelay)
- Carrier/Airline problems (Carrier_Delay)
- NAS delays
- Late aircraft delays
"""

import pandas as pd
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, mean_absolute_error, accuracy_score, roc_auc_score
import warnings
warnings.filterwarnings('ignore')

print("=" * 80)
print("🔄 RETRAINING FLIGHT DELAY MODEL WITH WEATHER & AIRLINE DATA")
print("=" * 80)

# ============================================================================
# STEP 1: LOAD RAW DATA
# ============================================================================
print("\n📥 STEP 1: Loading raw flight data...")
try:
    df = pd.read_csv('data/raw/flights.csv')
    print(f"✅ Loaded {len(df):,} flight records")
    print(f"   Columns: {list(df.columns)[:10]}...")
except Exception as e:
    print(f"❌ Error loading data: {e}")
    exit(1)

# ============================================================================
# STEP 2: DATA EXPLORATION & CLEANING
# ============================================================================
print("\n📊 STEP 2: Exploring data...")
print(f"   Shape: {df.shape}")
print(f"   Missing values:\n{df.isnull().sum()}")

# Check for weather and delay columns
weather_cols = ['WeatherDelay', 'Carrier_Delay', 'NAS_Delay', 'Security_Delay', 'Late_Aircraft_Delay']
print(f"\n   ⚠️ Delay component columns found: {[col for col in weather_cols if col in df.columns]}")

# ============================================================================
# STEP 3: FEATURE ENGINEERING WITH WEATHER & AIRLINE PROBLEMS
# ============================================================================
print("\n🔧 STEP 3: Feature engineering with weather & airline problems...")

# Create working copy
data = df.copy()

# Extract time features
data['dep_hour'] = pd.to_datetime(data['Scheduled_Departure'].astype(str).str.zfill(4), format='%H%M').dt.hour
data['day_of_week'] = data['DayOfWeek']
data['month'] = data['Month']
data['is_peak_hour'] = ((data['dep_hour'] >= 6) & (data['dep_hour'] <= 9)) | ((data['dep_hour'] >= 16) & (data['dep_hour'] <= 19)).astype(int)
data['is_night_flight'] = ((data['dep_hour'] >= 22) | (data['dep_hour'] <= 5)).astype(int)
data['is_weekend'] = (data['day_of_week'].isin([5, 6])).astype(int)

# Season encoding
def get_season(month):
    if month in [12, 1, 2]:
        return 'Winter'
    elif month in [3, 4, 5]:
        return 'Spring'
    elif month in [6, 7, 8]:
        return 'Summer'
    else:
        return 'Fall'

data['season'] = data['month'].apply(get_season)

# ===== WEATHER FEATURES =====
# Use historical weather delays as a proxy for weather conditions
data['has_weather_impact'] = (data['WeatherDelay'] > 0).astype(int)
data['weather_delay_level'] = pd.cut(data['WeatherDelay'], bins=[-1, 0, 5, 15, 30, 500], labels=['none', 'light', 'moderate', 'heavy', 'severe']).cat.codes
data['weather_severity'] = data['WeatherDelay'].clip(0, 60)  # Cap weather delay at 60 min for normalization

# ===== AIRLINE PROBLEM FEATURES =====
# Carrier/Airline specific delays
data['has_carrier_problem'] = (data['Carrier_Delay'] > 0).astype(int)
data['carrier_delay_level'] = pd.cut(data['Carrier_Delay'], bins=[-1, 0, 5, 15, 30, 500], labels=['none', 'light', 'moderate', 'heavy', 'severe']).cat.codes
data['carrier_severity'] = data['Carrier_Delay'].clip(0, 60)

# NAS delays (congestion/system issues)
data['has_nas_problem'] = (data['NAS_Delay'] > 0).astype(int)
data['nas_severity'] = data['NAS_Delay'].clip(0, 60)

# Late aircraft coming from previous flight
data['has_late_aircraft'] = (data['Late_Aircraft_Delay'] > 0).astype(int)
data['aircraft_delay'] = data['Late_Aircraft_Delay'].clip(0, 60)

# Airline-specific performance (OTP rate per carrier)
airline_stats = data.groupby('UniqueCarrier').agg({
    'Dep_Delay': ['mean', 'std'],
    'DepDel15': 'mean'
}).reset_index()
airline_stats.columns = ['UniqueCarrier', 'airline_avg_delay', 'airline_std_delay', 'airline_otp']
data = data.merge(airline_stats, on='UniqueCarrier', how='left')

print("✅ Features created:")
print("   - Time features (hour, day, month, season, peak, night, weekend)")
print("   - Weather features (weather_impact, weather_level, weather_severity)")
print("   - Airline features (carrier_problem, carrier_level, carrier_severity)")
print("   - System features (NAS_problem, late_aircraft)")
print("   - Composite features (airline_otp, airline_avg_delay)")

# ============================================================================
# STEP 4: LABEL ENCODING & PREPROCESSING
# ============================================================================
print("\n🔐 STEP 4: Label encoding & preprocessing...")

# Encode categorical variables
label_encoders = {}

for col in ['UniqueCarrier', 'Origin_Airport', 'season']:
    if col in data.columns:
        le = LabelEncoder()
        data[f'{col}_enc'] = le.fit_transform(data[col].astype(str))
        label_encoders[col] = le
        print(f"   ✅ Encoded {col}: {len(le.classes_)} unique values")

# Drop rows with missing key values
data = data.dropna(subset=['Dep_Delay', 'DepDel15'])
print(f"✅ After cleaning: {len(data):,} records remaining")

# ============================================================================
# STEP 5: PREPARE TRAINING DATA
# ============================================================================
print("\n📋 STEP 5: Preparing training data...")

# Features to use for modeling
feature_cols = [
    'dep_hour', 'day_of_week', 'month', 'is_peak_hour', 'is_night_flight', 'is_weekend',
    'Distance', 'UniqueCarrier_enc', 'Origin_Airport_enc', 'season_enc',
    # Weather features
    'has_weather_impact', 'weather_delay_level', 'weather_severity',
    # Airline problem features
    'has_carrier_problem', 'carrier_delay_level', 'carrier_severity',
    'has_nas_problem', 'nas_severity',
    'has_late_aircraft', 'aircraft_delay',
    # Composite features
    'airline_avg_delay', 'airline_std_delay', 'airline_otp'
]

# Remove any missing feature columns
feature_cols = [col for col in feature_cols if col in data.columns]
print(f"✅ Using {len(feature_cols)} features for training")
print(f"   Features: {feature_cols}")

# Prepare X and y
X = data[feature_cols].fillna(0)
y_regression = data['Dep_Delay'].values  # Continuous delay in minutes
y_classification = data['DepDel15'].values  # Binary: delay > 15 min

print(f"\n   Target variable (Regression): Dep_Delay")
print(f"   - Min: {y_regression.min():.0f} min,  Max: {y_regression.max():.0f} min")
print(f"   - Mean: {y_regression.mean():.1f} min, Median: {np.median(y_regression):.1f} min")
print(f"\n   Target variable (Classification): DepDel15 (> 15 min)")
print(f"   - Class distribution: {np.bincount(y_classification.astype(int))}")

# Split data
X_train, X_test, y_train_reg, y_test_reg, y_train_clf, y_test_clf = train_test_split(
    X, y_regression, y_classification, test_size=0.2, random_state=42
)
print(f"\n✅ Data split: {len(X_train):,} train, {len(X_test):,} test")

# ============================================================================
# STEP 6: SCALE FEATURES
# ============================================================================
print("\n📊 STEP 6: Scaling features...")
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)
print("✅ Features scaled (StandardScaler)")

# ============================================================================
# STEP 7: TRAIN CLASSIFIER (Binary: Delay > 15 min?)
# ============================================================================
print("\n🤖 STEP 7: Training Delay Classifier (predictions: Yes/No delay > 15 min)...")
print("   Training Random Forest Classifier with 100 trees...")

classifier = RandomForestClassifier(
    n_estimators=100,
    max_depth=15,
    min_samples_split=20,
    min_samples_leaf=10,
    random_state=42,
    n_jobs=-1,
    verbose=0
)
classifier.fit(X_train_scaled, y_train_clf)

# Evaluate classifier
y_pred_clf = classifier.predict(X_test_scaled)
y_pred_proba = classifier.predict_proba(X_test_scaled)[:, 1]

accuracy = accuracy_score(y_test_clf, y_pred_clf)
auc = roc_auc_score(y_test_clf, y_pred_proba)

print(f"\n   ✅ Classifier Training Results:")
print(f"   - Accuracy: {accuracy:.4f} ({accuracy*100:.2f}%)")
print(f"   - AUC Score: {auc:.4f}")
print(f"\n   Classification Report:")
print(classification_report(y_test_clf, y_pred_clf, target_names=['No Delay', 'Delay > 15 min']))

# Feature importance
feature_importance = pd.DataFrame({
    'feature': feature_cols,
    'importance': classifier.feature_importances_
}).sort_values('importance', ascending=False)

print(f"\n   Top 10 Important Features:")
for idx, row in feature_importance.head(10).iterrows():
    print(f"   {row['feature']:30s}: {row['importance']:.4f}")

# ============================================================================
# STEP 8: TRAIN REGRESSOR (Continuous: How many minutes delay?)
# ============================================================================
print("\n\n🤖 STEP 8: Training Delay Regressor (predictions: minutes of delay)...")
print("   Training Random Forest Regressor with 100 trees...")

regressor = RandomForestRegressor(
    n_estimators=100,
    max_depth=15,
    min_samples_split=20,
    min_samples_leaf=10,
    random_state=42,
    n_jobs=-1,
    verbose=0
)
regressor.fit(X_train_scaled, y_train_reg)

# Evaluate regressor
y_pred_reg = regressor.predict(X_test_scaled)
mae = mean_absolute_error(y_test_reg, y_pred_reg)

print(f"\n   ✅ Regressor Training Results:")
print(f"   - Mean Absolute Error (MAE): {mae:.2f} minutes")
print(f"   - Test set y_test: min={y_test_reg.min():.0f}, max={y_test_reg.max():.0f}, mean={y_test_reg.mean():.1f}")
print(f"   - Predictions: min={y_pred_reg.min():.0f}, max={y_pred_reg.max():.0f}, mean={y_pred_reg.mean():.1f}")

# Feature importance
feature_importance_reg = pd.DataFrame({
    'feature': feature_cols,
    'importance': regressor.feature_importances_
}).sort_values('importance', ascending=False)

print(f"\n   Top 10 Important Features:")
for idx, row in feature_importance_reg.head(10).iterrows():
    print(f"   {row['feature']:30s}: {row['importance']:.4f}")

# ============================================================================
# STEP 9: SAVE MODELS & METADATA
# ============================================================================
print("\n\n💾 STEP 9: Saving retrained models & metadata...")

# Save models
joblib.dump(classifier, 'models/weather_rf_classifier.joblib')
joblib.dump(regressor, 'models/weather_rf_regressor.joblib')
joblib.dump(scaler, 'models/weather_scaler.joblib')
joblib.dump(feature_cols, 'models/weather_feature_cols.joblib')
joblib.dump(label_encoders, 'models/weather_label_encoders.joblib')

print("✅ Models saved:")
print("   - models/weather_rf_classifier.joblib")
print("   - models/weather_rf_regressor.joblib")
print("   - models/weather_scaler.joblib")
print("   - models/weather_feature_cols.joblib")
print("   - models/weather_label_encoders.joblib")

# Save model summary
summary = {
    'classifier_accuracy': float(accuracy),
    'classifier_auc': float(auc),
    'regressor_mae': float(mae),
    'num_features': len(feature_cols),
    'feature_cols': feature_cols,
    'training_records': len(X_train),
    'test_records': len(X_test),
    'weather_features': [
        'has_weather_impact', 'weather_delay_level', 'weather_severity'
    ],
    'airline_features': [
        'has_carrier_problem', 'carrier_delay_level', 'carrier_severity',
        'airline_avg_delay', 'airline_otp'
    ],
    'note': 'Retrained with weather data + airline problem data'
}

joblib.dump(summary, 'models/weather_model_summary.joblib')
print("   - models/weather_model_summary.joblib")

# ============================================================================
# STEP 10: SUCCESS SUMMARY
# ============================================================================
print("\n" + "=" * 80)
print("✅ MODEL RETRAINING COMPLETE!")
print("=" * 80)
print(f"\n📈 NEW MODEL PERFORMANCE:")
print(f"   Classifier Accuracy: {accuracy*100:.2f}%")
print(f"   Classifier AUC: {auc:.4f}")
print(f"   Regressor MAE: {mae:.2f} minutes")
print(f"\n🎯 IMPROVEMENTS:")
print(f"   ✅ Added weather delay features (WeatherDelay from raw data)")
print(f"   ✅ Added airline problem features (Carrier_Delay, NAS_Delay)")
print(f"   ✅ Added late aircraft impact features")
print(f"   ✅ Added airline-specific OTP rates")
print(f"   ✅ Total features: {len(feature_cols)}")
print(f"\n📊 TOP WEATHER/AIRLINE FEATURES:")
top_features = feature_importance.head(15)
for idx, row in top_features.iterrows():
    if any(x in row['feature'] for x in ['weather', 'carrier', 'nas', 'aircraft', 'airline', 'delay']):
        print(f"   {row['feature']:30s}: {row['importance']:.4f} ⭐")

print("\n" + "=" * 80)
print("Next: Update dashboard to use weather_rf_classifier & weather_rf_regressor models")
print("=" * 80)
