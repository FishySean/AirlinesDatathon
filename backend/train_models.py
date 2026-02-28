"""
FlightIQ — Model training script.
Run from project root: python backend/train_models.py
Requires data/first-data.csv (and data/second-data.csv for carrier name mapping).
Saves models and encoders to backend/models/
"""
import os
import sys
import json
import pickle
import warnings
from pathlib import Path

import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

warnings.filterwarnings("ignore")

# Paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
MODELS_DIR = Path(__file__).resolve().parent / "models"
FIRST_DATA = DATA_DIR / "first-data.csv"
SECOND_DATA = DATA_DIR / "second-data.csv"


def ensure_dirs():
    MODELS_DIR.mkdir(parents=True, exist_ok=True)


def load_first_data():
    if not FIRST_DATA.exists():
        print(f"Error: {FIRST_DATA} not found.")
        print("Please place first-data.csv (BTS On-Time Performance) in the data/ folder.")
        sys.exit(1)
    print(f"Loading {FIRST_DATA} ...")
    df = pd.read_csv(FIRST_DATA, low_memory=False)
    print(f"Loaded {len(df):,} rows.")
    # Optional: use SAMPLE_ROWS for faster training (e.g. 200000)
    sample_rows = os.environ.get("SAMPLE_ROWS")
    if sample_rows:
        n = int(sample_rows)
        if n < len(df):
            df = df.sample(n=n, random_state=42).reset_index(drop=True)
            print(f"Using sample of {len(df):,} rows for faster training.")
    return df


def load_second_data():
    if not SECOND_DATA.exists():
        print(f"Warning: {SECOND_DATA} not found. Carrier name mapping will use fallback.")
        return None
    df = pd.read_csv(SECOND_DATA, low_memory=False)
    return df


def build_carrier_name_mapping(second_df):
    """Build carrier code -> full name from second-data or fallback."""
    fallback = {
        "AA": "American Airlines",
        "AS": "Alaska Airlines",
        "B6": "JetBlue Airways",
        "DL": "Delta Air Lines",
        "F9": "Frontier Airlines",
        "G4": "Allegiant Air",
        "HA": "Hawaiian Airlines",
        "NK": "Spirit Air Lines",
        "UA": "United Air Lines",
        "WN": "Southwest Airlines",
    }
    if second_df is None or "Airline" not in second_df.columns:
        return fallback
    mapping = dict(fallback)
    dot_names = [
        "American Airlines", "Alaska Airlines", "Allegiant Air", "Delta Air Lines",
        "Frontier Airlines", "Hawaiian Airlines", "JetBlue Airways", "Spirit Air Lines",
        "United Air Lines", "Southwest Airlines",
    ]
    codes = ["AA", "AS", "G4", "DL", "F9", "HA", "B6", "NK", "UA", "WN"]
    for code, name in zip(codes, dot_names):
        mapping[code] = name
    if "Airline" in second_df.columns:
        for _, row in second_df.iterrows():
            name = row.get("Airline")
            if pd.isna(name):
                continue
            name = str(name).strip()
            for code, n in mapping.items():
                if n.lower() == name.lower():
                    mapping[code] = name
                    break
    return mapping


def feature_engineering(df):
    """Same features for both models."""
    df = df.copy()
    df["DepHour"] = (df["CRSDepTime"] // 100).clip(0, 23).astype(int)
    df["FlightDate"] = pd.to_datetime(df["FlightDate"], errors="coerce")
    df["Month"] = df["FlightDate"].dt.month.fillna(1).astype(int)
    if "DayOfWeek" not in df.columns:
        df["DayOfWeek"] = df["FlightDate"].dt.dayofweek + 1
    df["DayOfWeek"] = df["DayOfWeek"].clip(1, 7).astype(int)
    df["Distance"] = pd.to_numeric(df["Distance"], errors="coerce").fillna(0)
    return df


def train_delay_model(df, encoders):
    target = df["ArrDelay"].clip(-30, 300)
    features = ["MktCarrier", "Origin", "Dest", "DayOfWeek", "DepHour", "Month", "Distance"]
    X = df[features].copy()
    X["MktCarrier"] = encoders["carrier"].transform(X["MktCarrier"].astype(str))
    X["Origin"] = encoders["origin"].transform(X["Origin"].astype(str))
    X["Dest"] = encoders["dest"].transform(X["Dest"].astype(str))
    X = X.astype(float)
    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X, target)
    pred = model.predict(X)
    mae = mean_absolute_error(target, pred)
    rmse = np.sqrt(mean_squared_error(target, pred))
    r2 = r2_score(target, pred)
    print("Delay Model — MAE: {:.2f}, RMSE: {:.2f}, R²: {:.4f}".format(mae, rmse, r2))
    return model


