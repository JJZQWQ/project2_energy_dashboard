from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
import json
import os
import pickle
from io import BytesIO
from pathlib import Path
from datetime import datetime
from statistics import mean
from typing import Any

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "static" / "data" / "dashboard.json"
WORKSPACE_ROOT = ROOT.parent
DATA_DIR = WORKSPACE_ROOT / "项目2资料" / "数据集"
BATTERY_DATA_FILE = DATA_DIR / "dsv13r2.csv"
BATTERY_MODEL_FILE = ROOT / "models" / "battery_soc_random_forest.pkl"


class ResultStoreError(RuntimeError):
    pass


_ACTIVE_MYSQL_CONN: ContextVar[Any | None] = ContextVar("active_mysql_conn", default=None)


def _load_json() -> dict[str, Any]:
    with DATA_FILE.open("r", encoding="utf-8") as f:
        return json.load(f)


def _data_source() -> str:
    return os.environ.get("ENERGY_DATA_SOURCE", "mysql").strip().lower()


def _env_int(name: str, default: int) -> int:
    try:
        return int(float(os.environ.get(name, str(default))))
    except (TypeError, ValueError):
        return default


def _mysql_config() -> dict[str, Any]:
    timeout = _env_int("ENERGY_DB_TIMEOUT", 3)
    return {
        "host": os.environ.get("ENERGY_DB_HOST", "192.168.26.130"),
        "port": int(os.environ.get("ENERGY_DB_PORT", "3306")),
        "user": os.environ.get("ENERGY_DB_USER", "energy"),
        "password": os.environ.get("ENERGY_DB_PASSWORD", "123456"),
        "database": os.environ.get("ENERGY_DB_NAME", "energy_project2"),
        "charset": "utf8mb4",
        "cursorclass": _dict_cursor_class(),
        "connect_timeout": _env_int("ENERGY_DB_CONNECT_TIMEOUT", timeout),
        "read_timeout": _env_int("ENERGY_DB_READ_TIMEOUT", timeout),
        "write_timeout": _env_int("ENERGY_DB_WRITE_TIMEOUT", timeout),
    }


def _dict_cursor_class():
    try:
        import pymysql
    except Exception as exc:  # pragma: no cover - dependency/environment issue
        raise ResultStoreError("缺少 PyMySQL，请先执行：python -m pip install -r requirements.txt") from exc
    return pymysql.cursors.DictCursor


def _mysql_error(exc: Exception) -> ResultStoreError:
    cfg = _mysql_config_without_cursor()
    return ResultStoreError(
        "Unable to read MySQL result tables. Please confirm Hadoop/MapReduce "
        "results have been written to MySQL and check the connection: "
        f"{cfg['user']}@{cfg['host']}:{cfg['port']}/{cfg['database']}. "
        "You can override it with ENERGY_DB_HOST, ENERGY_DB_USER, "
        "ENERGY_DB_PASSWORD and ENERGY_DB_TIMEOUT. "
        f"Original error: {type(exc).__name__}: {exc}"
    )


@contextmanager
def _mysql_connection():
    existing = _ACTIVE_MYSQL_CONN.get()
    if existing is not None:
        yield existing
        return

    try:
        import pymysql

        with pymysql.connect(**_mysql_config()) as conn:
            token = _ACTIVE_MYSQL_CONN.set(conn)
            try:
                yield conn
            finally:
                _ACTIVE_MYSQL_CONN.reset(token)
    except ResultStoreError:
        raise
    except Exception as exc:
        raise _mysql_error(exc) from exc


def _query_mysql(sql: str) -> list[dict[str, Any]]:
    try:
        import pymysql

        conn = _ACTIVE_MYSQL_CONN.get()
        if conn is not None:
            with conn.cursor() as cursor:
                cursor.execute(sql)
                return list(cursor.fetchall())

        with pymysql.connect(**_mysql_config()) as conn:
            with conn.cursor() as cursor:
                cursor.execute(sql)
                return list(cursor.fetchall())
    except ResultStoreError:
        raise
    except Exception as exc:
        raise _mysql_error(exc) from exc
        cfg = _mysql_config_without_cursor()
        raise ResultStoreError(
            "无法读取 MySQL 结果表。请确认 Hadoop 结果已导入 MySQL，并确认连接配置："
            f"{cfg['user']}@{cfg['host']}:{cfg['port']}/{cfg['database']}。"
            "可通过环境变量 ENERGY_DB_HOST、ENERGY_DB_USER、ENERGY_DB_PASSWORD 修改。"
            f" 原始错误：{type(exc).__name__}: {exc}"
        ) from exc


def _query_mysql_optional(sql: str) -> list[dict[str, Any]]:
    try:
        return _query_mysql(sql)
    except ResultStoreError:
        return []


