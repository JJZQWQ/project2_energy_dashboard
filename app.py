from __future__ import annotations

import json
import os
import sys
from io import BytesIO
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs


ROOT = Path(__file__).resolve().parent
STATIC_DIR = ROOT / "static"
DATA_FILE = STATIC_DIR / "data" / "dashboard.json"

sys.path.insert(0, str(ROOT / "scripts"))
from generate_outputs import KNNRegressor, load_session_rows, main as generate_outputs  # noqa: E402
from custom_analysis import ResultStoreError, build_feature_chart, get_feature_payload, load_custom_dashboard, predict_custom  # noqa: E402
from ml_models import ModelStoreError, predict_with_model  # noqa: E402


def ensure_data() -> None:
    if not DATA_FILE.exists():
        generate_outputs()


def load_dashboard() -> dict:
    return load_custom_dashboard()


def build_model() -> KNNRegressor:
    rows = load_session_rows()
    features = load_dashboard()["model"]["features"]
    return KNNRegressor(rows, features, "chargeTimeHrs")


MODEL = None


def predict_charge_time(payload: dict) -> dict:
    try:
        result = predict_with_model("charge_time", payload)
        return {
            "target": result["target"],
            "prediction": result["prediction"],
            "unit": result["unit"],
            "input": result["input"],
            "metrics": result["metrics"],
        }
    except ModelStoreError:
        pass

    global MODEL
    if MODEL is None:
        MODEL = build_model()

    data = load_dashboard()
    sample = data["model"]["sample_input"].copy()
    sample.update(payload)

    for key in ["kwhTotal", "charging_fees", "startTime", "endTime", "managerVehicle", "facilityType"]:
        sample[key] = float(sample.get(key, 0) or 0)
    sample["startTime"] = int(sample["startTime"])
    sample["endTime"] = int(sample["endTime"])
    sample["managerVehicle"] = int(sample["managerVehicle"])
    sample["facilityType"] = int(sample["facilityType"])

    prediction = round(MODEL.predict(sample), 3)
    return {
        "target": "chargeTimeHrs",
        "prediction": prediction,
        "unit": "hours",
        "input": sample,
        "metrics": data["model"]["metrics"],
    }


try:
    from flask import Flask, jsonify, request, send_file, send_from_directory

    app = Flask(__name__, static_folder=str(STATIC_DIR), static_url_path="")

    @app.after_request
    def disable_cache(response):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response

    @app.get("/")
    def index():
        return send_from_directory(STATIC_DIR, "index.html")

    @app.get("/custom")
    def custom_page():
        return send_from_directory(STATIC_DIR, "index.html")

    @app.get("/bda1")
    @app.get("/bda2")
    @app.get("/bda3")
    @app.get("/bda4")
    @app.get("/bda5")
    @app.get("/page4")
    @app.get("/page4ds1")
    @app.get("/page4ds2")
    @app.get("/page4ds3")
    def custom_legacy_page():
        return send_from_directory(STATIC_DIR, "index.html")

    @app.get("/bi")
    def bi_page():
        ensure_data()
        return send_from_directory(STATIC_DIR, "datart.html")

    @app.get("/datart")
    def datart_page():
        ensure_data()
        return send_from_directory(STATIC_DIR, "datart.html")

    @app.get("/shareDashboard/<path:_share_id>")
    def share_dashboard(_share_id):
        ensure_data()
        return send_from_directory(STATIC_DIR, "datart.html")

    @app.get("/api/dashboard")
    def dashboard_api():
        try:
            return jsonify(load_dashboard())
        except ResultStoreError as exc:
            return jsonify({"error": str(exc), "data_source": "mysql_hadoop_results"}), 503

    @app.get("/api/custom/<feature>")
    def custom_feature_api(feature):
        try:
            return jsonify(get_feature_payload(feature))
        except KeyError as exc:
            return jsonify({"error": str(exc)}), 404
        except ResultStoreError as exc:
            return jsonify({"error": str(exc), "data_source": "mysql_hadoop_results"}), 503

    @app.get("/api/custom/<feature>/chart")
    def custom_feature_chart(feature):
        try:
            image = build_feature_chart(feature)
        except KeyError as exc:
            return jsonify({"error": str(exc)}), 404
        except ResultStoreError as exc:
            return jsonify({"error": str(exc), "data_source": "mysql_hadoop_results"}), 503
        except RuntimeError as exc:
            return jsonify({"error": str(exc)}), 501
        return send_file(BytesIO(image), mimetype="image/png", download_name=f"{feature}.png")

    @app.post("/api/predict")
    def predict_api():
        payload = request.get_json(silent=True) or request.form.to_dict()
        return jsonify(predict_charge_time(payload))

    @app.post("/api/custom/predict/<target>")
    def custom_predict_api(target):
        payload = request.get_json(silent=True) or request.form.to_dict()
        try:
            return jsonify(predict_custom(target, payload, predict_charge_time))
        except KeyError as exc:
            return jsonify({"error": str(exc)}), 404
        except ResultStoreError as exc:
            return jsonify({"error": str(exc), "data_source": "mysql_hadoop_results"}), 503

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

except Exception:
    app = None


class FallbackHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        request_path = self.path.split("?", 1)[0]
        if request_path == "/api/dashboard":
            self.send_json(200, load_dashboard())
            return
        if request_path.startswith("/api/custom/") and not request_path.endswith("/chart"):
            ensure_data()
            feature = request_path.split("/")[3]
            try:
                self.send_json(200, get_feature_payload(feature))
            except KeyError as exc:
                self.send_json(404, {"error": str(exc)})
            return
        if request_path == "/health":
            self.send_json(200, {"status": "ok", "server": "stdlib"})
            return
        if request_path in {"/bi", "/datart"} or request_path.startswith("/shareDashboard/"):
            self.path = "/datart.html"
        if request_path in {
            "/",
            "/custom",
            "/bda1",
            "/bda2",
            "/bda3",
            "/bda4",
            "/bda5",
            "/page4",
            "/page4ds1",
            "/page4ds2",
            "/page4ds3",
        }:
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self) -> None:
        if self.path != "/api/predict" and not self.path.startswith("/api/custom/predict/"):
            self.send_json(404, {"error": "not found"})
            return
        length = int(self.headers.get("Content-Length", "0") or 0)
        body = self.rfile.read(length).decode("utf-8")
        try:
            payload = json.loads(body) if body else {}
        except json.JSONDecodeError:
            payload = {k: v[0] for k, v in parse_qs(body).items()}
        try:
            if self.path == "/api/predict":
                self.send_json(200, predict_charge_time(payload))
            else:
                target = self.path.split("/")[4].split("?")[0]
                self.send_json(200, predict_custom(target, payload, predict_charge_time))
        except Exception as exc:
            self.send_json(400, {"error": str(exc)})


def run_fallback(host: str = "127.0.0.1", port: int = 5000) -> None:
    ensure_data()
    try:
        server = ThreadingHTTPServer((host, port), FallbackHandler)
        print(f"Serving Project 2 Energy Dashboard at http://{host}:{port}", flush=True)
        print("Flask is not installed; using the standard-library fallback server.", flush=True)
        with server:
            server.serve_forever(poll_interval=0.5)
    except Exception as exc:
        print(f"Server failed: {exc}", file=sys.stderr, flush=True)
        raise


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5056"))
    debug = os.environ.get("DEBUG", "0") == "1"
    if app is not None:
        app.run(host="127.0.0.1", port=port, debug=debug, use_reloader=debug)
    else:
        run_fallback(port=port)
