from flask import Flask, jsonify, request
from flask_cors import CORS

from model import MODEL_RESULTS, Explorer

app = Flask(__name__)

# Allow the Angular development origin to call this API
CORS(app, origins=["http://localhost:4200", "http://127.0.0.1:4200"])

explorer = Explorer()


@app.route("/")
def home():
    return jsonify({"message": "EV Adoption Explorer back end. See /api/health."})


@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "model": "Extra Trees",
        "provinces": len(explorer.provinces),
        "years": explorer.years,
        "rows": int(len(explorer.raw)),
        "features": len(explorer.features),
    })


@app.route("/api/provinces")
def provinces():
    return jsonify({"provinces": explorer.provinces, "years": explorer.years})


@app.route("/api/profile")
def profile():
    province = request.args.get("province", "")
    try:
        year = int(request.args.get("year", explorer.years[-1]))
        return jsonify(explorer.profile(province, year))
    except (KeyError, ValueError) as error:
        return jsonify({"error": str(error).strip("'\"")}), 404


@app.route("/api/predict", methods=["POST"])
def predict():
    body = request.get_json(silent=True) or {}
    try:
        year = int(body.get("year", explorer.years[-1]))
        result = explorer.predict(body.get("province", ""), year, body.get("overrides") or {})
        return jsonify(result)
    except (KeyError, ValueError, TypeError) as error:
        return jsonify({"error": str(error).strip("'\"")}), 400


@app.route("/api/models")
def models():
    return jsonify({"metric": "R² on provinces hidden during training", "models": MODEL_RESULTS})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