def _mysql_config_without_cursor() -> dict[str, Any]:
    return {
        "host": os.environ.get("ENERGY_DB_HOST", "192.168.26.130"),
        "port": int(os.environ.get("ENERGY_DB_PORT", "3306")),
        "user": os.environ.get("ENERGY_DB_USER", "energy"),
        "database": os.environ.get("ENERGY_DB_NAME", "energy_project2"),
    }


def _load_result_data() -> dict[str, Any]:
    if _data_source() == "local":
        data = _load_json()
        data["data_source"] = "local_equivalent"
        return data
    data = _load_mysql_dashboard()
    data["data_source"] = "mysql_hadoop_results"
    return data


def load_custom_dashboard() -> dict[str, Any]:
    return _load_result_data()


def _load_mysql_dashboard() -> dict[str, Any]:
    with _mysql_connection():
        return _load_mysql_dashboard_from_active_connection()


def _load_mysql_dashboard_from_active_connection() -> dict[str, Any]:
    voltage_current = _query_mysql(
        "SELECT record_hour, AVG(avg_pack_voltage) AS avg_pack_voltage, "
        "AVG(avg_charge_current) AS avg_charge_current "
        "FROM t_voltage_current GROUP BY record_hour ORDER BY record_hour"
    )
    temperature = _query_mysql(
        "SELECT record_hour, MAX(max_temperature) AS max_temperature, "
        "MIN(min_temperature) AS min_temperature "
        "FROM t_temperature_trend GROUP BY record_hour ORDER BY record_hour"
    )
    soc_temperature = _query_mysql(
        "SELECT soc_segment, AVG(avg_max_temperature) AS avg_max_temperature, "
        "AVG(avg_min_temperature) AS avg_min_temperature, MAX(record_count) AS record_count "
        "FROM t_soc_temperature GROUP BY soc_segment ORDER BY soc_segment"
    )
    daily_charge_counts = _query_mysql(
        "SELECT charge_date, MAX(charge_count) AS charge_count "
        "FROM t_daily_charge_counts GROUP BY charge_date ORDER BY charge_date"
    )
    charge_time_distribution = _query_mysql(
        "SELECT charge_time_range, MAX(charge_count) AS charge_count, "
        "MAX(ratio_percent) AS ratio_percent "
        "FROM t_charge_time_distribution GROUP BY charge_time_range ORDER BY charge_time_range"
    )
    hourly_soc = _query_mysql(
        "SELECT record_hour, AVG(avg_soc) AS avg_soc, MAX(record_count) AS record_count "
        "FROM t_hourly_soc GROUP BY record_hour ORDER BY record_hour"
    )
    average_charge_speed = _query_mysql(
        "SELECT start_hour, AVG(avg_charge_speed) AS avg_charge_speed, MAX(record_count) AS record_count "
        "FROM t_average_charge_speed GROUP BY start_hour ORDER BY start_hour"
    )
    performance_report = _query_mysql(
        "SELECT category, MAX(record_count) AS record_count "
        "FROM t_performance_report GROUP BY category ORDER BY category"
    )
    cell_voltage = _query_mysql_optional(
        "SELECT record_hour, AVG(avg_max_cell_voltage) AS avg_max_cell_voltage, "
        "AVG(avg_min_cell_voltage) AS avg_min_cell_voltage, MAX(record_count) AS record_count "
        "FROM t_cell_voltage GROUP BY record_hour ORDER BY record_hour"
    )
    energy_capacity = _query_mysql_optional(
        "SELECT record_hour, AVG(total_available_energy) AS total_available_energy, "
        "AVG(total_available_capacity) AS total_available_capacity, MAX(record_count) AS record_count "
        "FROM t_energy_capacity GROUP BY record_hour ORDER BY record_hour"
    )
    current_stats = _query_mysql_optional(
        "SELECT record_hour, AVG(avg_charge_current) AS avg_charge_current, "
        "MAX(max_charge_current) AS max_charge_current, MAX(record_count) AS record_count "
        "FROM t_charge_current_stats GROUP BY record_hour ORDER BY record_hour"
    )
    voltage_current_change_rate = _query_mysql_optional(
        "SELECT record_hour, AVG(pack_voltage_change) AS pack_voltage_change, "
        "AVG(charge_current_change) AS charge_current_change, MAX(record_count) AS record_count "
        "FROM t_voltage_current_change_rate GROUP BY record_hour ORDER BY record_hour"
    )
    soc_temperature_variance = _query_mysql_optional(
        "SELECT soc_segment, AVG(avg_max_temperature) AS avg_max_temperature, "
        "AVG(avg_min_temperature) AS avg_min_temperature, "
        "AVG(max_temperature_variance) AS max_temperature_variance, "
        "AVG(min_temperature_variance) AS min_temperature_variance, MAX(record_count) AS record_count "
        "FROM t_soc_temperature_variance GROUP BY soc_segment ORDER BY soc_segment"
    )
    soc_charge_rate = _query_mysql_optional(
        "SELECT record_hour, AVG(avg_soc_charge_rate) AS avg_soc_charge_rate, MAX(record_count) AS record_count "
        "FROM t_soc_charge_rate GROUP BY record_hour ORDER BY record_hour"
    )
    weekly_charge_counts = _query_mysql_optional(
        "SELECT charge_week, MAX(charge_count) AS charge_count "
        "FROM t_weekly_charge_counts GROUP BY charge_week ORDER BY charge_week"
    )
    monthly_charge_counts = _query_mysql_optional(
        "SELECT charge_month, MAX(charge_count) AS charge_count "
        "FROM t_monthly_charge_counts GROUP BY charge_month ORDER BY charge_month"
    )

    battery_rows = sum(int(row["record_count"]) for row in hourly_soc) if hourly_soc else 0
    daily_counts = _dedupe_count_rows(daily_charge_counts, "charge_date", "date")
    weekly_counts = _dedupe_count_rows(weekly_charge_counts, "charge_week", "week")
    monthly_counts = _dedupe_count_rows(monthly_charge_counts, "charge_month", "month") or _monthly_counts(daily_counts)
    session_rows = sum(int(row["count"]) for row in daily_counts) if daily_counts else 0
    avg_soc = _weighted_average(hourly_soc, "avg_soc", "record_count")
    avg_charge_time = _distribution_average_hours(charge_time_distribution)
    avg_kwh = _weighted_average(average_charge_speed, "avg_charge_speed", "record_count")
    max_temperature = max((_number(row["max_temperature"]) for row in temperature), default=0)
    min_temperature = min((_number(row["min_temperature"]) for row in temperature), default=0)

    return {
        "summary": {
            "battery_rows": battery_rows,
            "session_rows": session_rows,
            "avg_soc": round(avg_soc, 2),
            "avg_charge_time": round(avg_charge_time, 2),
            "avg_kwh": round(avg_kwh, 2),
            "avg_fee": 0,
            "max_temperature": max_temperature,
            "min_temperature": min_temperature,
        },
        "battery": {
            "voltage_current": [
                {
                    "hour": row["record_hour"],
                    "avg_pack_voltage": _number(row["avg_pack_voltage"]),
                    "avg_charge_current": _number(row["avg_charge_current"]),
                }
                for row in voltage_current
            ],
            "temperature": [
                {
                    "hour": row["record_hour"],
                    "max_temperature": _number(row["max_temperature"]),
                    "min_temperature": _number(row["min_temperature"]),
                }
                for row in temperature
            ],
            "soc_temperature": [
                {
                    "segment": row["soc_segment"],
                    "avg_max_temperature": _number(row["avg_max_temperature"]),
                    "avg_min_temperature": _number(row["avg_min_temperature"]),
                    "count": int(row["record_count"]),
                }
                for row in soc_temperature
            ],
            "hourly_soc": [
                {
                    "hour": row["record_hour"],
                    "avg_soc": _number(row["avg_soc"]),
                    "count": int(row["record_count"]),
                }
                for row in hourly_soc
            ],
            "soc_heatmap": [],
            "energy_capacity": [
                {
                    "hour": row["record_hour"],
                    "total_available_energy": _number(row["total_available_energy"]),
                    "total_available_capacity": _number(row["total_available_capacity"]),
                    "record_count": int(row["record_count"]),
                }
                for row in energy_capacity
            ],
            "current_stats": [
                {
                    "hour": row["record_hour"],
                    "avg_charge_current": _number(row["avg_charge_current"]),
                    "max_charge_current": _number(row["max_charge_current"]),
                    "record_count": int(row["record_count"]),
                }
                for row in current_stats
            ],
            "cell_voltage": [
                {
                    "hour": row["record_hour"],
                    "max_cell_voltage": _number(row["avg_max_cell_voltage"]),
                    "min_cell_voltage": _number(row["avg_min_cell_voltage"]),
                    "record_count": int(row["record_count"]),
                }
                for row in cell_voltage
            ],
            "charging_rate": [],
            "voltage_current_change_rate": [
                {
                    "hour": row["record_hour"],
                    "pack_voltage_change": _number(row["pack_voltage_change"]),
                    "charge_current_change": _number(row["charge_current_change"]),
                    "record_count": int(row["record_count"]),
                }
                for row in voltage_current_change_rate
            ],
            "soc_temperature_variance": [
                {
                    "segment": row["soc_segment"],
                    "avg_max_temperature": _number(row["avg_max_temperature"]),
                    "avg_min_temperature": _number(row["avg_min_temperature"]),
                    "max_temperature_variance": _number(row["max_temperature_variance"]),
                    "min_temperature_variance": _number(row["min_temperature_variance"]),
                    "record_count": int(row["record_count"]),
                }
                for row in soc_temperature_variance
            ],
            "soc_charge_rate": [
                {
                    "hour": row["record_hour"],
                    "avg_soc_charge_rate": _number(row["avg_soc_charge_rate"]),
                    "record_count": int(row["record_count"]),
                }
                for row in soc_charge_rate
            ],
        },
        "sessions": {
            "daily_charge_counts": daily_counts,
            "weekly_charge_counts": weekly_counts,
            "monthly_charge_counts": monthly_counts,
            "weekday_charge_counts": _weekday_counts(daily_counts),
            "platform_counts": [],
            "charge_time_distribution": [
                {
                    "range": row["charge_time_range"],
                    "count": int(row["charge_count"]),
                    "ratio": _number(row["ratio_percent"]),
                }
                for row in charge_time_distribution
            ],
            "average_charge_speed": [
                {
                    "start_hour": row["start_hour"],
                    "avg_charge_speed": _number(row["avg_charge_speed"]),
                    "record_count": int(row["record_count"]),
                }
                for row in average_charge_speed
            ],
            "performance_report": [
                {"category": row["category"], "record_count": int(row["record_count"])}
                for row in performance_report
            ],
        },
        "model": _default_model_payload(),
    }


