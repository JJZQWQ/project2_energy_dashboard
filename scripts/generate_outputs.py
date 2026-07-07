from __future__ import annotations

import csv
import json
import math
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from statistics import mean


ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parent
DATA_DIR = WORKSPACE / "项目2资料" / "数据集"
STATIC_DATA_DIR = ROOT / "static" / "data"
OUTPUT_DIR = ROOT / "outputs"


def parse_record_time(value: str) -> datetime | None:
    value = value.strip()
    for fmt in ("%Y%m%d%H%M%S", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return None


def to_float(value: str, default: float | None = None) -> float | None:
    try:
        if value is None or str(value).strip() == "":
            return default
        return float(value)
    except ValueError:
        return default


def load_battery_rows() -> list[dict]:
    path = DATA_DIR / "dsv13r2.csv"
    rows = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            dt = parse_record_time(row["record_time"])
            if not dt:
                continue
            item = {
                "record_time": dt,
                "hour": dt.strftime("%Y-%m-%d %H:00"),
                "date": dt.strftime("%Y-%m-%d"),
                "hour_of_day": dt.hour,
                "soc": to_float(row["soc"]),
                "pack_voltage": to_float(row["pack_voltage (V)"]),
                "charge_current": to_float(row["charge_current (A)"]),
                "max_cell_voltage": to_float(row["max_cell_voltage (V)"]),
                "min_cell_voltage": to_float(row["min_cell_voltage (V)"]),
                "max_temperature": to_float(row["max_temperature (℃)"]),
                "min_temperature": to_float(row["min_temperature (℃)"]),
                "available_energy": to_float(row["available_energy (kw)"]),
                "available_capacity": to_float(row["available_capacity (Ah)"]),
            }
            if all(v is not None for k, v in item.items() if k not in {"record_time", "hour", "date"}):
                rows.append(item)
    return rows


def load_session_rows() -> list[dict]:
    path = DATA_DIR / "nvv2t_md.csv"
    rows = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            created = parse_record_time(row["created"])
            ended = parse_record_time(row["ended"])
            charge_time = to_float(row["chargeTimeHrs"])
            kwh = to_float(row["kwhTotal"])
            fees = to_float(row["charging_fees"])
            if not created or not ended or charge_time is None or kwh is None or fees is None:
                continue
            rows.append(
                {
                    "sessionId": row["sessionId"],
                    "created": created,
                    "ended": ended,
                    "date": created.strftime("%Y-%m-%d"),
                    "week": created.strftime("%G-W%V"),
                    "month": created.strftime("%Y-%m"),
                    "kwhTotal": kwh,
                    "charging_fees": fees,
                    "startTime": int(float(row["startTime"])),
                    "endTime": int(float(row["endTime"])),
                    "chargeTimeHrs": charge_time,
                    "weekday": row["weekday"],
                    "platform": row["platform"],
                    "userId": row["userId"],
                    "stationId": row["stationId"],
                    "locationId": row["locationId"],
                    "managerVehicle": int(float(row["managerVehicle"])),
                    "facilityType": int(float(row["facilityType"])),
                }
            )
    return rows


def grouped(rows: list[dict], key: str) -> dict[str, list[dict]]:
    result: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        result[str(row[key])].append(row)
    return dict(result)


def round2(value: float) -> float:
    return round(value, 2)


def build_battery_statistics(rows: list[dict]) -> dict[str, list[dict]]:
    by_hour = grouped(rows, "hour")
    ordered_hours = sorted(by_hour)

    voltage_current = []
    temperature = []
    energy_capacity = []
    current_stats = []
    cell_voltage = []
    voltage_current_change_rate = []

    for hour in ordered_hours:
        items = sorted(by_hour[hour], key=lambda x: x["record_time"])
        voltage_current.append(
            {
                "hour": hour,
                "avg_pack_voltage": round2(mean(x["pack_voltage"] for x in items)),
                "avg_charge_current": round2(mean(abs(x["charge_current"]) for x in items)),
            }
        )
        temperature.append(
            {
                "hour": hour,
                "max_temperature": round2(max(x["max_temperature"] for x in items)),
                "min_temperature": round2(min(x["min_temperature"] for x in items)),
            }
        )
        energy_capacity.append(
            {
                "hour": hour,
                "total_available_energy": round2(sum(x["available_energy"] for x in items)),
                "total_available_capacity": round2(sum(x["available_capacity"] for x in items)),
                "record_count": len(items),
            }
        )
        currents = [abs(x["charge_current"]) for x in items]
        current_stats.append(
            {
                "hour": hour,
                "avg_charge_current": round2(mean(currents)),
                "max_charge_current": round2(max(currents)),
                "record_count": len(items),
            }
        )
        cell_voltage.append(
            {
                "hour": hour,
                "max_cell_voltage": round(mean(x["max_cell_voltage"] for x in items), 3),
                "min_cell_voltage": round(mean(x["min_cell_voltage"] for x in items), 3),
                "record_count": len(items),
            }
        )
        if len(items) > 1:
            first = items[0]
            last = items[-1]
            voltage_current_change_rate.append(
                {
                    "hour": hour,
                    "pack_voltage_change": round2(last["pack_voltage"] - first["pack_voltage"]),
                    "charge_current_change": round2(abs(last["charge_current"]) - abs(first["charge_current"])),
                    "record_count": len(items),
                }
            )

    soc_bins = [("0-20%", 0, 20), ("20-40%", 20, 40), ("40-60%", 40, 60), ("60-80%", 60, 80), ("80-100%", 80, 101)]
    soc_temperature = []
    soc_temperature_variance = []
    for name, low, high in soc_bins:
        items = [x for x in rows if low <= x["soc"] < high]
        if not items:
            continue
        avg_max = mean(x["max_temperature"] for x in items)
        avg_min = mean(x["min_temperature"] for x in items)
        soc_temperature.append(
            {
                "segment": name,
                "avg_max_temperature": round2(avg_max),
                "avg_min_temperature": round2(avg_min),
                "count": len(items),
            }
        )
        soc_temperature_variance.append(
            {
                "segment": name,
                "avg_max_temperature": round2(avg_max),
                "avg_min_temperature": round2(avg_min),
                "max_temperature_variance": round2(mean((x["max_temperature"] - avg_max) ** 2 for x in items)),
                "min_temperature_variance": round2(mean((x["min_temperature"] - avg_min) ** 2 for x in items)),
                "record_count": len(items),
            }
        )

    by_hour_of_day = grouped(rows, "hour_of_day")
    hourly_soc = [
        {
            "hour": int(hour),
            "avg_soc": round2(mean(x["soc"] for x in items)),
            "count": len(items),
        }
        for hour, items in sorted(by_hour_of_day.items(), key=lambda kv: int(kv[0]))
    ]

    heatmap_groups: dict[tuple[str, int], list[float]] = defaultdict(list)
    for row in rows:
        heatmap_groups[(row["date"], row["hour_of_day"])].append(row["soc"])
    soc_heatmap = [
        {"date": date, "hour": hour, "avg_soc": round2(mean(values))}
        for (date, hour), values in sorted(heatmap_groups.items())
    ]

    sorted_rows = sorted(rows, key=lambda x: x["record_time"])
    rate_groups: dict[int, list[float]] = defaultdict(list)
    for prev, cur in zip(sorted_rows, sorted_rows[1:]):
        delta_hours = (cur["record_time"] - prev["record_time"]).total_seconds() / 3600
        if 0 < delta_hours <= 1:
            rate_groups[cur["hour_of_day"]].append((cur["soc"] - prev["soc"]) / delta_hours)
    charging_rate = [
        {"hour": hour, "avg_soc_rate": round2(mean(values)), "count": len(values)}
        for hour, values in sorted(rate_groups.items())
        if values
    ]

    soc_charge_rate_groups: dict[int, list[float]] = defaultdict(list)
    charging_rows = [x for x in sorted_rows if x["charge_current"] < 0]
    for prev, cur in zip(charging_rows, charging_rows[1:]):
        delta_minutes = (cur["record_time"] - prev["record_time"]).total_seconds() / 60
        if 0 < delta_minutes <= 60:
            soc_charge_rate_groups[cur["hour_of_day"]].append((cur["soc"] - prev["soc"]) / delta_minutes)
    soc_charge_rate = [
        {"hour": hour, "avg_soc_charge_rate": round2(mean(values)), "record_count": len(values)}
        for hour, values in sorted(soc_charge_rate_groups.items())
        if values
    ]

    performance_report = Counter()
    for row in rows:
        if row["max_temperature"] >= 45 or row["min_temperature"] <= -10:
            performance_report["temperature_risk"] += 1
        elif row["pack_voltage"] < 300 or row["pack_voltage"] > 380:
            performance_report["voltage_risk"] += 1
        elif abs(row["charge_current"]) > 80:
            performance_report["current_risk"] += 1
        elif row["soc"] < 20:
            performance_report["low_soc_watch"] += 1
        else:
            performance_report["normal"] += 1

    return {
        "voltage_current": voltage_current,
        "temperature": temperature,
        "soc_temperature": soc_temperature,
        "soc_temperature_variance": soc_temperature_variance,
        "energy_capacity": energy_capacity,
        "current_stats": current_stats,
        "cell_voltage": cell_voltage,
        "voltage_current_change_rate": voltage_current_change_rate,
        "hourly_soc": hourly_soc,
        "soc_heatmap": soc_heatmap,
        "charging_rate": charging_rate,
        "soc_charge_rate": soc_charge_rate,
        "performance_report": [
            {"category": key, "record_count": performance_report[key]}
            for key in ["normal", "low_soc_watch", "temperature_risk", "voltage_risk", "current_risk"]
            if performance_report[key]
        ],
    }


def build_session_statistics(rows: list[dict]) -> dict[str, list[dict]]:
    daily_counter = Counter(row["date"] for row in rows)
    weekly_counter = Counter(row["week"] for row in rows)
    monthly_counter = Counter(row["month"] for row in rows)
    weekday_counter = Counter(row["weekday"] for row in rows)
    platform_counter = Counter(row["platform"] for row in rows)

    bins = [
        ("0-0.5h", 0, 0.5),
        ("0.5-1h", 0.5, 1),
        ("1-2h", 1, 2),
        ("2-4h", 2, 4),
        ("4-8h", 4, 8),
        ("8h+", 8, math.inf),
    ]
    time_distribution = []
    for label, low, high in bins:
        count = sum(1 for x in rows if low <= x["chargeTimeHrs"] < high)
        time_distribution.append({"range": label, "count": count, "ratio": round2(count / len(rows) * 100)})

    speed_groups: dict[int, list[float]] = defaultdict(list)
    for row in rows:
        if row["chargeTimeHrs"] > 0:
            speed_groups[row["startTime"]].append(row["kwhTotal"] / row["chargeTimeHrs"])
    average_charge_speed = [
        {
            "start_hour": f"{hour:02d}",
            "avg_charge_speed": round2(mean(values)),
            "record_count": len(values),
        }
        for hour, values in sorted(speed_groups.items())
        if values
    ]

    return {
        "daily_charge_counts": [{"date": k, "count": daily_counter[k]} for k in sorted(daily_counter)],
        "weekly_charge_counts": [{"week": k, "count": weekly_counter[k]} for k in sorted(weekly_counter)],
        "monthly_charge_counts": [{"month": k, "count": monthly_counter[k]} for k in sorted(monthly_counter)],
        "weekday_charge_counts": [{"weekday": k, "count": weekday_counter[k]} for k in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"] if k in weekday_counter],
        "platform_counts": [{"platform": k, "count": v} for k, v in sorted(platform_counter.items())],
        "charge_time_distribution": time_distribution,
        "average_charge_speed": average_charge_speed,
    }


class KNNRegressor:
    def __init__(self, rows: list[dict], feature_names: list[str], target_name: str, k: int = 7):
        self.feature_names = feature_names
        self.target_name = target_name
        self.k = k
        self.weekday_map = {v: i for i, v in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])}
        platforms = sorted({row["platform"] for row in rows})
        self.platform_map = {v: i for i, v in enumerate(platforms)}
        vectors = [(self.vectorize(row), float(row[target_name])) for row in rows]
        split = max(1, int(len(vectors) * 0.8))
        self.train = vectors[:split]
        self.test = vectors[split:] or vectors[:]
        width = len(feature_names)
        self.means = [mean(vector[i] for vector, _ in self.train) for i in range(width)]
        self.stds = []
        for i in range(width):
            variance = mean((vector[i] - self.means[i]) ** 2 for vector, _ in self.train)
            self.stds.append(math.sqrt(variance) or 1.0)
        self.train_scaled = [(self.scale(vector), target) for vector, target in self.train]

    def vectorize(self, row: dict) -> list[float]:
        values = []
        for name in self.feature_names:
            if name == "weekday":
                values.append(float(self.weekday_map.get(row.get(name), 0)))
            elif name == "platform":
                values.append(float(self.platform_map.get(row.get(name), 0)))
            else:
                values.append(float(row.get(name, 0) or 0))
        return values

    def scale(self, vector: list[float]) -> list[float]:
        return [(value - self.means[i]) / self.stds[i] for i, value in enumerate(vector)]

    def predict(self, row: dict) -> float:
        vector = self.scale(self.vectorize(row))
        return self.predict_scaled(vector)

    def predict_scaled(self, vector: list[float]) -> float:
        distances = []
        for train_vector, target in self.train_scaled:
            dist = math.sqrt(sum((vector[i] - train_vector[i]) ** 2 for i in range(len(vector))))
            distances.append((dist, target))
        nearest = sorted(distances, key=lambda x: x[0])[: self.k]
        return mean(target for _, target in nearest)

    def evaluate(self) -> dict:
        actuals = [target for _, target in self.test]
        preds = []
        for vector, _ in self.test:
            preds.append(self.predict_scaled(self.scale(vector)))
        mae = mean(abs(a - p) for a, p in zip(actuals, preds))
        mse = mean((a - p) ** 2 for a, p in zip(actuals, preds))
        actual_mean = mean(actuals)
        ss_tot = sum((a - actual_mean) ** 2 for a in actuals) or 1.0
        ss_res = sum((a - p) ** 2 for a, p in zip(actuals, preds))
        return {"mae": round(mae, 3), "mse": round(mse, 3), "r2": round(1 - ss_res / ss_tot, 3)}


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def build_performance_report(battery: dict[str, list[dict]]) -> list[dict]:
    return battery["performance_report"]


