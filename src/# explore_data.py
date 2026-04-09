# explore_data.py
# This is your FIRST code to see your data

import pandas as pd
import matplotlib.pyplot as plt

print("=== LOADING DATA ===")

# Load the flight data
flights = pd.read_csv('data/raw/flights.csv')

print(f"✅ Loaded {len(flights)} flight records")
print("\n=== FIRST 5 FLIGHTS ===")
print(flights.head())

print("\n=== COLUMN NAMES ===")
print(flights.columns.tolist())

print("\n=== BASIC STATISTICS ===")
print(f"Total flights: {len(flights)}")
print(f"Date range: {flights['YEAR'].min()} to {flights['YEAR'].max()}")
print(f"Unique airlines: {flights['AIRLINE'].nunique()}")
print(f"Unique airports: {flights['ORIGIN_AIRPORT'].nunique()}")

print("\n=== DELAY STATISTICS ===")
print(f"Average departure delay: {flights['DEPARTURE_DELAY'].mean():.2f} minutes")
print(f"Maximum delay: {flights['DEPARTURE_DELAY'].max():.0f} minutes")

# How many flights are delayed?
delayed = flights[flights['DEPARTURE_DELAY'] > 15]
print(f"\nFlights delayed (>15 mins): {len(delayed)}")
print(f"Delay rate: {len(delayed)/len(flights)*100:.1f}%")

# Which airports delay most?
print("\n=== TOP 10 AIRPORTS WITH MOST DELAYS ===")
airport_delays = flights[flights['DEPARTURE_DELAY'] > 15].grou2️⃣ HOUR FACTOR: 🌆 Evening Peak (4-7pm) = +45%Ipby('ORIGIN_AIRPORT').size()
print(airport_delays.sort_values(ascending=False).head(10))

# Create a simple chart
print("\n=== CREATING CHART ===")
monthly_delays = flights[flights['DEPARTURE_DELAY'] > 15].groupby('MONTH').size()
plt.figure(figsize=(10, 6))
monthly_delays.plot(kind='bar')
plt.title('Number of Delayed Flights by Month')
plt.xlabel('Month')
plt.ylabel('Number of Delays')
plt.tight_layout()
plt.savefig('delays_by_month.png')
print("✅ Chart saved as 'delays_by_month.png'")

print("\n=== DONE ===")
