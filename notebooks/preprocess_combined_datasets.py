"""
Comprehensive preprocessing for combined flight datasets and passenger satisfaction data.
Cleans, encodes, scales, and prepares all datasets for modeling.
"""

import os
import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler, LabelEncoder
import joblib

BASE = os.path.dirname(os.path.dirname(__file__))
DATA_RAW = os.path.join(BASE, 'data/raw')
DATA_PROC = os.path.join(BASE, 'data/processed')
os.makedirs(DATA_PROC, exist_ok=True)

print("=" * 70)
print("PREPROCESSING: COMBINED FLIGHT DATASETS")
print("=" * 70)

# ============================================================================
# 1. COMBINED FLIGHTS DATA
# ============================================================================
combined_flights_path = os.path.join(DATA_PROC, 'combined_flights_training.csv')
if os.path.exists(combined_flights_path):
    print(f"\n[1/3] Loading combined flights: {combined_flights_path}")
    df_flights = pd.read_csv(combined_flights_path, low_memory=False)
    print(f"      Shape: {df_flights.shape}")
    print(f"      Columns: {list(df_flights.columns)}")
    
    # Strip whitespace from column names
    df_flights.columns = df_flights.columns.str.strip()
    
    # Check for missing values
    print(f"\n      Missing values:")
    missing = df_flights.isnull().sum()
    if missing.sum() > 0:
        print(missing[missing > 0])
    else:
        print("      None")
    
    # Fill any missing numerical columns with 0 or median
    numerical_cols = df_flights.select_dtypes(include=[np.number]).columns
    for col in numerical_cols:
        if df_flights[col].isnull().any():
            df_flights[col].fillna(df_flights[col].median(), inplace=True)
    
    # Ensure target columns exist and are numeric
    if 'is_delayed_15' in df_flights.columns:
        df_flights['is_delayed_15'] = pd.to_numeric(df_flights['is_delayed_15'], errors='coerce').fillna(0).astype(int)
    if 'dep_delay_min' in df_flights.columns:
        df_flights['dep_delay_min'] = pd.to_numeric(df_flights['dep_delay_min'], errors='coerce').fillna(0)
    
    # Save cleaned version
    output_path = os.path.join(DATA_PROC, 'combined_flights_cleaned.csv')
    df_flights.to_csv(output_path, index=False)
    print(f"\n✓ Saved cleaned combined flights: {output_path}")
    
else:
    print(f"✗ Combined flights file not found: {combined_flights_path}")
    df_flights = None

# ============================================================================
# 2. PASSENGER SATISFACTION DATA
# ============================================================================
print(f"\n[2/3] Preprocessing passenger satisfaction data")

satisfaction_train_path = os.path.join(DATA_RAW, 'satisfaction_train.csv')
satisfaction_test_path = os.path.join(DATA_RAW, 'satisfaction_test.csv')

