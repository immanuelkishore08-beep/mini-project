"""
Train combined delay prediction models on full merged dataset (5.89M rows).
Uses HistGradientBoosting (histogram-based gradient boosting) — designed for
large datasets, trains in minutes vs hours for RandomForest.

Input : data/processed/combined_flights_training.csv
Output: models/combined_rf_classifier.joblib
        models/combined_rf_regressor.joblib
        models/combined_scaler.joblib
        models/combined_model_summary.joblib
"""

import os, time
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.metrics import accuracy_score, roc_auc_score, mean_absolute_error, r2_score

BASE = os.path.dirname(os.path.dirname(__file__))
DATA = os.path.join(BASE, 'data/processed/combined_flights_training.csv')
FEATURES = os.path.join(BASE, 'models/combined_feature_cols.joblib')

OUT_CLF = os.path.join(BASE, 'models/combined_rf_classifier.joblib')
OUT_REG = os.path.join(BASE, 'models/combined_rf_regressor.joblib')
OUT_SCL = os.path.join(BASE, 'models/combined_scaler.joblib')
OUT_SUM = os.path.join(BASE, 'models/combined_model_summary.joblib')

print('=' * 60)
print('TRAINING: Combined HistGradientBoosting Models')
print('Dataset : Full 5.89M rows (no sampling)')
print('=' * 60)

print('\nLoading combined dataset...')
t0 = time.time()
df = pd.read_csv(DATA, low_memory=False)
feature_cols = joblib.load(FEATURES)
print(f'Loaded {len(df):,} rows in {time.time()-t0:.1f}s')

# --- Add source_dataset as an encoded feature so model can learn per-source ---
if 'source_dataset' in df.columns:
    src_map = {s: i for i, s in enumerate(df['source_dataset'].unique())}
    df['source_enc'] = df['source_dataset'].map(src_map).fillna(0).astype(int)
    joblib.dump(src_map, os.path.join(BASE, 'models/combined_source_map.joblib'))
    if 'source_enc' not in feature_cols:
        feature_cols = feature_cols + ['source_enc']
    print(f'Source map : {src_map}')

# --- Balance India vs US: upsample India rows to 20% of dataset ---
if 'source_dataset' in df.columns:
    india_df  = df[df['source_dataset'] == 'india']
    other_df  = df[df['source_dataset'] != 'india']
    # Upsample india to match ~20% proportion of other data
    target_india = int(len(other_df) * 0.25)
    if len(india_df) < target_india:
        india_up = india_df.sample(n=target_india, replace=True, random_state=42)
    else:
        india_up = india_df
    df = pd.concat([other_df, india_up], ignore_index=True).sample(frac=1, random_state=42)
    print(f'After balancing: {len(df):,} rows  (India: {len(india_up):,} | Other: {len(other_df):,})')

X   = df[feature_cols].values
y_cls = df['is_delayed_15'].values
y_reg = df['dep_delay_min'].values

print(f'Features    : {len(feature_cols)} — {feature_cols}')
print(f'Delay rate  : {y_cls.mean()*100:.2f}%')
print(f'Avg delay   : {y_reg[y_cls==1].mean():.1f} min (delayed flights)')

X_train, X_test, yc_train, yc_test, yr_train, yr_test = train_test_split(
    X, y_cls, y_reg, test_size=0.2, random_state=42, stratify=y_cls
)
print(f'\nTrain: {len(X_train):,}  |  Test: {len(X_test):,}')

# HistGradientBoosting does NOT need scaling (tree-based), save dummy scaler
from sklearn.preprocessing import StandardScaler
scaler = StandardScaler()
scaler.fit(X_train)
joblib.dump(scaler, OUT_SCL)
# Save updated feature cols (now includes source_enc)
joblib.dump(feature_cols, os.path.join(BASE, 'models/combined_feature_cols.joblib'))

# ------------------------------------------------------------------
# CLASSIFIER
# ------------------------------------------------------------------
print('\n--- Classifier (is_delayed_15) ---')
t1 = time.time()
clf = HistGradientBoostingClassifier(
    max_iter=400,
    max_depth=10,
    learning_rate=0.03,
    min_samples_leaf=30,
    l2_regularization=0.05,
    class_weight='balanced',
    random_state=42,
    verbose=1,
)
clf.fit(X_train, yc_train)
print(f'Training time: {time.time()-t1:.1f}s')

yc_pred = clf.predict(X_test)
yc_prob = clf.predict_proba(X_test)[:, 1]
acc = accuracy_score(yc_test, yc_pred)
auc = roc_auc_score(yc_test, yc_prob)
print(f'\n✓ Accuracy : {acc*100:.2f}%')
print(f'✓ AUC      : {auc:.4f}')

# ------------------------------------------------------------------
# REGRESSOR
# ------------------------------------------------------------------
print('\n--- Regressor (dep_delay_min) ---')
t2 = time.time()
reg = HistGradientBoostingRegressor(
    max_iter=400,
    max_depth=10,
    learning_rate=0.03,
    min_samples_leaf=30,
    l2_regularization=0.05,
    random_state=42,
    verbose=1,
)
reg.fit(X_train, yr_train)
print(f'Training time: {time.time()-t2:.1f}s')

yr_pred = reg.predict(X_test)
mae = mean_absolute_error(yr_test, yr_pred)
r2  = r2_score(yr_test, yr_pred)
print(f'\n✓ MAE : {mae:.2f} min')
print(f'✓ R²  : {r2:.4f}')

# ------------------------------------------------------------------
# SAVE
# ------------------------------------------------------------------
joblib.dump(clf, OUT_CLF)
joblib.dump(reg, OUT_REG)

summary = {
    'classifier_accuracy': round(float(acc*100), 2),
    'classifier_auc'     : round(float(auc), 4),
    'regressor_mae'      : round(float(mae), 2),
    'regressor_r2'       : round(float(r2), 4),
    'train_rows'         : int(len(X_train)),
    'test_rows'          : int(len(X_test)),
    'total_rows'         : int(len(df)),
    'delay_rate_pct'     : round(float(y_cls.mean()*100), 2),
    'model_type'         : 'HistGradientBoosting',
    'feature_cols'       : feature_cols,
}
joblib.dump(summary, OUT_SUM)

print('\n' + '=' * 60)
print(f'Classifier accuracy : {summary["classifier_accuracy"]}%')
print(f'Classifier AUC      : {summary["classifier_auc"]}')
print(f'Regressor MAE       : {summary["regressor_mae"]} min')
print(f'Total training rows : {summary["total_rows"]:,}')
print(f'Total time          : {time.time()-t0:.1f}s')
print('=' * 60)
print('\nSaved:')
print(f'  {OUT_CLF}')
print(f'  {OUT_REG}')
print(f'  {OUT_SCL}')
print(f'  {OUT_SUM}')
