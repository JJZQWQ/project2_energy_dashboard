from __future__ import annotations

import pickle
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = PROJECT_ROOT.parent
DATA_DIR = WORKSPACE_ROOT / "项目2资料" / "数据集"
MODELS_DIR = PROJECT_ROOT / "models"

SESSION_FILE = DATA_DIR / "nvv2t_md.csv"
BATTERY_FILE = DATA_DIR / "dsv13r2.csv"

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def require_lightgbm():
    try:
        from lightgbm import LGBMClassifier, LGBMRegressor
    except ModuleNotFoundError as exc:
        raise SystemExit(
            "LightGBM is not installed. Run: python -m pip install -r requirements.txt"
        ) from exc
    return LGBMClassifier, LGBMRegressor


def split_frame(df: pd.DataFrame, test_ratio: float = 0.2) -> tuple[pd.DataFrame, pd.DataFrame]:
    shuffled = df.sample(frac=1.0, random_state=42).reset_index(drop=True)
    split_at = max(1, int(len(shuffled) * (1 - test_ratio)))
    train = shuffled.iloc[:split_at].copy()
    test = shuffled.iloc[split_at:].copy()
    if test.empty:
        test = train.copy()
    return train, test


def metric_regression(actual: pd.Series, predicted) -> dict[str, float]:
    pairs = [(float(a), float(p)) for a, p in zip(actual, predicted)]
    mae = sum(abs(a - p) for a, p in pairs) / len(pairs)
    mse = sum((a - p) ** 2 for a, p in pairs) / len(pairs)
    mean_actual = sum(a for a, _ in pairs) / len(pairs)
    ss_tot = sum((a - mean_actual) ** 2 for a, _ in pairs) or 1.0
    ss_res = sum((a - p) ** 2 for a, p in pairs)
    return {"mae": round(mae, 4), "mse": round(mse, 4), "r2": round(1 - ss_res / ss_tot, 4)}


def metric_classification(actual: pd.Series, predicted) -> dict[str, float]:
    pairs = [(str(a), str(p)) for a, p in zip(actual, predicted)]
    accuracy = sum(1 for a, p in pairs if a == p) / len(pairs)
    return {"accuracy": round(accuracy, 4)}


def clean_session_data() -> pd.DataFrame:
    if not SESSION_FILE.exists():
        raise SystemExit(f"Missing training data: {SESSION_FILE}")
    df = pd.read_csv(SESSION_FILE)
    required = [
        "kwhTotal",
        "charging_fees",
        "startTime",
        "endTime",
        "chargeTimeHrs",
        "weekday",
        "platform",
        "stationId",
        "locationId",
        "userId",
        "managerVehicle",
        "facilityType",
    ]
    missing = [name for name in required if name not in df.columns]
    if missing:
        raise SystemExit(f"{SESSION_FILE} missing columns: {missing}")

    for name in [
        "kwhTotal",
        "charging_fees",
        "startTime",
        "endTime",
        "chargeTimeHrs",
        "stationId",
        "locationId",
        "userId",
        "managerVehicle",
        "facilityType",
    ]:
        df[name] = pd.to_numeric(df[name], errors="coerce")
    df["weekday"] = df["weekday"].astype(str).str.strip()
    df["platform"] = df["platform"].astype(str).str.strip().str.lower()
    df = df.dropna(subset=["kwhTotal", "startTime", "endTime", "chargeTimeHrs"])
    df = df[df["chargeTimeHrs"] > 0]
    duration_gap = df["endTime"] - df["startTime"]
    df["duration_gap"] = duration_gap.where(duration_gap >= 0, duration_gap + 24).clip(lower=0)
    df["is_weekend"] = df["weekday"].isin(["Sat", "Sun"]).astype(int)
    return df.reset_index(drop=True)


def find_column(df: pd.DataFrame, prefix: str) -> str:
    for column in df.columns:
        if column.startswith(prefix):
            return column
    raise SystemExit(f"{BATTERY_FILE} missing column starting with {prefix!r}")