def _weighted_average(rows: list[dict[str, Any]], value_key: str, weight_key: str) -> float:
    numerator = sum(_number(row[value_key]) * _number(row[weight_key]) for row in rows)
    denominator = sum(_number(row[weight_key]) for row in rows)
    return numerator / denominator if denominator else 0


def _distribution_average_hours(rows: list[dict[str, Any]]) -> float:
    midpoints = {
        "0-0.5h": 0.25,
        "0.5-1h": 0.75,
        "1-2h": 1.5,
        "2-4h": 3.0,
        "4-8h": 6.0,
        "8h+": 9.0,
    }
    numerator = 0.0
    denominator = 0
    for row in rows:
        count = int(row.get("charge_count", 0))
        numerator += midpoints.get(str(row.get("charge_time_range")), 0) * count
        denominator += count
    return numerator / denominator if denominator else 0


def _dedupe_count_rows(rows: list[dict[str, Any]], source_key: str, target_key: str) -> list[dict[str, Any]]:
    counts: dict[str, int] = {}
    for row in rows:
        key = str(row.get(source_key) or "").strip()
        if not key:
            continue
        count = int(row.get("charge_count", row.get("count", 0)) or 0)
        counts[key] = max(counts.get(key, 0), count)
    return [{target_key: key, "count": count} for key, count in sorted(counts.items())]


