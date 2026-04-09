"""
Train delay prediction models on combined cleaned datasets.
Produces classifier (is_delayed_15) and regressor (dep_delay_min) models.
"""

import os
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import accuracy_score, roc_auc_score, mean_absolute_error, r2_score

BASE = os.path.dirname(os.path.dirname(__file__))
DATA_PATH = os.path.join(BASE, 'data/processed/combined_flights_cleaned.csv')
MODELS_DIR = os.path.join(BASE, 'models')

print("=" * 70)
print("TRAINING: Combined Flight Delay Models")
print("=" * 70)

# Load data
print(f"\nLoading: {DATA_PATH}")
df = pd.read_csv(DATA_PATH, low_memory=False)
print(f"Shape: {df.shape}")
print(f"Columns: {list(df.columns)}\n")

# Check for feature columns and targets
required_cols = ['is_delayed_15', 'dep_delay_min']
missing = [c for c in required_cols if c not in df.columns]
if missing:
    print(f"✗ Missing columns: {missing}")
    exit(1)

# Load previously saved feature columns (from combined model training)
feature_cols_path = os.path.join(MODELS_DIR, 'combined_feature_cols.joblib')
if os.path.exists(feature_cols_path):
    feature_cols = joblib.load(feature_cols_path)
    print(f"Loaded feature columns: {feature_cols}")
else:
    # Fallback: infer numeric columns (excluding targets)
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    feature_cols = [c for c in numeric_cols if c not in required_cols]
    print(f"Inferred feature columns: {feature_cols}")

# Validate features exist
missing_features = [c for c in feature_cols if c not in df.columns]
if missing_features:
    print(f"✗ Missing features: {missing_features}")
    print(f"Available columns: {list(df.columns)}")
    exit(1)

# Sample data for efficiency (stratified to preserve delay rate)
print(f"\nDownsampling for training efficiency...")
sample_size = min(500000, len(df))  # Max 500K samples

if len(df) > sample_size:
    # Use stratified sampling
    from sklearn.utils import shuffle
    delayed = df[df['is_delayed_15'] == 1].sample(frac=sample_size/len(df), random_state=42)
    not_delayed = df[df['is_delayed_15'] == 0].sample(frac=sample_size/len(df), random_state=42)
    df_sampled = pd.concat([delayed, not_delayed]).sample(frac=1, random_state=42)
else:
    df_sampled = df.copy()

X = df_sampled[feature_cols].values
y_cls = df_sampled['is_delayed_15'].values
y_reg = df_sampled['dep_delay_min'].values

print(f"\nData Summary:")
print(f"  Full dataset: {len(df):,}")
print(f"  Training sample: {len(df_sampled):,}")
print(f"  Features: {len(feature_cols)}")
print(f"  Delay rate: {y_cls.mean()*100:.2f}%")
print(f"  Avg delay: {y_reg[y_cls==1].mean() if y_cls.sum() > 0 else 0:.2f} min")

# Split data
X_train, X_test, yc_train, yc_test, yr_train, yr_test = train_test_split(
    X, y_cls, y_reg,
    test_size=0.2,
    random_state=42,
    stratify=y_cls
)

print(f"\nTrain/Test split:")
print(f"  Train: {len(X_train):,} | Test: {len(X_test):,}")

# Scale features
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

# ============================================================================
# CLASSIFIER
# ============================================================================
print("\n" + "=" * 70)
print("CLASSIFIER (is_delayed_15)")
print("=" * 70)

clf = RandomForestClassifier(
    n_estimators=100,
    max_depth=15,
    min_samples_split=15,
    min_samples_leaf=8,
    class_weight='balanced_subsample',
    max_features='sqrt',
    n_jobs=-1,
    random_state=42
)

print("\nTraining classifier...")
clf.fit(X_train_scaled, yc_train)

yc_pred = clf.predict(X_test_scaled)
yc_prob = clf.predict_proba(X_test_scaled)[:, 1]

acc = accuracy_score(yc_test, yc_pred)
auc = roc_auc_score(yc_test, yc_prob)

print(f"\n✓ Accuracy: {acc*100:.2f}%")
print(f"✓ AUC:      {auc:.4f}")

# Feature importance
feature_importance = sorted(
    zip(feature_cols, clf.feature_importances_),
    key=lambda x: x[1],
    reverse=True
)[:10]
print(f"\nTop 10 Features:")
for i, (feat, imp) in enumerate(feature_importance, 1):
    print(f"  {i}. {feat}: {imp:.4f}")

# ============================================================================
# REGRESSOR
# ============================================================================
print("\n" + "=" * 70)
print("REGRESSOR (dep_delay_min)")
print("=" * 70)

reg = RandomForestRegressor(
    n_estimators=100,
    max_depth=15,
    min_samples_split=15,
    min_samples_leaf=8,
    max_features='sqrt',
    n_jobs=-1,
    random_state=42
)

print("\nTraining regressor...")
reg.fit(X_train_scaled, yr_train)

yr_pred = reg.predict(X_test_scaled)

mae = mean_absolute_error(yr_test, yr_pred)
r2 = r2_score(yr_test, yr_pred)

print(f"\n✓ MAE: {mae:.2f} minutes")
print(f"✓ R²:  {r2:.4f}")

# ============================================================================
# SAVE MODELS & ARTIFACTS
# ============================================================================
print("\n" + "=" * 70)
print("SAVING MODELS")
print("=" * 70)

clf_path = os.path.join(MODELS_DIR, 'combined_rf_classifier.joblib')
reg_path = os.path.join(MODELS_DIR, 'combined_rf_regressor.joblib')
scaler_path = os.path.join(MODELS_DIR, 'combined_scaler.joblib')

joblib.dump(clf, clf_path)
joblib.dump(reg, reg_path)
joblib.dump(scaler, scaler_path)

print(f"\n✓ Classifier: {clf_path}")
print(f"✓ Regressor:  {reg_path}")
print(f"✓ Scaler:     {scaler_path}")

# Save model summary
summary = {
    'classifier_accuracy': round(float(acc*100), 2),
    'classifier_auc': round(float(auc), 4),
    'regressor_mae': round(float(mae), 2),
    'regressor_r2': round(float(r2), 4),
    'train_samples': int(len(X_train)),
    'test_samples': int(len(X_test)),
    'total_samples': int(len(df)),
    'num_features': int(len(feature_cols)),
    'feature_cols': feature_cols,
    'delay_rate_pct': round(float(y_cls.mean()*100), 2),
}

summary_path = os.path.join(MODELS_DIR, 'combined_model_summary.joblib')
joblib.dump(summary, summary_path)
print(f"✓ Summary:    {summary_path}")

# ============================================================================
# FINAL SUMMARY
# ============================================================================
print("\n" + "=" * 70)
print("TRAINING COMPLETE")
print("=" * 70)
print(f"""
Classifier Performance:
  Accuracy: {summary['classifier_accuracy']}%
  AUC:      {summary['classifier_auc']}

Regressor Performance:
  MAE:      {summary['regressor_mae']} min
  R²:       {summary['regressor_r2']}

Data Summary:
  Total samples:  {summary['total_samples']:,}
  Train samples:  {summary['train_samples']:,}
  Test samples:   {summary['test_samples']:,}
  Delay rate:     {summary['delay_rate_pct']}%
  Features:       {summary['num_features']}

Models ready for deployment!
""")