def clean_battery_data() -> tuple[pd.DataFrame, dict[str, str]]:
    if not BATTERY_FILE.exists():
        raise SystemExit(f"Missing training data: {BATTERY_FILE}")
    df = pd.read_csv(BATTERY_FILE)
    columns = {
        "soc": "soc",
        "pack_voltage": find_column(df, "pack_voltage"),
        "charge_current": find_column(df, "charge_current"),
        "max_cell_voltage": find_column(df, "max_cell_voltage"),
        "min_cell_voltage": find_column(df, "min_cell_voltage"),
        "max_temperature": find_column(df, "max_temperature"),
        "min_temperature": find_column(df, "min_temperature"),
        "available_energy": find_column(df, "available_energy"),
        "available_capacity": find_column(df, "available_capacity"),
    }
    renamed = df[list(columns.values())].copy()
    renamed.columns = list(columns.keys())
    for name in renamed.columns:
        renamed[name] = pd.to_numeric(renamed[name], errors="coerce")
    renamed = renamed.dropna().reset_index(drop=True)
    renamed["currentSoc"] = renamed["soc"]
    renamed["target_remaining_soc"] = renamed["soc"].shift(-1).fillna(renamed["soc"])
    return renamed, columns


def build_features(
    df: pd.DataFrame,
    features: list[str],
    categorical: list[str],
    mappings: dict[str, dict[str, int]] | None = None,
) -> tuple[pd.DataFrame, dict[str, Any], dict[str, dict[str, int]]]:
    result = pd.DataFrame(index=df.index)
    defaults: dict[str, Any] = {}
    categorical_maps = mappings or {}
    for feature in features:
        if feature in categorical:
            values = df[feature].astype(str).fillna("")
            if feature not in categorical_maps:
                categories = sorted(item for item in values.unique() if item)
                categorical_maps[feature] = {item: idx for idx, item in enumerate(categories)}
            default = values.mode().iloc[0] if not values.mode().empty else ""
            defaults[feature] = default
            result[feature] = values.map(categorical_maps[feature]).fillna(-1).astype(float)
        else:
            values = pd.to_numeric(df[feature], errors="coerce")
            default = float(values.median()) if values.notna().any() else 0.0
            defaults[feature] = default
            result[feature] = values.fillna(default).astype(float)
    return result, defaults, categorical_maps


def build_feature_ranges(df: pd.DataFrame, features: list[str], categorical: list[str]) -> dict[str, Any]:
    ranges: dict[str, Any] = {}
    for feature in features:
        if feature in categorical:
            values = sorted(str(item) for item in df[feature].dropna().astype(str).unique() if str(item))
            ranges[feature] = {"type": "categorical", "values": values}
            continue
        values = pd.to_numeric(df[feature], errors="coerce").dropna()
        if values.empty:
            continue
        ranges[feature] = {
            "type": "numeric",
            "min": round(float(values.min()), 6),
            "max": round(float(values.max()), 6),
        }
    return ranges


def save_bundle(name: str, bundle: dict[str, Any]) -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    path = MODELS_DIR / f"{name}_lightgbm.pkl"
    with path.open("wb") as f:
        pickle.dump(bundle, f)
    print(f"saved {path}")


def train_regressor(
    name: str,
    df: pd.DataFrame,
    features: list[str],
    target: str,
    label: str,
    unit: str,
    categorical: list[str],
    sample_input: dict[str, Any],
    clip_min: float | None = None,
    clip_max: float | None = None,
    round_digits: int = 3,
) -> None:
    _, LGBMRegressor = require_lightgbm()
    train, test = split_frame(df)
    x_train, defaults, mappings = build_features(train, features, categorical)
    x_test, _, _ = build_features(test, features, categorical, mappings)
    y_train = pd.to_numeric(train[target], errors="coerce").fillna(0)
    y_test = pd.to_numeric(test[target], errors="coerce").fillna(0)

    model = LGBMRegressor(
        n_estimators=120,
        learning_rate=0.06,
        num_leaves=31,
        random_state=42,
        verbosity=-1,
    )
    model.fit(x_train, y_train)
    predictions = model.predict(x_test)
    metrics = metric_regression(y_test, predictions)
    sample_frame, _, _ = build_features(pd.DataFrame([sample_input]), features, categorical, mappings)
    sample_prediction = float(model.predict(sample_frame)[0])
    if clip_min is not None:
        sample_prediction = max(clip_min, sample_prediction)
    if clip_max is not None:
        sample_prediction = min(clip_max, sample_prediction)

    save_bundle(
        name,
        {
            "task_type": "regression",
            "target": {
                "charge_time": "chargeTimeHrs",
                "fee": "charging_fees",
                "remaining_soc": "remainingSoc",
            }.get(name, target),
            "label": label,
            "unit": unit,
            "algorithm": "LightGBM Regressor",
            "model": model,
            "features": features,
            "categorical_maps": mappings,
            "feature_ranges": build_feature_ranges(df, features, categorical),
            "defaults": defaults,
            "metrics": metrics,
            "sample_input": sample_input,
            "sample_prediction": round(sample_prediction, round_digits),
            "weekday_options": WEEKDAYS,
            "platform_options": sorted(df["platform"].astype(str).unique()) if "platform" in df.columns else [],
            "clip_min": clip_min,
            "clip_max": clip_max,
            "round_digits": round_digits,
            "trained_at": datetime.now().isoformat(timespec="seconds"),
            "training_file": str(SESSION_FILE if name != "remaining_soc" else BATTERY_FILE),
        },
    )
    print(f"{name}: {metrics}")


