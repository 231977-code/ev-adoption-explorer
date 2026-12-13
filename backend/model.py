"""Data loading, model training and explanation for the EV adoption explorer.

The model is trained when the back end starts, from the CSV in data/.
Nothing is downloaded and no saved model file is needed.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import shap
from sklearn.ensemble import ExtraTreesRegressor

DATA_FILE = Path(__file__).parent / "data" / "provinces.csv"
TARGET = "hybrid_electric_share"

# These three shares add up with the target to 100%, so they are never used as inputs.
LEAKING = ["petrol_share", "diesel_share", "gas_share"]
NOT_FEATURES = ["province", "year", TARGET, "electric_share"] + LEAKING

LABELS = {
    "euro5": "Share of Euro 5 cars",
    "euro3": "Share of Euro 3 cars",
    "euro4": "Share of Euro 4 cars",
    "euro6": "Share of Euro 6 cars",
    "added_value_per_person": "Income per person (added value)",
    "medium_companies": "Share of medium-sized companies",
    "large_companies": "Share of large companies",
    "small_companies": "Share of small companies",
    "micro_companies": "Share of micro companies",
    "total_companies": "Number of companies",
    "vehicle_density_territorial": "Vehicle density (territorial)",
    "vehicle_density_urban": "Vehicle density (urban)",
    "polluting_potential": "Polluting potential of the car fleet",
    "pm10_days": "Days above the PM10 limit",
    "age_up_to_25": "Share of residents aged up to 25",
    "age_26_50": "Share of residents aged 26 to 50",
    "age_51_75": "Share of residents aged 51 to 75",
    "age_over_75": "Share of residents aged over 75",
    "male_share": "Share of male residents",
    "female_share": "Share of female residents",
    "residents": "Number of residents",
    "total_cars": "Number of cars",
    "electricity_consumption": "Electricity consumption",
    "charging_points": "Number of charging points",
    "charging_density": "Charging points per 10 km²",
    "pv_plants": "Number of photovoltaic plants",
    "pv_power": "Installed photovoltaic power",
    "pv_production": "Photovoltaic production",
}

# The inputs a visitor can change on the page: (column, unit, decimals)
ADJUSTABLE = [
    ("euro5", "%", 1),
    ("euro3", "%", 1),
    ("added_value_per_person", "EUR", 0),
    ("medium_companies", "%", 2),
    ("charging_points", "", 0),
]


class Explorer:
    def __init__(self):
        self.raw = pd.read_csv(DATA_FILE)
        self.features = [c for c in self.raw.columns if c not in NOT_FEATURES]
        self.years = sorted(int(y) for y in self.raw["year"].unique())
        self.provinces = sorted(self.raw["province"].unique())

        # As in the original study, every column is scaled between 0 and 1 inside each year.
        cols = self.features + [TARGET]
        grouped = self.raw.groupby("year")[cols]
        self.low = grouped.min()
        self.high = grouped.max()
        span = (self.high - self.low).replace(0, 1.0)
        year_index = self.raw["year"]
        self.scaled = (self.raw[cols] - self.low.loc[year_index].to_numpy()) / span.loc[year_index].to_numpy()
        self.scaled["province"] = self.raw["province"]
        self.scaled["year"] = self.raw["year"]

        self.model = ExtraTreesRegressor(n_estimators=500, min_samples_leaf=2, random_state=0, n_jobs=-1)
        self.model.fit(self.scaled[self.features], self.scaled[TARGET])
        self.explainer = shap.TreeExplainer(self.model)

    def _row(self, province, year):
        mask = (self.raw["province"] == province) & (self.raw["year"] == year)
        if not mask.any():
            raise KeyError(f"No data for {province} in {year}")
        index = self.raw.index[mask][0]
        return self.raw.loc[index], self.scaled.loc[index]

    def profile(self, province, year):
        raw, scaled = self._row(province, year)
        inputs = []
        for column, unit, decimals in ADJUSTABLE:
            low, high = float(self.low.loc[year, column]), float(self.high.loc[year, column])
            inputs.append({
                "key": column, "label": LABELS[column], "unit": unit, "decimals": decimals,
                "value": round(float(raw[column]), decimals), "min": round(low, decimals), "max": round(high, decimals),
                "step": 10 ** -decimals if decimals else 1,
            })
        return {
            "province": province, "year": year,
            "actual_share": round(float(raw[TARGET]), 2),
            "actual_position": round(float(scaled[TARGET]), 3),
            "inputs": inputs,
        }

    def predict(self, province, year, overrides=None):
        raw, scaled = self._row(province, year)
        x = scaled[self.features].astype(float).copy()
        changed = []
        for column, value in (overrides or {}).items():
            if column not in [a[0] for a in ADJUSTABLE]:
                raise KeyError(f"'{column}' cannot be changed")
            low, high = float(self.low.loc[year, column]), float(self.high.loc[year, column])
            new = min(1.0, max(0.0, (float(value) - low) / ((high - low) or 1.0)))
            if abs(new - x[column]) > 1e-9:
                changed.append(column)
            x[column] = new
        frame = pd.DataFrame([x.to_numpy()], columns=self.features)
        prediction = float(self.model.predict(frame)[0])
        contributions = self.explainer.shap_values(frame)[0]
        order = np.argsort(-np.abs(contributions))[:6]
        factors = [{
            "key": self.features[i], "label": LABELS.get(self.features[i], self.features[i]),
            "value": round(float(contributions[i]), 4),
            "effect": "raises" if contributions[i] >= 0 else "lowers",
            "level": "low" if x.iloc[i] < 1 / 3 else ("high" if x.iloc[i] > 2 / 3 else "medium"),
        } for i in order]

        year_positions = self.scaled.loc[self.scaled["year"] == year, TARGET].to_numpy()
        rank = int((year_positions > prediction).sum()) + 1
        return {
            "province": province, "year": year,
            "prediction": round(prediction, 3),
            "rank": rank, "total": int(len(year_positions)),
            "actual_position": round(float(scaled[TARGET]), 3),
            "actual_share": round(float(raw[TARGET]), 2),
            "changed_inputs": changed,
            "factors": factors,
            "all_positions": [round(float(v), 3) for v in np.sort(year_positions)],
        }


# Results of the study behind this application (R² on provinces hidden during training).
MODEL_RESULTS = [
    {"model": "Extra Trees", "r2": 0.757, "origin": "added", "in_use": True},
    {"model": "CatBoost", "r2": 0.726, "origin": "added", "in_use": False},
    {"model": "LightGBM", "r2": 0.710, "origin": "added", "in_use": False},
    {"model": "Gradient Boosting", "r2": 0.707, "origin": "added", "in_use": False},
    {"model": "Random Forest", "r2": 0.675, "origin": "added", "in_use": False},
    {"model": "XGBoost", "r2": 0.666, "origin": "original study", "in_use": False},
    {"model": "Elastic Net", "r2": 0.643, "origin": "added", "in_use": False},
    {"model": "k-Nearest Neighbours", "r2": 0.636, "origin": "added", "in_use": False},
    {"model": "Support Vector Regression", "r2": 0.628, "origin": "added", "in_use": False},
    {"model": "Ridge Regression", "r2": 0.583, "origin": "original study", "in_use": False},
    {"model": "Linear Regression", "r2": 0.580, "origin": "original study", "in_use": False},
    {"model": "Decision Tree", "r2": 0.470, "origin": "original study", "in_use": False},
]