def main() -> None:
    STATIC_DATA_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    battery_rows = load_battery_rows()
    session_rows = load_session_rows()
    battery = build_battery_statistics(battery_rows)
    sessions = build_session_statistics(session_rows)
    performance_report = build_performance_report(battery)

    feature_names = [
        "kwhTotal",
        "charging_fees",
        "startTime",
        "endTime",
        "weekday",
        "platform",
        "managerVehicle",
        "facilityType",
    ]
    model = KNNRegressor(session_rows, feature_names, "chargeTimeHrs")
    sample_input = {
        "kwhTotal": 8.5,
        "charging_fees": 0.8,
        "startTime": 15,
        "endTime": 17,
        "weekday": "Tue",
        "platform": "android",
        "managerVehicle": 0,
        "facilityType": 3,
    }

    summary = {
        "battery_rows": len(battery_rows),
        "session_rows": len(session_rows),
        "avg_soc": round2(mean(x["soc"] for x in battery_rows)),
        "avg_charge_time": round2(mean(x["chargeTimeHrs"] for x in session_rows)),
        "avg_kwh": round2(mean(x["kwhTotal"] for x in session_rows)),
        "avg_fee": round2(mean(x["charging_fees"] for x in session_rows)),
        "max_temperature": max(x["max_temperature"] for x in battery_rows),
        "min_temperature": min(x["min_temperature"] for x in battery_rows),
    }

    payload = {
        "summary": summary,
        "battery": battery,
        "sessions": {**sessions, "performance_report": performance_report},
        "model": {
            "target": "chargeTimeHrs",
            "algorithm": "KNNRegressor(k=7, standard library implementation)",
            "features": feature_names,
            "metrics": model.evaluate(),
            "sample_input": sample_input,
            "sample_prediction": round(model.predict(sample_input), 3),
            "weekday_options": list(model.weekday_map.keys()),
            "platform_options": list(model.platform_map.keys()),
        },
    }

    with (STATIC_DATA_DIR / "dashboard.json").open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    write_csv(OUTPUT_DIR / "voltage_current.csv", battery["voltage_current"])
    write_csv(OUTPUT_DIR / "temperature.csv", battery["temperature"])
    write_csv(OUTPUT_DIR / "temperature_trend.csv", battery["temperature"])
    write_csv(OUTPUT_DIR / "soc_temperature.csv", battery["soc_temperature"])
    write_csv(OUTPUT_DIR / "soc_temperature_variance.csv", battery["soc_temperature_variance"])
    write_csv(OUTPUT_DIR / "cell_voltage.csv", battery["cell_voltage"])
    write_csv(OUTPUT_DIR / "energy_capacity.csv", battery["energy_capacity"])
    write_csv(OUTPUT_DIR / "charge_current_stats.csv", battery["current_stats"])
    write_csv(OUTPUT_DIR / "voltage_current_change_rate.csv", battery["voltage_current_change_rate"])
    write_csv(OUTPUT_DIR / "soc_charge_rate.csv", battery["soc_charge_rate"])
    write_csv(OUTPUT_DIR / "daily_charge_counts.csv", sessions["daily_charge_counts"])
    write_csv(OUTPUT_DIR / "weekly_charge_counts.csv", sessions["weekly_charge_counts"])
    write_csv(OUTPUT_DIR / "monthly_charge_counts.csv", sessions["monthly_charge_counts"])
    write_csv(OUTPUT_DIR / "charge_time_distribution.csv", sessions["charge_time_distribution"])
    write_csv(OUTPUT_DIR / "hourly_soc.csv", battery["hourly_soc"])
    write_csv(OUTPUT_DIR / "average_charge_speed.csv", sessions["average_charge_speed"])
    write_csv(OUTPUT_DIR / "performance_report.csv", performance_report)

    print(f"Generated {STATIC_DATA_DIR / 'dashboard.json'}")
    print(f"Battery rows: {len(battery_rows)}, session rows: {len(session_rows)}")
    print(f"Sample prediction: {payload['model']['sample_prediction']} hours")


if __name__ == "__main__":
    main()
