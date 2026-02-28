"""
FlightIQ — Flask API.
Start after running: python backend/train_models.py
"""
import pickle
import json
from pathlib import Path

from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

MODELS_DIR = Path(__file__).resolve().parent / "models"

# Loaded at startup
delay_model = None
cancel_model = None
encoders = None
options_data = None
carrier_names = None
route_stats = None
complaint_stats = None


def load_models():
    global delay_model, cancel_model, encoders, options_data, carrier_names, route_stats, complaint_stats
    required = [
        "delay_model.pkl", "cancel_model.pkl", "encoders.pkl",
        "options.json", "carrier_names.json", "route_stats.pkl", "complaint_stats.json",
    ]
    for f in required:
        if not (MODELS_DIR / f).exists():
            raise FileNotFoundError(
                f"Missing {f}. Run model training first:\n  python backend/train_models.py"
            )
    with open(MODELS_DIR / "delay_model.pkl", "rb") as f:
        delay_model = pickle.load(f)
    with open(MODELS_DIR / "cancel_model.pkl", "rb") as f:
        cancel_model = pickle.load(f)
    with open(MODELS_DIR / "encoders.pkl", "rb") as f:
        encoders = pickle.load(f)
    with open(MODELS_DIR / "options.json") as f:
        options_data = json.load(f)
    with open(MODELS_DIR / "carrier_names.json") as f:
        carrier_names = json.load(f)
    with open(MODELS_DIR / "route_stats.pkl", "rb") as f:
        route_stats = pickle.load(f)
    with open(MODELS_DIR / "complaint_stats.json") as f:
        complaint_stats = json.load(f)


def safe_transform(enc, value, default="__unknown__"):
    value = str(value).strip() if value is not None else default
    if value not in enc.classes_:
        value = default
    if value not in enc.classes_:
        value = enc.classes_[0]
    return enc.transform([value])[0]


def make_features(carrier, origin, dest, day_of_week, dep_hour, month):
    X = {
        "MktCarrier": safe_transform(encoders["carrier"], carrier),
        "Origin": safe_transform(encoders["origin"], origin),
        "Dest": safe_transform(encoders["dest"], dest),
        "DayOfWeek": int(day_of_week),
        "DepHour": int(dep_hour),
        "Month": int(month),
        "Distance": 0,
    }
    route_key = f"{carrier}|{origin}|{dest}"
    if route_key in route_stats:
        X["Distance"] = route_stats[route_key]["avg_distance_miles"]
    return X


def calculate_score(predicted_delay, cancel_prob, on_time_rate, q1_complaints):
    delay_score = max(0, 100 - (predicted_delay * 1.5))
    cancel_score = max(0, 100 - (cancel_prob * 1000))
    ontime_score = on_time_rate * 100
    complaint_score = max(0, 100 - (q1_complaints / 50))
    score = (
        delay_score * 0.35
        + cancel_score * 0.25
        + ontime_score * 0.25
        + complaint_score * 0.15
    )
    return round(score)


def score_label(score):
    if score >= 80:
        return "Excellent"
    if score >= 60:
        return "Good"
    if score >= 40:
        return "Fair"
    return "Poor"


def find_complaint_stats(airline_name):
    """Exact match first; then fuzzy match so e.g. 'Spirit Air Lines' finds 'Spirit Airlines'."""
    if not complaint_stats:
        return {}
    if airline_name in complaint_stats:
        return complaint_stats[airline_name]
    a = airline_name.lower().replace(" air lines", " airlines").replace(" airways", "").strip()
    for key, val in complaint_stats.items():
        k = key.lower().replace(" air lines", " airlines").replace(" airways", "").strip()
        if a == k or a in k or k in a:
            return val
        if a.split() and k.split() and a.split()[0] == k.split()[0]:
            return val
    return {}


@app.route("/api/options", methods=["GET"])
def get_options():
    return jsonify(options_data)


@app.route("/api/predict", methods=["POST"])
def predict():
    try:
        data = request.get_json() or {}
        carrier = data.get("carrier", "").strip().upper()
        origin = data.get("origin", "").strip().upper()
        dest = data.get("dest", "").strip().upper()
        day_of_week = data.get("day_of_week", 1)
        dep_hour = data.get("dep_hour", 12)
        month = data.get("month", 6)
    except Exception:
        return jsonify({"error": "Invalid JSON"}), 400

    route_key = f"{carrier}|{origin}|{dest}"
    feat = make_features(carrier, origin, dest, day_of_week, dep_hour, month)
    X = [[feat["MktCarrier"], feat["Origin"], feat["Dest"], feat["DayOfWeek"], feat["DepHour"], feat["Month"], feat["Distance"]]]

    predicted_delay = float(delay_model.predict(X)[0])
    cancel_proba = float(cancel_model.predict_proba(X)[0][1])

    if route_key in route_stats:
        rs = route_stats[route_key]
        historical_stats = {
            "avg_delay_this_route": round(rs["avg_delay_this_route"], 1),
            "on_time_rate": round(rs["on_time_rate"], 2),
            "carrier_delay_pct": round(rs["carrier_delay_pct"], 2),
            "weather_delay_pct": round(rs["weather_delay_pct"], 2),
            "nas_delay_pct": round(rs["nas_delay_pct"], 2),
            "late_aircraft_pct": round(rs["late_aircraft_pct"], 2),
            "avg_distance_miles": rs["avg_distance_miles"],
            "total_flights_in_data": rs["total_flights_in_data"],
        }
        low_data_warning = rs["total_flights_in_data"] < 30
        on_time_rate = rs["on_time_rate"]
    else:
        historical_stats = {
            "avg_delay_this_route": round(predicted_delay, 1),
            "on_time_rate": 0.75,
            "carrier_delay_pct": 0.35,
            "weather_delay_pct": 0.15,
            "nas_delay_pct": 0.30,
            "late_aircraft_pct": 0.20,
            "avg_distance_miles": 0,
            "total_flights_in_data": 0,
        }
        low_data_warning = True
        on_time_rate = 0.75

    airline_name = carrier_names.get(carrier, carrier)
    comp = find_complaint_stats(airline_name)
    q1_total = comp.get("q1_total", 0)
    monthly_trend = comp.get("monthly_trend", [0, 0, 0, 0])
    complaint_stats_out = {
        "airline_name": airline_name,
        "q1_total_complaints": q1_total,
        "monthly_trend": monthly_trend,
    }

    flightiq_score = calculate_score(predicted_delay, cancel_proba, on_time_rate, q1_total)
    flightiq_score = max(0, min(100, flightiq_score))

    return jsonify({
        "predicted_delay_minutes": round(predicted_delay, 1),
        "cancellation_probability": round(cancel_proba, 4),
        "historical_stats": historical_stats,
        "complaint_stats": complaint_stats_out,
        "flightiq_score": int(flightiq_score),
        "score_label": score_label(flightiq_score),
        "low_data_warning": low_data_warning,
    })


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    load_models()
    app.run(host="0.0.0.0", port=5001, debug=True)
