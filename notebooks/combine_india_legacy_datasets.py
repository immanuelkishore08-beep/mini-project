"""
Combine Indian dataset with legacy flight datasets into one unified table.

Outputs:
- data/processed/combined_flights_unified.csv
- data/processed/combined_flights_training.csv
- models/combined_feature_cols.joblib
- models/combined_label_encoders.joblib

Notes:
- Reads large archive dataset in chunks.
- By default, caps archive rows for practical local processing.
"""

import os
import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import LabelEncoder

np.random.seed(42)

BASE = os.path.dirname(os.path.dirname(__file__))

INDIA_PROCESSED = os.path.join(BASE, "data/processed/india_flights_processed.csv")
LEGACY_SMALL = os.path.join(BASE, "data/raw/flights.csv")
LEGACY_ARCHIVE = os.path.join(BASE, "archive (16)/flights.csv")

OUT_UNIFIED = os.path.join(BASE, "data/processed/combined_flights_unified.csv")
OUT_TRAIN = os.path.join(BASE, "data/processed/combined_flights_training.csv")

ENCODERS_OUT = os.path.join(BASE, "models/combined_label_encoders.joblib")
FEATURES_OUT = os.path.join(BASE, "models/combined_feature_cols.joblib")

MAX_ARCHIVE_ROWS = int(os.getenv('MAX_ARCHIVE_ROWS', '800000'))
CHUNK_SIZE = 200000

HIGH_CONGESTION = {
    'Delhi', 'Mumbai', 'Bengaluru', 'Chennai', 'Kolkata', 'Hyderabad',
    'Pune', 'Ahmedabad', 'ATL', 'ORD', 'DFW', 'DEN', 'LAX', 'JFK'
}
MED_CONGESTION = {
    'Kochi', 'Goa', 'Jaipur', 'Lucknow', 'Srinagar', 'Chandigarh',
    'Amritsar', 'Nagpur', 'PHX', 'CLT', 'SFO', 'LAS', 'MCO', 'EWR'
}

AIRLINE_OTP = {
    'IndiGo': 0.768, 'Air India': 0.712, 'Vistara': 0.748,
    'SpiceJet': 0.618, 'GoAir': 0.653, 'Air India Express': 0.731,
    'Akasa Air': 0.821, 'Jet Airways': 0.621, 'Alliance Air (India)': 0.683,
}
DEFAULT_OTP = 0.70


def congestion_score(airport: str) -> int:
    if airport in HIGH_CONGESTION:
        return 3
    if airport in MED_CONGESTION:
        return 2
    return 1


def month_to_season(month: int) -> str:
    if month in [12, 1, 2]:
        return 'Winter'
    if month in [3, 4, 5]:
        return 'Summer'
    if month in [6, 7, 8, 9]:
        return 'Monsoon'
    return 'PostMonsoon'


def hhmm_to_hour(val) -> int:
    try:
        val = int(val)
        hour = val // 100
        if 0 <= hour <= 23:
            return hour
    except Exception:
        pass
    return 12


def normalize_india(df: pd.DataFrame) -> pd.DataFrame:
    keep = [
        'airline', 'origin', 'destination', 'dep_hour', 'arr_hour',
        'sched_duration_min', 'day_of_week', 'month', 'is_weekend',
        'is_peak_hour', 'is_night_flight', 'origin_congestion',
        'destination_congestion', 'route_congestion', 'airline_otp',
        'season', 'dep_delay_min', 'is_delayed_15'
    ]
    out = df.copy()
    out['source_dataset'] = 'india'
    return out[['source_dataset'] + keep]