if os.path.exists(satisfaction_train_path) and os.path.exists(satisfaction_test_path):
    df_sat_train = pd.read_csv(satisfaction_train_path)
    df_sat_test = pd.read_csv(satisfaction_test_path)
    
    print(f"      Train shape: {df_sat_train.shape}, Test shape: {df_sat_test.shape}")
    
    # Strip column names
    df_sat_train.columns = df_sat_train.columns.str.strip()
    df_sat_test.columns = df_sat_test.columns.str.strip()
    
    # Drop ID columns
    id_cols = [c for c in ['Unnamed: 0', 'id', 'ID'] if c in df_sat_train.columns]
    df_sat_train.drop(columns=id_cols, inplace=True, errors='ignore')
    df_sat_test.drop(columns=id_cols, inplace=True, errors='ignore')
    
    # Handle 'Arrival Delay in Minutes' - fill NaNs with median
    for df in [df_sat_train, df_sat_test]:
        if 'Arrival Delay in Minutes' in df.columns:
            df['Arrival Delay in Minutes'].fillna(df['Arrival Delay in Minutes'].median(), inplace=True)
    
    # Encode categorical variables
    cat_cols = ['Gender', 'Customer Type', 'Type of Travel', 'Class']
    label_encoders = {}
    
    for col in cat_cols:
        if col in df_sat_train.columns:
            le = LabelEncoder()
            df_sat_train[col] = le.fit_transform(df_sat_train[col].astype(str))
            df_sat_test[col] = le.transform(df_sat_test[col].astype(str))
            label_encoders[col] = le
    
    # Encode target
    if 'satisfaction' in df_sat_train.columns:
        le_target = LabelEncoder()
        df_sat_train['satisfaction'] = le_target.fit_transform(df_sat_train['satisfaction'].astype(str))
        df_sat_test['satisfaction'] = le_target.transform(df_sat_test['satisfaction'].astype(str))
        label_encoders['satisfaction'] = le_target
        print(f"      Target mapping: {dict(zip(le_target.classes_, le_target.transform(le_target.classes_)))}")
    
    # Scale numerical columns
    num_cols = ['Age', 'Flight Distance', 'Departure Delay in Minutes', 'Arrival Delay in Minutes']
    num_cols = [c for c in num_cols if c in df_sat_train.columns]
    
    if num_cols:
        scaler_sat = StandardScaler()
        df_sat_train[num_cols] = scaler_sat.fit_transform(df_sat_train[num_cols])
        df_sat_test[num_cols] = scaler_sat.transform(df_sat_test[num_cols])
        joblib.dump(scaler_sat, os.path.join(BASE, 'models/satisfaction_scaler.joblib'))
    
    # Save encoders
    joblib.dump(label_encoders, os.path.join(BASE, 'models/satisfaction_label_encoders.joblib'))
    
    # Save processed data
    train_out = os.path.join(DATA_PROC, 'satisfaction_train_processed.csv')
    test_out = os.path.join(DATA_PROC, 'satisfaction_test_processed.csv')
    df_sat_train.to_csv(train_out, index=False)
    df_sat_test.to_csv(test_out, index=False)
    
    print(f"✓ Saved processed satisfaction train: {train_out}")
    print(f"✓ Saved processed satisfaction test: {test_out}")
    print(f"✓ Saved encoders & scaler to models/")
    
else:
    print(f"✗ Satisfaction files not found")

# ============================================================================
# 3. ROUTES DATA
# ============================================================================
print(f"\n[3/3] Cleaning routes data")

routes_path = os.path.join(DATA_RAW, 'routes.csv')
if os.path.exists(routes_path):
    df_routes = pd.read_csv(routes_path)
    print(f"      Shape: {df_routes.shape}")
    
    # Strip whitespace
    df_routes.columns = df_routes.columns.str.strip()
    
    # Replace \N with NaN
    df_routes = df_routes.replace(r'\\N', np.nan, regex=True)
    
    # Keep only valid routes
    id_cols = [c for c in df_routes.columns if 'airport id' in c.lower()]
    if id_cols:
        df_routes.dropna(subset=id_cols, inplace=True)
    
    # Save cleaned
    output_path = os.path.join(DATA_PROC, 'routes_cleaned.csv')
    df_routes.to_csv(output_path, index=False)
    print(f"✓ Saved cleaned routes: {output_path}")
else:
    print(f"✗ Routes file not found")

# ============================================================================
# SUMMARY
# ============================================================================
print(f"\n{'=' * 70}")
print("PREPROCESSING COMPLETE")
print(f"{'=' * 70}")
print("\nProcessed datasets saved to: data/processed/")
print("  ✓ combined_flights_cleaned.csv")
print("  ✓ satisfaction_train_processed.csv")
print("  ✓ satisfaction_test_processed.csv")
print("  ✓ routes_cleaned.csv")
print("\nEncoders & scalers saved to: models/")
print("  ✓ satisfaction_label_encoders.joblib")
print("  ✓ satisfaction_scaler.joblib")