def train_cancellation_model(df, encoders):
    target = (df["Cancelled"].fillna(0) > 0).astype(int)  # ensure binary 0/1
    features = ["MktCarrier", "Origin", "Dest", "DayOfWeek", "DepHour", "Month", "Distance"]
    X = df[features].copy()
    X["MktCarrier"] = encoders["carrier"].transform(X["MktCarrier"].astype(str))
    X["Origin"] = encoders["origin"].transform(X["Origin"].astype(str))
    X["Dest"] = encoders["dest"].transform(X["Dest"].astype(str))
    X = X.astype(float)
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X, target)
    pred = model.predict(X)
    avg = "binary" if set(target) <= {0, 1} else "weighted"
    print("Cancellation Model — Accuracy: {:.4f}, Precision: {:.4f}, Recall: {:.4f}, F1: {:.4f}".format(
        accuracy_score(target, pred),
        precision_score(target, pred, zero_division=0, average=avg),
        recall_score(target, pred, zero_division=0, average=avg),
        f1_score(target, pred, zero_division=0, average=avg),
    ))
    return model


def main():
    ensure_dirs()
    df = load_first_data()
    second_df = load_second_data()

    required = ["MktCarrier", "Origin", "Dest", "FlightDate", "CRSDepTime", "ArrDelay", "Cancelled", "Distance"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        print(f"Error: first-data.csv missing columns: {missing}")
        sys.exit(1)

    df = feature_engineering(df)
    df = df.dropna(subset=["ArrDelay", "Cancelled", "MktCarrier", "Origin", "Dest", "DepHour", "Month", "DayOfWeek", "Distance"])

    encoders = {}
    encoders["carrier"] = LabelEncoder()
    encoders["origin"] = LabelEncoder()
    encoders["dest"] = LabelEncoder()
    all_carriers = df["MktCarrier"].astype(str).unique()
    all_origins = pd.concat([df["Origin"].astype(str), df["Dest"].astype(str)]).unique()
    encoders["carrier"].fit(list(all_carriers) + ["__unknown__"])
    encoders["origin"].fit(list(all_origins) + ["__unknown__"])
    encoders["dest"].fit(list(all_origins) + ["__unknown__"])

    print("Training Delay Model (Regression)...")
    delay_model = train_delay_model(df, encoders)
    print("Training Cancellation Model (Classification)...")
    cancel_model = train_cancellation_model(df, encoders)

    with open(MODELS_DIR / "delay_model.pkl", "wb") as f:
        pickle.dump(delay_model, f)
    with open(MODELS_DIR / "cancel_model.pkl", "wb") as f:
        pickle.dump(cancel_model, f)
    with open(MODELS_DIR / "encoders.pkl", "wb") as f:
        pickle.dump(encoders, f)

    options = {
        "carriers": sorted(all_carriers.tolist()),
        "airports": sorted(pd.unique(all_origins).tolist()),
    }
    with open(MODELS_DIR / "options.json", "w") as f:
        json.dump(options, f, indent=2)

    carrier_name_mapping = build_carrier_name_mapping(second_df)
    with open(MODELS_DIR / "carrier_names.json", "w") as f:
        json.dump(carrier_name_mapping, f, indent=2)

    complaint_stats = {}
    if second_df is not None and "Airline" in second_df.columns:
        for _, row in second_df.iterrows():
            name = str(row.get("Airline", "")).strip()
            months = [int(row.get(m, 0) or 0) for m in ["January_2024", "February_2024", "March_2024", "April_2024"]]
            complaint_stats[name] = {"q1_total": int(row.get("Q1_Total", 0) or sum(months[:3])), "monthly_trend": months}
        print(f"Saved complaint stats for {len(complaint_stats)} airlines.")
    with open(MODELS_DIR / "complaint_stats.json", "w") as f:
        json.dump(complaint_stats, f, indent=2)

    # Route-level historical stats for API
    delay_cols = ["CarrierDelay", "WeatherDelay", "NASDelay", "LateAircraftDelay"]
    for c in delay_cols:
        if c not in df.columns:
            df[c] = 0
    df["TotalDelay"] = df[delay_cols].fillna(0).sum(axis=1)
    route_stats = {}
    for key, grp in df.groupby(["MktCarrier", "Origin", "Dest"]):
        car, orig, dest = key
        k = f"{car}|{orig}|{dest}"
        n = len(grp)
        arr_delay = grp["ArrDelay"].clip(-30, 300)
        route_stats[k] = {
            "avg_delay_this_route": float(arr_delay.mean()),
            "on_time_rate": float((arr_delay <= 15).mean()),
            "avg_distance_miles": int(grp["Distance"].mean()),
            "total_flights_in_data": int(n),
        }
        total_d = grp["TotalDelay"].sum()
        if total_d and total_d > 0:
            route_stats[k]["carrier_delay_pct"] = float(grp["CarrierDelay"].sum() / total_d)
            route_stats[k]["weather_delay_pct"] = float(grp["WeatherDelay"].sum() / total_d)
            route_stats[k]["nas_delay_pct"] = float(grp["NASDelay"].sum() / total_d)
            route_stats[k]["late_aircraft_pct"] = float(grp["LateAircraftDelay"].sum() / total_d)
        else:
            route_stats[k]["carrier_delay_pct"] = route_stats[k]["weather_delay_pct"] = route_stats[k]["nas_delay_pct"] = route_stats[k]["late_aircraft_pct"] = 0.25
    with open(MODELS_DIR / "route_stats.pkl", "wb") as f:
        pickle.dump(route_stats, f)
    print(f"Saved route stats for {len(route_stats)} routes.")

    print(f"Models and options saved to {MODELS_DIR}")
    print("Done.")


if __name__ == "__main__":
    main()
