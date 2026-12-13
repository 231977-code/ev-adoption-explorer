import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import app, explorer  # noqa: E402


@pytest.fixture()
def client():
    return app.test_client()


def test_health(client):
    data = client.get("/api/health").get_json()
    assert data["status"] == "ok"
    assert data["provinces"] == 107
    assert data["rows"] == 535


def test_inputs_exclude_fuel_shares():
    for column in ("petrol_share", "diesel_share", "gas_share", "hybrid_electric_share", "electric_share"):
        assert column not in explorer.features
    assert len(explorer.features) == 28


def test_provinces_and_years(client):
    data = client.get("/api/provinces").get_json()
    assert "Firenze" in data["provinces"]
    assert data["years"] == [2015, 2016, 2017, 2018, 2019]


def test_profile(client):
    data = client.get("/api/profile?province=Firenze&year=2019").get_json()
    assert data["province"] == "Firenze"
    assert len(data["inputs"]) == 5
    for item in data["inputs"]:
        assert item["min"] <= item["value"] <= item["max"]


def test_predict(client):
    data = client.post("/api/predict", json={"province": "Firenze", "year": 2019}).get_json()
    assert 0.0 <= data["prediction"] <= 1.0
    assert 1 <= data["rank"] <= data["total"] == 107
    assert len(data["factors"]) == 6
    assert all(f["effect"] in ("raises", "lowers") for f in data["factors"])
    assert all(f["level"] in ("low", "medium", "high") for f in data["factors"])


def test_what_if_changes_prediction(client):
    base = client.post("/api/predict", json={"province": "Agrigento", "year": 2019}).get_json()
    profile = client.get("/api/profile?province=Agrigento&year=2019").get_json()
    euro5 = next(i for i in profile["inputs"] if i["key"] == "euro5")
    changed = client.post("/api/predict", json={"province": "Agrigento", "year": 2019, "overrides": {"euro5": euro5["max"]}}).get_json()
    assert changed["changed_inputs"] == ["euro5"]
    assert changed["prediction"] > base["prediction"]


def test_unknown_province(client):
    assert client.post("/api/predict", json={"province": "Nowhere", "year": 2019}).status_code == 400
    assert client.get("/api/profile?province=Nowhere&year=2019").status_code == 404


def test_models(client):
    data = client.get("/api/models").get_json()
    assert data["models"][0]["model"] == "Extra Trees"
    assert sum(m["in_use"] for m in data["models"]) == 1
