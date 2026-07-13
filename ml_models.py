from __future__ import annotations

import pickle
from pathlib import Path
from typing import Any

import pandas as pd


ROOT = Path(__file__).resolve().parent
MODELS_DIR = ROOT / "models"

MODEL_FILES = {
    "charge_time": MODELS_DIR / "charge_time_lightgbm.pkl",
    "remaining_soc": MODELS_DIR / "remaining_soc_lightgbm.pkl",
    "fee": MODELS_DIR / "fee_lightgbm.pkl",
    "platform": MODELS_DIR / "platform_lightgbm.pkl",
}


class ModelStoreError(RuntimeError):
    pass


def _load_bundle(target: str) -> dict[str, Any]:
    path = MODEL_FILES.get(target)
    if path is None:
        raise ModelStoreError(f"unknown prediction target: {target}")
    if not path.exists():
        raise ModelStoreError(
            "LightGBM model files are missing. Run: "
            "python scripts/train_lightgbm_models.py"
        )
    try:
        with path.open("rb") as f:
            return pickle.load(f)
    except Exception as exc:
        raise ModelStoreError(f"failed to load LightGBM model {path}: {exc}") from exc


def _number(value: Any, default: float) -> float:
    try:
        if value is None or value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _build_frame(bundle: dict[str, Any], payload: dict[str, Any]) -> pd.DataFrame:
    row: dict[str, float] = {}
    features: list[str] = bundle["features"]
    defaults: dict[str, Any] = bundle.get("defaults", {})
    categorical_maps: dict[str, dict[str, int]] = bundle.get("categorical_maps", {})

    for feature in features:
        default = defaults.get(feature, 0)
        value = payload.get(feature, default)
        if feature in categorical_maps:
            mapping = categorical_maps[feature]
            row[feature] = float(mapping.get(str(value), mapping.get(str(default), -1)))
        else:
            row[feature] = _number(value, float(default or 0))
    return pd.DataFrame([row], columns=features)


def _range_warnings(bundle: dict[str, Any], payload: dict[str, Any]) -> list[dict[str, Any]]:
    warnings: list[dict[str, Any]] = []
    ranges: dict[str, Any] = bundle.get("feature_ranges", {})
    defaults: dict[str, Any] = bundle.get("defaults", {})

    for feature, spec in ranges.items():
        value = payload.get(feature, defaults.get(feature))
        if value in (None, ""):
            continue
        if spec.get("type") == "categorical":
            allowed = {str(item) for item in spec.get("values", [])}
            if str(value) not in allowed:
                warnings.append({"feature": feature, "value": value, "allowed": sorted(allowed)})
            continue
        numeric = _number(value, float("nan"))
        if pd.isna(numeric):
            continue
        min_value = float(spec["min"])
        max_value = float(spec["max"])
        if numeric < min_value or numeric > max_value:
            warnings.append({"feature": feature, "value": numeric, "min": min_value, "max": max_value})
    return warnings


def get_model_summary(target: str = "charge_time") -> dict[str, Any]:
    bundle = _load_bundle(target)
    return {
        "target": bundle["target"],
        "algorithm": bundle["algorithm"],
        "features": bundle["features"],
        "metrics": bundle["metrics"],
        "sample_input": bundle["sample_input"],
        "sample_prediction": bundle["sample_prediction"],
        "feature_ranges": bundle.get("feature_ranges", {}),
        "weekday_options": bundle.get("weekday_options", ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]),
        "platform_options": bundle.get("platform_options", ["android", "ios", "web"]),
    }


def predict_with_model(target: str, payload: dict[str, Any]) -> dict[str, Any]:
    bundle = _load_bundle(target)
    frame = _build_frame(bundle, payload)
    range_warnings = _range_warnings(bundle, payload)
    model = bundle["model"]
    prediction = model.predict(frame)[0]

    if bundle["task_type"] == "classification":
        prediction_value = str(prediction)
        response: dict[str, Any] = {
            "target": bundle["target"],
            "label": bundle["label"],
            "prediction": prediction_value,
            "unit": bundle["unit"],
            "input": payload,
            "method": bundle["algorithm"],
            "metrics": bundle["metrics"],
            "out_of_distribution": bool(range_warnings),
            "range_warnings": range_warnings,
        }
        if hasattr(model, "predict_proba"):
            probabilities = model.predict_proba(frame)[0]
            classes = [str(item) for item in getattr(model, "classes_", [])]
            response["distribution"] = [
                {"platform": cls, "probability": round(float(prob), 4)}
                for cls, prob in zip(classes, probabilities)
            ]
        return response

    value = round(float(prediction), bundle.get("round_digits", 3))
    if bundle.get("clip_min") is not None:
        value = max(float(bundle["clip_min"]), value)
    if bundle.get("clip_max") is not None:
        value = min(float(bundle["clip_max"]), value)
    return {
        "target": bundle["target"],
        "label": bundle["label"],
        "prediction": value,
        "unit": bundle["unit"],
        "input": payload,
        "method": bundle["algorithm"],
        "metrics": bundle["metrics"],
        "out_of_distribution": bool(range_warnings),
        "range_warnings": range_warnings,
    }