def train_classifier(
    name: str,
    df: pd.DataFrame,
    features: list[str],
    target: str,
    label: str,
    unit: str,
    categorical: list[str],
    sample_input: dict[str, Any],
) -> None:
    LGBMClassifier, _ = require_lightgbm()
    train, test = split_frame(df)
    x_train, defaults, mappings = build_features(train, features, categorical)
    x_test, _, _ = build_features(test, features, categorical, mappings)
    y_train = train[target].astype(str)
    y_test = test[target].astype(str)

    model = LGBMClassifier(
        n_estimators=120,
        learning_rate=0.06,
        num_leaves=31,
        random_state=42,
        verbosity=-1,
    )
    model.fit(x_train, y_train)
    predictions = model.predict(x_test)
    metrics = metric_classification(y_test, predictions)
    sample_frame, _, _ = build_features(pd.DataFrame([sample_input]), features, categorical, mappings)
    sample_prediction = str(model.predict(sample_frame)[0])

    save_bundle(
        name,
        {
            "task_type": "classification",
            "target": target,
            "label": label,
            "unit": unit,
            "algorithm": "LightGBM Classifier",
            "model": model,
            "features": features,
            "categorical_maps": mappings,
            "feature_ranges": build_feature_ranges(df, features, categorical),
            "defaults": defaults,
            "metrics": metrics,
            "sample_input": sample_input,
            "sample_prediction": sample_prediction,
            "weekday_options": WEEKDAYS,
            "platform_options": sorted(df["platform"].astype(str).unique()) if "platform" in df.columns else [],
            "trained_at": datetime.now().isoformat(timespec="seconds"),
            "training_file": str(SESSION_FILE),
        },
    )
    print(f"{name}: {metrics}")


def main() -> None:
    sessions = clean_session_data()
    battery, _ = clean_battery_data()

    session_features = [
        "kwhTotal",
        "charging_fees",
        "startTime",
        "endTime",
        "weekday",
        "platform",
        "stationId",
        "locationId",
        "managerVehicle",
        "facilityType",
        "duration_gap",
        "is_weekend",
    ]
    sample_session = {
        "kwhTotal": 8.5,
        "charging_fees": 0.8,
        "chargeTimeHrs": 2.0,
        "startTime": 15,
        "endTime": 17,
        "weekday": "Tue",
        "platform": "android",
        "stationId": int(sessions["stationId"].median()),
        "locationId": int(sessions["locationId"].median()),
        "userId": int(sessions["userId"].median()),
        "managerVehicle": 0,
        "facilityType": 3,
        "duration_gap": 2,
        "is_weekend": 0,
    }

    train_regressor(
        "charge_time",
        sessions,
        session_features,
        "chargeTimeHrs",
        "Predicted charging time",
        "hours",
        ["weekday", "platform"],
        sample_session,
        clip_min=0,
    )
    train_regressor(
        "fee",
        sessions,
        [name for name in session_features if name != "charging_fees"],
        "charging_fees",
        "Predicted charging fee",
        "yuan",
        ["weekday", "platform"],
        sample_session,
        clip_min=0,
        round_digits=2,
    )
    platform_features = [
        "kwhTotal",
        "charging_fees",
        "chargeTimeHrs",
        "weekday",
        "userId",
        "stationId",
        "locationId",
        "managerVehicle",
        "facilityType",
        "duration_gap",
        "is_weekend",
    ]
    train_classifier(
        "platform",
        sessions,
        platform_features,
        "platform",
        "Predicted charging platform",
        "platform",
        ["weekday"],
        sample_session,
    )

    battery_features = [
        "currentSoc",
        "charge_current",
        "available_energy",
        "available_capacity",
        "max_temperature",
        "min_temperature",
    ]
    sample_battery = {
        "currentSoc": 55,
        "charge_current": -18,
        "available_energy": 8.06,
        "available_capacity": 27.5,
        "max_temperature": 35,
        "min_temperature": 30,
    }
    train_regressor(
        "remaining_soc",
        battery,
        battery_features,
        "target_remaining_soc",
        "Predicted remaining SOC",
        "%",
        [],
        sample_battery,
        clip_min=0,
        clip_max=100,
        round_digits=2,
    )


if __name__ == "__main__":
    main()