def normalize_legacy_small(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame()
    out['airline'] = df['UniqueCarrier'].astype(str)
    out['origin'] = df['Origin_Airport'].astype(str)
    out['destination'] = np.where(df['Origin_Airport'].notna(), df['Origin_Airport'].astype(str) + '_UNKDST', 'UNK')

    out['dep_hour'] = df['Scheduled_Departure'].apply(hhmm_to_hour)
    out['arr_hour'] = df['Scheduled_Arrival'].apply(hhmm_to_hour)
    out['sched_duration_min'] = (df['Distance'].fillna(df['Distance'].median()) / 8).clip(30, 420).round().astype(int)

    out['day_of_week'] = df['DayOfWeek'].fillna(3).clip(1, 7).astype(int)
    out['month'] = df['Month'].fillna(6).clip(1, 12).astype(int)

    out['is_weekend'] = out['day_of_week'].isin([6, 7]).astype(int)
    out['is_peak_hour'] = out['dep_hour'].apply(lambda h: 1 if (6 <= h <= 9) or (17 <= h <= 21) else 0)
    out['is_night_flight'] = out['dep_hour'].apply(lambda h: 1 if (h >= 22 or h <= 5) else 0)

    out['origin_congestion'] = out['origin'].apply(congestion_score)
    out['destination_congestion'] = out['destination'].apply(congestion_score)
    out['route_congestion'] = out['origin_congestion'] + out['destination_congestion']

    out['airline_otp'] = DEFAULT_OTP
    out['season'] = out['month'].apply(month_to_season)

    dep_delay = df['Dep_Delay'].fillna(0).clip(lower=0)
    out['dep_delay_min'] = dep_delay.astype(float)
    out['is_delayed_15'] = (out['dep_delay_min'] >= 15).astype(int)
    out['source_dataset'] = 'legacy_small'

    return out


def normalize_legacy_archive(chunk: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame()
    out['airline'] = chunk['AIRLINE'].astype(str)
    out['origin'] = chunk['ORIGIN_AIRPORT'].astype(str)
    out['destination'] = chunk['DESTINATION_AIRPORT'].astype(str)

    out['dep_hour'] = chunk['SCHEDULED_DEPARTURE'].apply(hhmm_to_hour)
    out['arr_hour'] = chunk['SCHEDULED_ARRIVAL'].apply(hhmm_to_hour)

    sched = chunk['SCHEDULED_TIME'].fillna(chunk['DISTANCE'] / 8).clip(30, 480)
    out['sched_duration_min'] = sched.round().astype(int)

    out['day_of_week'] = chunk['DAY_OF_WEEK'].fillna(3).clip(1, 7).astype(int)
    out['month'] = chunk['MONTH'].fillna(6).clip(1, 12).astype(int)

    out['is_weekend'] = out['day_of_week'].isin([6, 7]).astype(int)
    out['is_peak_hour'] = out['dep_hour'].apply(lambda h: 1 if (6 <= h <= 9) or (17 <= h <= 21) else 0)
    out['is_night_flight'] = out['dep_hour'].apply(lambda h: 1 if (h >= 22 or h <= 5) else 0)

    out['origin_congestion'] = out['origin'].apply(congestion_score)
    out['destination_congestion'] = out['destination'].apply(congestion_score)
    out['route_congestion'] = out['origin_congestion'] + out['destination_congestion']

    out['airline_otp'] = DEFAULT_OTP
    out['season'] = out['month'].apply(month_to_season)

    dep_delay = chunk['DEPARTURE_DELAY'].fillna(0).clip(lower=0)
    out['dep_delay_min'] = dep_delay.astype(float)
    out['is_delayed_15'] = (out['dep_delay_min'] >= 15).astype(int)
    out['source_dataset'] = 'legacy_archive16'

    return out


def build_combined():
    frames = []

    print('Loading India processed...')
    india = pd.read_csv(INDIA_PROCESSED)
    frames.append(normalize_india(india))
    print('  India rows:', len(frames[-1]))

    print('Loading legacy small...')
    legacy_small = pd.read_csv(LEGACY_SMALL)
    frames.append(normalize_legacy_small(legacy_small))
    print('  Legacy small rows:', len(frames[-1]))

    if os.path.exists(LEGACY_ARCHIVE):
        print('Loading legacy archive (chunked)...')
        got = 0
        chunks = []
        usecols = [
            'MONTH', 'DAY_OF_WEEK', 'AIRLINE', 'ORIGIN_AIRPORT', 'DESTINATION_AIRPORT',
            'SCHEDULED_DEPARTURE', 'SCHEDULED_TIME', 'DISTANCE', 'SCHEDULED_ARRIVAL',
            'DEPARTURE_DELAY'
        ]
        row_cap = None if MAX_ARCHIVE_ROWS <= 0 else int(MAX_ARCHIVE_ROWS)
        for chunk in pd.read_csv(LEGACY_ARCHIVE, usecols=usecols, chunksize=CHUNK_SIZE, low_memory=False):
            if row_cap is not None:
                if got >= row_cap:
                    break
                chunk = chunk.head(max(0, row_cap - got))
                if chunk.empty:
                    break
            norm = normalize_legacy_archive(chunk)
            chunks.append(norm)
            got += len(norm)
            print('  processed archive rows:', got)

        archive_df = pd.concat(chunks, ignore_index=True) if chunks else pd.DataFrame()
        if not archive_df.empty:
            frames.append(archive_df)
            print('  Legacy archive rows used:', len(archive_df))

    combined = pd.concat(frames, ignore_index=True)
    combined = combined.dropna(subset=['airline', 'origin', 'destination'])

    combined['dep_hour'] = combined['dep_hour'].clip(0, 23).astype(int)
    combined['arr_hour'] = combined['arr_hour'].clip(0, 23).astype(int)
    combined['month'] = combined['month'].clip(1, 12).astype(int)
    combined['day_of_week'] = combined['day_of_week'].clip(1, 7).astype(int)
    combined['sched_duration_min'] = combined['sched_duration_min'].clip(30, 600).astype(int)
    combined['dep_delay_min'] = combined['dep_delay_min'].clip(lower=0)
    combined['is_delayed_15'] = (combined['dep_delay_min'] >= 15).astype(int)

    combined.to_csv(OUT_UNIFIED, index=False)
    print('Saved unified:', OUT_UNIFIED, 'shape=', combined.shape)

    # Encodings for training
    encoders = {
        'airline': LabelEncoder(),
        'origin': LabelEncoder(),
        'destination': LabelEncoder(),
        'season': LabelEncoder(),
    }
    combined['airline_enc'] = encoders['airline'].fit_transform(combined['airline'].astype(str))
    combined['origin_enc'] = encoders['origin'].fit_transform(combined['origin'].astype(str))
    combined['dest_enc'] = encoders['destination'].fit_transform(combined['destination'].astype(str))
    combined['season_enc'] = encoders['season'].fit_transform(combined['season'].astype(str))

    feature_cols = [
        'airline_enc', 'origin_enc', 'dest_enc',
        'dep_hour', 'arr_hour', 'sched_duration_min',
        'day_of_week', 'month',
        'is_weekend', 'is_peak_hour', 'is_night_flight',
        'origin_congestion', 'destination_congestion', 'route_congestion',
        'airline_otp', 'season_enc'
    ]

    train_df = combined[feature_cols + ['is_delayed_15', 'dep_delay_min', 'source_dataset', 'airline', 'origin', 'destination']]
    train_df.to_csv(OUT_TRAIN, index=False)
    print('Saved training:', OUT_TRAIN, 'shape=', train_df.shape)

    joblib.dump(encoders, ENCODERS_OUT)
    joblib.dump(feature_cols, FEATURES_OUT)
    print('Saved encoders:', ENCODERS_OUT)
    print('Saved feature cols:', FEATURES_OUT)

    print('\nSource distribution:')
    print(train_df['source_dataset'].value_counts(dropna=False))

    print('\nDelay rate by source:')
    print(train_df.groupby('source_dataset')['is_delayed_15'].mean().sort_values(ascending=False))


if __name__ == '__main__':
    build_combined()
