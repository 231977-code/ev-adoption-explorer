# EV Adoption Explorer

A web application that predicts and explains the spread of hybrid and electric cars
in the 107 Italian provinces. Course project for DevOps Engineering.

- **Front end:** Angular 22 (folder `frontend/`), runs on port 4200
- **Back end:** Flask + Extra Trees model + SHAP (folder `backend/`), runs on port 5000
- **Containers:** one Dockerfile per part, started together by `compose.yaml`
- **CI:** GitHub Actions tests the back end, builds the front end and builds both Docker images

## Run with Docker (recommended)

Docker Desktop must be running.

```powershell
docker compose up --build
```

Open http://localhost:4200. Stop with `Ctrl+C`, then `docker compose down`.

## Run without Docker

Back end (Python 3.13):

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Front end (Node.js 22 or newer), in a second terminal:

```powershell
cd frontend
npm install
npm start
```

## Test the back end

```powershell
cd backend
python -m pytest -q tests
```

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Status of the back end and the model |
| GET | `/api/provinces` | Provinces and years |
| GET | `/api/profile?province=Firenze&year=2019` | Indicator values of one province |
| POST | `/api/predict` | Prediction, rank and SHAP factors |
| GET | `/api/models` | Scores of the twelve models compared |

## Data

Public dataset of Miconi and Dimitri, "A machine learning approach to analyse and predict
the electric cars scenario: The Italian case", PLOS ONE 18(1): e0279040, 2023.
The file `backend/data/provinces.csv` is the merged provincial table (107 provinces, 2015 to 2019).

## What the CI does and does not do

It checks out the repository on a hosted runner, runs the back end tests, builds the
front end and builds both Docker images. It does not push images to a registry and
does not deploy the application to a server.
