# FlightIQ — Know Before You Go

FlightIQ is a flight intelligence web app for the SDSS Hackathon at the University of Toronto. It helps travelers see delay and cancellation predictions, historical on-time stats, and consumer complaint trends before they book — and summarizes everything in a single **FlightIQ Score** (0–100).

## What It Does

- **Input**: Airline, origin airport, destination airport, day of week, and month.
- **Output**:  
  - Predicted arrival delay (minutes) and cancellation probability from ML models.  
  - Historical stats for the route: on-time rate, average delay, delay cause breakdown, distance, sample size.  
  - Passenger complaint counts (2024 Q1) for the airline.  
  - A **FlightIQ Score** (0–100) with label: Excellent 🟢 / Good 🟡 / Fair 🟠 / Poor 🔴.

## Tech Stack

- **Frontend**: React (Vite), Tailwind CSS, Recharts  
- **Backend**: Python Flask, Flask-CORS  
- **ML**: scikit-learn (Random Forest regressor for delay, Random Forest classifier for cancellation)  
- **Data**: pandas

## Data Sources

- **On-Time Performance**: [BTS TranStats – On-Time Performance](https://www.transtats.bts.gov/Tables.asp?DB_ID=120) (e.g. 2023 Q1, ~2.3M rows).  
- **Consumer Complaints**: [DOT Air Travel Consumer Report](https://www.transportation.gov/airconsumer) (e.g. 2024 Q1, by airline).

Place the two CSV files in the `data/` folder as described in `data/README.md` before training.

## How to Run

### 1. Data

- Put **first-data.csv** (BTS on-time, columns as in `data/README.md`) in `data/`.  
- Put **second-data.csv** (DOT complaints) in `data/` (optional; used for complaint stats and carrier names).
- **Quick demo**: run `python backend/generate_sample_data.py` to create minimal sample CSVs, then run training and the app as below.
- **Faster training** (optional): `SAMPLE_ROWS=200000 python backend/train_models.py` uses 200k rows; omit for full data.

### 2. Backend (Python)

```bash
cd FlightIQ
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r backend/requirements.txt
python backend/train_models.py
python backend/app.py
```

- Training writes models and metadata to `backend/models/`.  
- If any required file in `backend/models/` is missing, `app.py` will print an error and exit; run `train_models.py` first.  
- API runs at **http://127.0.0.1:5000**.

### 3. Frontend (React)

```bash
cd frontend
npm install
npm run dev
```

- Open the URL shown (e.g. http://localhost:5173).  
- Vite proxies `/api` and `/health` to the Flask backend, so the UI calls the same host.

## Model Performance

- **Delay model**: Regression on `ArrDelay` (clipped to [-30, 300] min). Features: carrier, origin, dest, day of week, departure hour, month, distance. Evaluated with MAE, RMSE, R² (printed by `train_models.py`).  
- **Cancellation model**: Binary classification on `Cancelled`. Same features. Evaluated with accuracy, precision, recall, F1 (printed by `train_models.py`).

## FlightIQ Score Formula

- **Delay score**: `max(0, 100 - predicted_delay_minutes * 1.5)`  
- **Cancel score**: `max(0, 100 - cancellation_probability * 1000)`  
- **On-time score**: historical on-time rate × 100  
- **Complaint score**: `max(0, 100 - q1_complaints / 50)`  

Final score = 0.35×delay + 0.25×cancel + 0.25×on-time + 0.15×complaint, rounded to 0–100.  
Labels: 80–100 Excellent, 60–79 Good, 40–59 Fair, 0–39 Poor.

## Project Layout

```
FlightIQ/
├── data/
│   ├── README.md          # Data file descriptions
│   ├── first-data.csv     # You add: BTS on-time
│   └── second-data.csv    # You add: DOT complaints
├── backend/
│   ├── requirements.txt
│   ├── generate_sample_data.py  # Optional: minimal CSVs for demo
│   ├── train_models.py    # Train and save models + options + route/complaint stats
│   ├── app.py             # Flask API
│   └── models/            # Created by train_models.py
├── frontend/              # Vite + React + Tailwind + Recharts
├── README.md
```

## License

Use for the SDSS Hackathon and learning. Data from BTS and DOT; follow their terms of use.
