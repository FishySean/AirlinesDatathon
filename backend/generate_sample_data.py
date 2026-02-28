"""
Optional: Generate minimal sample CSVs so you can run training and the app
without downloading the full BTS/DOT datasets.
Usage: python backend/generate_sample_data.py
Creates data/first-data.csv and data/second-data.csv with correct columns.
"""
import csv
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Minimal first-data: a few hundred rows so encoders and models train
FIRST_HEADER = [
    "MktCarrier", "Origin", "Dest", "FlightDate", "DayOfWeek", "CRSDepTime",
    "ArrDelay", "DepDelay", "Cancelled",
    "CarrierDelay", "WeatherDelay", "NASDelay", "SecurityDelay", "LateAircraftDelay",
    "Distance",
]
CARRIERS = ["AA", "DL", "WN", "UA", "AS", "B6"]
AIRPORTS = ["JFK", "LAX", "ORD", "ATL", "DFW", "SFO", "SEA", "MIA", "BOS", "DEN"]
import random
random.seed(42)

rows = []
for _ in range(800):
    car = random.choice(CARRIERS)
    orig, dest = random.sample(AIRPORTS, 2)
    day = random.randint(1, 7)
    month = random.randint(1, 12)
    hour = random.randint(6, 20) * 100
    arr_delay = random.gauss(10, 25)
    arr_delay = max(-30, min(300, arr_delay))
    cancelled = 1 if random.random() < 0.02 else 0
    dist = random.randint(200, 3000)
    c_d = random.uniform(0, 20) if arr_delay > 0 else 0
    w_d = random.uniform(0, 10) if arr_delay > 0 else 0
    n_d = random.uniform(0, 15) if arr_delay > 0 else 0
    l_d = max(0, arr_delay - c_d - w_d - n_d) if arr_delay > 0 else 0
    date = f"2023-{month:02d}-{(day % 28) + 1:02d}"
    rows.append({
        "MktCarrier": car, "Origin": orig, "Dest": dest, "FlightDate": date,
        "DayOfWeek": day, "CRSDepTime": hour, "ArrDelay": arr_delay, "DepDelay": arr_delay - random.gauss(0, 5),
        "Cancelled": cancelled,
        "CarrierDelay": c_d, "WeatherDelay": w_d, "NASDelay": n_d, "SecurityDelay": 0, "LateAircraftDelay": l_d,
        "Distance": dist,
    })

with open(DATA_DIR / "first-data.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=FIRST_HEADER)
    w.writeheader()
    w.writerows(rows)
print(f"Wrote {len(rows)} rows to data/first-data.csv")

# second-data: one row per airline for complaints
SECOND_HEADER = ["Airline", "January_2024", "February_2024", "March_2024", "April_2024", "Q1_Total"]
AIRLINE_NAMES = [
    "American Airlines", "Delta Air Lines", "Southwest Airlines", "United Air Lines",
    "Alaska Airlines", "JetBlue Airways", "Spirit Air Lines", "Frontier Airlines",
    "Hawaiian Airlines", "Allegiant Air",
]
complaint_rows = []
for i, name in enumerate(AIRLINE_NAMES):
    m1, m2, m3, m4 = random.randint(200, 1200), random.randint(150, 900), random.randint(200, 1100), random.randint(250, 1300)
    complaint_rows.append({
        "Airline": name,
        "January_2024": m1, "February_2024": m2, "March_2024": m3, "April_2024": m4,
        "Q1_Total": m1 + m2 + m3,
    })
with open(DATA_DIR / "second-data.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=SECOND_HEADER)
    w.writeheader()
    w.writerows(complaint_rows)
print(f"Wrote {len(complaint_rows)} rows to data/second-data.csv")
print("You can now run: python backend/train_models.py")