def _monthly_counts(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    counts: dict[str, int] = {}
    for row in rows:
        date_value = row.get("charge_date", row.get("date", ""))
        month = str(date_value)[:7]
        if not month:
            continue
        counts[month] = counts.get(month, 0) + int(row.get("charge_count", row.get("count", 0)))
    return [{"month": month, "count": count} for month, count in sorted(counts.items())]


def _weekday_counts(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    counts = {name: 0 for name in names}
    for row in rows:
        try:
            date_value = row.get("charge_date", row.get("date", ""))
            weekday = datetime.strptime(str(date_value), "%Y-%m-%d").weekday()
        except ValueError:
            continue
        counts[names[weekday]] += int(row.get("charge_count", row.get("count", 0)))
    return [{"weekday": name, "count": count} for name, count in counts.items() if count]


def _default_model_payload() -> dict[str, Any]:
    try:
        from ml_models import get_model_summary

        return get_model_summary("charge_time")
    except Exception:
        pass
    return {
        "target": "chargeTimeHrs",
        "algorithm": "LightGBM models not trained",
        "features": [
            "kwhTotal",
            "charging_fees",
            "startTime",
            "endTime",
            "weekday",
            "platform",
            "managerVehicle",
            "facilityType",
        ],
        "metrics": {"mae": 0, "mse": 0, "r2": 0},
        "sample_input": {
            "kwhTotal": 8.5,
            "charging_fees": 0.8,
            "startTime": 15,
            "endTime": 17,
            "weekday": "Tue",
            "platform": "android",
            "managerVehicle": 0,
            "facilityType": 3,
        },
        "sample_prediction": 0,
        "weekday_options": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        "platform_options": ["android", "ios", "web"],
    }


def _number(value: Any, default: float = 0.0) -> float:
    try:
        if value is None or value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _top_row(rows: list[dict[str, Any]], key: str) -> dict[str, Any] | None:
    if not rows:
        return None
    return max(rows, key=lambda row: _number(row.get(key)))


def get_feature_payload(feature: str) -> dict[str, Any]:
    data = _load_result_data()
    battery = data["battery"]
    sessions = data["sessions"]

    if feature == "frequency":
        rows = sessions["daily_charge_counts"]
        top = _top_row(rows, "count")
        platform_counts = sessions.get("platform_counts") or [{"platform": "Hadoop结果表未统计平台", "count": 0}]
        return {
            "id": feature,
            "title": "充电时间与次数频率分析",
            "source": "MapReduce: DailyChargeCountJob + ChargeTimeDistributionJob",
            "chart": "line+bar",
            "rows": {
                "daily_charge_counts": rows,
                "charge_time_distribution": sessions["charge_time_distribution"],
                "platform_counts": platform_counts,
            },
            "summary": {
                "total_sessions": sum(int(row["count"]) for row in rows),
                "peak_date": top["date"] if top else "",
                "peak_count": top["count"] if top else 0,
            },
            "insights": [
                "按天统计充电次数，用于观察充电行为的时间集中度。",
                "按充电时长区间统计次数和占比，用于定位主要充电时长范围。",
            ],
        }

    if feature == "hourly_soc":
        rows = battery["hourly_soc"]
        top = _top_row(rows, "avg_soc")
        return {
            "id": feature,
            "title": "每时电池平均 SOC",
            "source": "MapReduce: HourlySocJob",
            "chart": "line+heatmap",
            "rows": {"hourly_soc": rows, "soc_heatmap": battery["soc_heatmap"]},
            "summary": {
                "avg_soc": round(mean(_number(row["avg_soc"]) for row in rows), 2) if rows else 0,
                "peak_hour": top["hour"] if top else "",
                "peak_soc": top["avg_soc"] if top else 0,
            },
            "insights": [
                "按小时聚合 SOC，可观察车辆在一天中不同时间段的剩余电量水平。",
                "热力图用于展示日期和小时两个维度下的 SOC 分布差异。",
            ],
        }

    if feature == "distribution":
        rows = sessions["charge_time_distribution"]
        top = _top_row(rows, "count")
        return {
            "id": feature,
            "title": "充电时间分布图分析",
            "source": "MapReduce: ChargeTimeDistributionJob",
            "chart": "bar",
            "rows": {"charge_time_distribution": rows},
            "summary": {
                "main_range": top["range"] if top else "",
                "main_count": top["count"] if top else 0,
                "main_ratio": top["ratio"] if top else 0,
            },
            "insights": [
                "充电时长分布用于判断短时补电和长时充电的占比。",
                "主区间占比越高，说明用户充电行为越集中。",
            ],
        }

    if feature == "rate":
        rows = sessions["average_charge_speed"]
        top = _top_row(rows, "avg_charge_speed")
        return {
            "id": feature,
            "title": "平均充电速率图分析",
            "source": "MapReduce: AverageChargeSpeedJob",
            "chart": "line",
            "rows": {"average_charge_speed": rows, "energy_capacity": battery["energy_capacity"]},
            "summary": {
                "avg_rate": round(mean(_number(row["avg_charge_speed"]) for row in rows), 2) if rows else 0,
                "peak_hour": top["start_hour"] if top else "",
                "peak_rate": top["avg_charge_speed"] if top else 0,
            },
            "insights": [
                "平均充电速率按 kwhTotal / chargeTimeHrs 计算，再按开始小时分组求平均。",
                "速率异常偏低时，可结合设备类型、时段和可用容量继续排查。",
            ],
        }

    if feature == "performance":
        report = sessions.get("performance_report") or _performance_report(data)
        return {
            "id": feature,
            "title": "性能指标分类分析报告",
            "source": "MapReduce: PerformanceReportJob",
            "chart": "bar",
            "rows": {
                "performance_report": report,
                "soc_temperature": battery["soc_temperature"],
                "current_stats": battery["current_stats"],
            },
            "summary": {
                "category_count": len(report),
                "total_records": sum(int(row["record_count"]) for row in report),
            },
            "insights": [
                "性能指标分类报告用于快速判断电池状态记录是否集中在正常区间。",
                "报告可结合温度、电流、电压波动继续定位潜在异常。",
            ],
        }

    raise KeyError(f"unknown feature: {feature}")


def _performance_report(data: dict[str, Any]) -> list[dict[str, Any]]:
    rows = data["battery"].get("soc_temperature", [])
    low_soc = sum(int(row["count"]) for row in rows if str(row["segment"]).startswith(("0-", "20-")))
    normal = sum(int(row["count"]) for row in rows if str(row["segment"]).startswith(("40-", "60-", "80-")))
    temp_watch = sum(
        int(row["count"])
        for row in rows
        if _number(row.get("avg_max_temperature")) >= 38 or _number(row.get("avg_min_temperature")) <= 0
    )
    return [
        {"category": "normal", "record_count": normal},
        {"category": "low_soc_watch", "record_count": low_soc},
        {"category": "temperature_watch", "record_count": temp_watch},
    ]


def _battery_soc_feature_names() -> list[str]:
    return [
        "record_time",
        "pack_voltage (V)",
        "charge_current (A)",
        "max_cell_voltage (V)",
        "min_cell_voltage (V)",
        "max_temperature (℃)",
        "min_temperature (℃)",
        "available_energy (kw)",
        "available_capacity (Ah)",
    ]


def _find_battery_column(columns, prefix: str) -> str:
    for column in columns:
        if str(column).startswith(prefix):
            return str(column)
    raise ResultStoreError(f"{BATTERY_DATA_FILE} 缺少字段前缀：{prefix}")


def _record_time_to_int(value: Any) -> int:
    import pandas as pd

    if value in (None, ""):
        value = "2023-11-16T12:10"
    text = str(value).strip()
    try:
        if text.isdigit():
            return int(pd.to_datetime(text, format="%Y%m%d%H%M%S").value)
        return int(pd.to_datetime(text).value)
    except Exception:
        return int(pd.to_datetime("2023-11-16 12:10:15").value)


def _load_battery_soc_model():
    if BATTERY_MODEL_FILE.exists():
        with BATTERY_MODEL_FILE.open("rb") as f:
            return pickle.load(f)

    try:
        import pandas as pd
        from sklearn.ensemble import RandomForestRegressor
    except Exception as exc:
        raise ResultStoreError("缺少 pandas/scikit-learn，无法训练 SOC 随机森林预测模型。") from exc

    if not BATTERY_DATA_FILE.exists():
        raise ResultStoreError(f"找不到电池训练数据：{BATTERY_DATA_FILE}")

    df = pd.read_csv(BATTERY_DATA_FILE)
    column_map = {
        "record_time": "record_time",
        "pack_voltage (V)": _find_battery_column(df.columns, "pack_voltage"),
        "charge_current (A)": _find_battery_column(df.columns, "charge_current"),
        "max_cell_voltage (V)": _find_battery_column(df.columns, "max_cell_voltage"),
        "min_cell_voltage (V)": _find_battery_column(df.columns, "min_cell_voltage"),
        "max_temperature (℃)": _find_battery_column(df.columns, "max_temperature"),
        "min_temperature (℃)": _find_battery_column(df.columns, "min_temperature"),
        "available_energy (kw)": _find_battery_column(df.columns, "available_energy"),
        "available_capacity (Ah)": _find_battery_column(df.columns, "available_capacity"),
    }
    model_df = df[[column_map[name] for name in _battery_soc_feature_names()] + ["soc"]].copy()
    model_df.columns = _battery_soc_feature_names() + ["soc"]
    model_df["record_time"] = pd.to_datetime(model_df["record_time"], format="%Y%m%d%H%M%S", errors="coerce").astype("int64")
    for column in _battery_soc_feature_names()[1:] + ["soc"]:
        model_df[column] = pd.to_numeric(model_df[column], errors="coerce")
    model_df = model_df.dropna()
    X = model_df[_battery_soc_feature_names()]
    y = model_df["soc"]
    model = RandomForestRegressor(n_estimators=120, random_state=0, min_samples_leaf=2)
    model.fit(X, y)
    bundle = {
        "model": model,
        "features": _battery_soc_feature_names(),
        "feature_ranges": _battery_soc_feature_ranges(model_df),
        "training_file": str(BATTERY_DATA_FILE),
    }
    BATTERY_MODEL_FILE.parent.mkdir(parents=True, exist_ok=True)
    with BATTERY_MODEL_FILE.open("wb") as f:
        pickle.dump(bundle, f)
    return bundle


def _battery_soc_feature_ranges(model_df) -> dict[str, Any]:
    ranges: dict[str, Any] = {}
    for feature in _battery_soc_feature_names()[1:]:
        values = model_df[feature].dropna()
        ranges[feature] = {
            "type": "numeric",
            "min": round(float(values.min()), 6),
            "max": round(float(values.max()), 6),
        }
    return ranges


def _battery_soc_range_warnings(row: dict[str, Any], bundle: dict[str, Any]) -> list[dict[str, Any]]:
    ranges = bundle.get("feature_ranges")
    if not ranges:
        ranges = {
            "pack_voltage (V)": {"type": "numeric", "min": 323.5, "max": 358.8},
            "charge_current (A)": {"type": "numeric", "min": -73.8, "max": -22.5},
            "max_cell_voltage (V)": {"type": "numeric", "min": 3.603, "max": 3.993},
            "min_cell_voltage (V)": {"type": "numeric", "min": 3.584, "max": 3.964},
            "max_temperature (℃)": {"type": "numeric", "min": 32, "max": 37},
            "min_temperature (℃)": {"type": "numeric", "min": 31, "max": 35},
            "available_energy (kw)": {"type": "numeric", "min": 6.96, "max": 34.19},
            "available_capacity (Ah)": {"type": "numeric", "min": 20.94, "max": 102.78},
        }
    warnings: list[dict[str, Any]] = []
    for feature, spec in ranges.items():
        value = _number(row.get(feature), 0)
        min_value = float(spec["min"])
        max_value = float(spec["max"])
        if value < min_value or value > max_value:
            warnings.append({"feature": feature, "value": value, "min": min_value, "max": max_value})
    return warnings


def _predict_remaining_soc(payload: dict[str, Any]) -> dict[str, Any]:
    import pandas as pd

    bundle = _load_battery_soc_model()
    row = {
        "record_time": _record_time_to_int(payload.get("record_time")),
        "pack_voltage (V)": _number(payload.get("pack_voltage"), 380),
        "charge_current (A)": _number(payload.get("charge_current"), 75),
        "max_cell_voltage (V)": _number(payload.get("max_cell_voltage"), 4.005),
        "min_cell_voltage (V)": _number(payload.get("min_cell_voltage"), 3.982),
        "max_temperature (℃)": _number(payload.get("max_temperature"), 35),
        "min_temperature (℃)": _number(payload.get("min_temperature"), 30),
        "available_energy (kw)": _number(payload.get("available_energy"), 8.06),
        "available_capacity (Ah)": _number(payload.get("available_capacity"), 27.5),
    }
    frame = pd.DataFrame([row], columns=bundle["features"])
    prediction = float(bundle["model"].predict(frame)[0])
    range_warnings = _battery_soc_range_warnings(row, bundle)
    return {
        "target": "remainingSoc",
        "label": "预测剩余电量",
        "prediction": round(max(0, min(100, prediction)), 3),
        "unit": "%",
        "input": payload,
        "method": "RandomForestRegressor trained from dsv13r2.csv, matching handbook section 4.9",
        "out_of_distribution": bool(range_warnings),
        "range_warnings": range_warnings,
        "drivers": {
            "pack_voltage": row["pack_voltage (V)"],
            "charge_current": row["charge_current (A)"],
            "cell_voltage_delta": round(row["max_cell_voltage (V)"] - row["min_cell_voltage (V)"], 4),
            "temperature_delta": round(row["max_temperature (℃)"] - row["min_temperature (℃)"], 3),
            "available_energy": row["available_energy (kw)"],
            "available_capacity": row["available_capacity (Ah)"],
        },
    }


def _charge_time_rule_prediction(payload: dict[str, Any], model_result: dict[str, Any]) -> dict[str, Any]:
    if not model_result.get("out_of_distribution"):
        return model_result

    kwh_total = _number(payload.get("kwhTotal"), 0)
    reference_power = 7.2
    prediction = kwh_total / reference_power if reference_power > 0 else 0
    return {
        "target": "chargeTimeHrs",
        "label": "预测充电时间",
        "prediction": round(max(0, prediction), 3),
        "unit": "小时",
        "input": payload,
        "method": "reference charging power rule with LightGBM reference",
        "model_reference": model_result.get("prediction"),
        "metrics": model_result.get("metrics", {}),
        "out_of_distribution": model_result.get("out_of_distribution", False),
        "range_warnings": model_result.get("range_warnings", []),
        "drivers": {
            "kwhTotal": kwh_total,
            "reference_power_kw": reference_power,
        },
    }


def _enrich_session_prediction_payload(payload: dict[str, Any]) -> dict[str, Any]:
    enriched = dict(payload)
    start_hour = _number(enriched.get("startTime"), 0)
    end_hour = _number(enriched.get("endTime"), start_hour)
    duration = end_hour - start_hour if end_hour >= start_hour else end_hour + 24 - start_hour
    enriched["duration_gap"] = round(max(0, duration), 3)
    weekday = str(enriched.get("weekday") or "").strip()
    enriched["is_weekend"] = 1 if weekday in {"Sat", "Sun"} else 0
    return enriched


def _tariff_fee_prediction(payload: dict[str, Any], model_result: dict[str, Any] | None = None) -> dict[str, Any]:
    kwh_total = _number(payload.get("kwhTotal"), 0)
    start_hour = int(_number(payload.get("startTime"), 12)) % 24
    base_price = 0.78
    time_adjustment = 0.18 if 8 <= start_hour <= 22 else -0.08
    service_fee = 0.12 * kwh_total
    prediction = max(0, kwh_total * (base_price + time_adjustment) + service_fee)
    response: dict[str, Any] = {
        "target": "chargingFees",
        "label": "预测充电费用",
        "prediction": round(prediction, 2),
        "unit": "元",
        "input": payload,
        "method": "time-of-use tariff rule with LightGBM reference",
        "drivers": {
            "kwhTotal": kwh_total,
            "unit_price": round(base_price + time_adjustment, 3),
            "service_fee": round(service_fee, 3),
        },
    }
    if model_result:
        response["model_reference"] = model_result.get("prediction")
        response["metrics"] = model_result.get("metrics", {})
        response["out_of_distribution"] = model_result.get("out_of_distribution", False)
        response["range_warnings"] = model_result.get("range_warnings", [])
    return response


def predict_custom(target: str, payload: dict[str, Any], charge_time_predictor) -> dict[str, Any]:
    if target == "remaining_soc":
        return _predict_remaining_soc(payload)
    if target in {"charge_time", "fee", "platform"}:
        payload = _enrich_session_prediction_payload(payload)

    try:
        from ml_models import ModelStoreError, predict_with_model

        model_result = predict_with_model(target, payload)
        if target == "charge_time":
            return _charge_time_rule_prediction(payload, model_result)
        if target == "fee":
            return _tariff_fee_prediction(payload, model_result)
        return model_result
    except ModelStoreError as exc:
        raise ResultStoreError(str(exc)) from exc

    data = _load_result_data()
    summary = data["summary"]
    sample = data["model"]["sample_input"].copy()
    sample.update(payload)

    if target == "charge_time":
        if _data_source() != "local":
            speeds = data["sessions"].get("average_charge_speed", [])
            start_hour = f"{int(_number(sample.get('startTime'), 0)):02d}"
            matched = [row for row in speeds if str(row.get("start_hour")) == start_hour]
            if matched:
                speed = _number(matched[0].get("avg_charge_speed"), 1)
            else:
                speed = _weighted_average(speeds, "avg_charge_speed", "record_count") or 1
            prediction = _number(sample.get("kwhTotal"), 0) / speed if speed > 0 else 0
            return {
                "target": "chargeTimeHrs",
                "label": "预测充电时间",
                "prediction": round(prediction, 3),
                "unit": "小时",
                "input": sample,
                "method": "MySQL t_average_charge_speed result table",
                "metrics": data["model"]["metrics"],
            }
        result = charge_time_predictor(sample)
        return {
            "target": "chargeTimeHrs",
            "label": "预测充电时间",
            "prediction": result["prediction"],
            "unit": "小时",
            "input": result["input"],
            "metrics": result["metrics"],
        }

    if target == "fee":
        kwh_total = _number(payload.get("kwhTotal"), _number(summary.get("avg_kwh")))
        start_hour = int(_number(payload.get("startTime"), 12))
        base_price = 0.78
        peak_extra = 0.18 if 8 <= start_hour <= 22 else -0.08
        service_fee = 0.12 * kwh_total
        prediction = kwh_total * (base_price + peak_extra) + service_fee
        return {
            "target": "chargingFees",
            "label": "预测充电费用",
            "prediction": round(max(0, prediction), 2),
            "unit": "元",
            "input": payload,
            "method": "kWh price + time-of-use fee demo",
        }

    if target == "platform":
        platform_counts = data["sessions"].get("platform_counts") or [{"platform": str(payload.get("platform") or "android"), "count": 1}]
        preferred = str(payload.get("platform") or "")
        known = {row["platform"] for row in platform_counts}
        if preferred in known:
            platform = preferred
        else:
            platform = _top_row(platform_counts, "count")["platform"]
        return {
            "target": "platform",
            "label": "预测充电平台",
            "prediction": platform,
            "unit": "平台",
            "input": payload,
            "distribution": platform_counts,
            "method": "historical frequency classification demo",
        }

    raise KeyError(f"unknown predict target: {target}")


def build_feature_chart(feature: str) -> bytes:
    payload = get_feature_payload(feature)
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import seaborn as sns
    except Exception as exc:  # pragma: no cover - depends on optional packages
        raise RuntimeError("matplotlib/seaborn is required for Python chart rendering") from exc

    sns.set_theme(style="whitegrid", font="Microsoft YaHei")
    fig, ax = plt.subplots(figsize=(9.5, 4.6), dpi=140)

    if feature == "frequency":
        rows = payload["rows"]["daily_charge_counts"][-30:]
        ax.plot([row["date"][5:] for row in rows], [row["count"] for row in rows], marker="o", linewidth=2)
        ax.set_ylabel("charge count")
        ax.tick_params(axis="x", rotation=45)
    elif feature == "hourly_soc":
        rows = payload["rows"]["hourly_soc"]
        ax.plot([row["hour"] for row in rows], [row["avg_soc"] for row in rows], marker="o", color="#2f5f8f")
        ax.set_xlabel("hour")
        ax.set_ylabel("avg soc")
    elif feature == "distribution":
        rows = payload["rows"]["charge_time_distribution"]
        sns.barplot(x=[row["range"] for row in rows], y=[row["count"] for row in rows], ax=ax, color="#4da4d3")
        ax.set_ylabel("count")
    elif feature == "rate":
        rows = payload["rows"]["average_charge_speed"]
        ax.plot([row["start_hour"] for row in rows], [row["avg_charge_speed"] for row in rows], marker="o", color="#55b86a")
        ax.set_xlabel("start hour")
        ax.set_ylabel("avg charge speed(kWh/h)")
    elif feature == "performance":
        rows = payload["rows"]["performance_report"]
        sns.barplot(x=[row["category"] for row in rows], y=[row["record_count"] for row in rows], ax=ax, color="#bf8f00")
        ax.set_ylabel("record count")
    else:
        raise KeyError(f"unknown feature: {feature}")

    ax.set_title(payload["title"])
    fig.tight_layout()
    output = BytesIO()
    fig.savefig(output, format="png")
    plt.close(fig)
    output.seek(0)
    return output.getvalue()
