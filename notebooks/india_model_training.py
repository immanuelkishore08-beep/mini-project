"""
India Airline Delay Prediction - Model Training
Trains RF Classifier + RF Regressor on Indian domestic flight data
"""

import pandas as pd
import numpy as np
import joblib
import os
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor, GradientBoostingClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (accuracy_score, classification_report,
                             mean_absolute_error, r2_score,
                             roc_auc_score, confusion_matrix)
import warnings
warnings.filterwarnings('ignore')

print("=" * 60)
print("INDIA FLIGHT DELAY PREDICTION - MODEL TRAINING")
print("=" * 60)

# --------------------------------------------------------------
# 1. LOAD PROCESSED DATA
# --------------------------------------------------------------
print("\n[1] Loading processed Indian flight data...")
df = pd.read_csv('data/processed/india_flights_processed.csv')
print(f"  Records: {len(df):,}")
print(f"  Delay rate: {df['is_delayed_15'].mean()*100:.1f}%")

FEATURE_COLS = joblib.load('models/india_feature_cols.joblib')
X = df[FEATURE_COLS].values
y_clf = df['is_delayed_15'].values
y_reg = df['dep_delay_min'].values

# --------------------------------------------------------------
# 2. TRAIN / TEST SPLIT
# --------------------------------------------------------------
print("\n[2] Splitting data...")
X_train, X_test, yc_train, yc_test, yr_train, yr_test = train_test_split(
    X, y_clf, y_reg, test_size=0.2, random_state=42, stratify=y_clf
)
print(f"  Train: {len(X_train):,}  |  Test: {len(X_test):,}")

# --------------------------------------------------------------
# 3. SCALE FEATURES
# --------------------------------------------------------------
print("\n[3] Scaling features...")
scaler = StandardScaler()
X_train_sc = scaler.fit_transform(X_train)
X_test_sc  = scaler.transform(X_test)

# --------------------------------------------------------------
# 4. CLASSIFIER  (is_delayed_15)
# --------------------------------------------------------------
print("\n[4] Training Random Forest Classifier...")
clf = RandomForestClassifier(
    n_estimators=200,
    max_depth=15,
    min_samples_split=10,
    min_samples_leaf=5,
    class_weight='balanced',
    n_jobs=-1,
    random_state=42
)
clf.fit(X_train_sc, yc_train)
yc_pred = clf.predict(X_test_sc)
yc_proba = clf.predict_proba(X_test_sc)[:, 1]

acc = accuracy_score(yc_test, yc_pred)
auc = roc_auc_score(yc_test, yc_proba)
print(f"  Accuracy : {acc*100:.2f}%")
print(f"  ROC-AUC  : {auc:.4f}")
print("\n  Classification Report:")
print(classification_report(yc_test, yc_pred, target_names=['On-Time', 'Delayed']))

print("  Confusion Matrix:")
cm = confusion_matrix(yc_test, yc_pred)
print(f"  TN={cm[0,0]}  FP={cm[0,1]}")
print(f"  FN={cm[1,0]}  TP={cm[1,1]}")

# Feature importances
feat_imp = pd.DataFrame({
    'feature': FEATURE_COLS,
    'importance': clf.feature_importances_
}).sort_values('importance', ascending=False)
print("\n  Top 8 Feature Importances:")
print(feat_imp.head(8).to_string(index=False))

# --------------------------------------------------------------
# 5. REGRESSOR  (dep_delay_min)
# --------------------------------------------------------------
print("\n[5] Training Random Forest Regressor...")
reg = RandomForestRegressor(
    n_estimators=200,
    max_depth=15,
    min_samples_split=10,
    min_samples_leaf=5,
    n_jobs=-1,
    random_state=42
)
reg.fit(X_train_sc, yr_train)
yr_pred = reg.predict(X_test_sc)

mae = mean_absolute_error(yr_test, yr_pred)
r2  = r2_score(yr_test, yr_pred)
print(f"  MAE: {mae:.2f} minutes")
print(f"  R²:  {r2:.4f}")

# Per-bucket accuracy
buckets = [(0,15,'On-Time'), (15,30,'Slight (15-30)'),
           (30,60,'Moderate (30-60)'), (60,999,'Major (60+)')]
print("\n  Delay Bucket Analysis:")
for lo, hi, label in buckets:
    mask = (yr_test >= lo) & (yr_test < hi)
    if mask.sum() > 0:
        bucket_mae = mean_absolute_error(yr_test[mask], yr_pred[mask])
        print(f"  {label:22s}: n={mask.sum():5d}  MAE={bucket_mae:.1f} min")

# --------------------------------------------------------------
# 6. SAVE MODELS
# --------------------------------------------------------------
print("\n[6] Saving models...")
joblib.dump(clf,    'models/india_rf_classifier.joblib')
joblib.dump(reg,    'models/india_rf_regressor.joblib')
joblib.dump(scaler, 'models/india_scaler.joblib')

print("  Saved: models/india_rf_classifier.joblib")
print("  Saved: models/india_rf_regressor.joblib")
print("  Saved: models/india_scaler.joblib")

# --------------------------------------------------------------
# 7. SAVE PERFORMANCE SUMMARY
# --------------------------------------------------------------
summary = {
    'classifier_accuracy': round(acc * 100, 2),
    'classifier_auc':      round(auc, 4),
    'regressor_mae':       round(mae, 2),
    'regressor_r2':        round(r2, 4),
    'train_samples':       len(X_train),
    'test_samples':        len(X_test),
    'delay_rate_pct':      round(df['is_delayed_15'].mean() * 100, 1),
    'top_features':        feat_imp.head(5)['feature'].tolist()
}
joblib.dump(summary, 'models/india_model_summary.joblib')
print("\n  Saved: models/india_model_summary.joblib")

print("\n" + "=" * 60)
print(f"TRAINING COMPLETE")
print(f"  Classifier Accuracy : {acc*100:.2f}%")
print(f"  Classifier AUC      : {auc:.4f}")
print(f"  Regressor MAE       : {mae:.2f} min")
print("=" * 60)
