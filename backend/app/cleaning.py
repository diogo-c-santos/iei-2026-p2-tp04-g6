from __future__ import annotations

from typing import Any

import pandas as pd

from app.locations import classify_air_quality, wmo_weather_label

_EXPECTED_COLUMNS = [
    "id",
    "name",
    "region",
    "lat",
    "lon",
    "temperature_c",
    "humidity_pct",
    "wind_speed_kmh",
    "precipitation_mm",
    "weather_code",
    "european_aqi",
    "pm2_5",
    "pm10",
    "observed_at",
]

_NUMERIC_COLUMNS = [
    "lat",
    "lon",
    "temperature_c",
    "humidity_pct",
    "wind_speed_kmh",
    "precipitation_mm",
    "weather_code",
    "european_aqi",
    "pm2_5",
    "pm10",
]


def _safe_median(series: pd.Series, default: float = 0.0) -> float:
    """Return column median or default when all values are missing."""
    non_null = series.dropna()
    if non_null.empty:
        return default
    return float(non_null.median())


def _to_optional_float(value: Any, decimals: int = 1) -> float | None:
    """Convert numeric scalar to rounded float or None if missing."""
    if pd.isna(value):
        return None
    return round(float(value), decimals)


def _to_optional_int(value: Any) -> int | None:
    """Convert numeric scalar to int or None if missing."""
    if pd.isna(value):
        return None
    return int(round(float(value)))


def clean_geo_records(raw_records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Validate, deduplicate, and clean geo-weather records using Pandas."""
    if not raw_records:
        return []

    df = pd.DataFrame(raw_records)
    for col in _EXPECTED_COLUMNS:
        if col not in df.columns:
            df[col] = None

    for col in ("id", "name", "region"):
        df[col] = df[col].fillna("").astype(str).str.strip()

    df = df[(df["id"] != "") & (df["name"] != "") & (df["region"] != "")]
    if df.empty:
        return []

    for col in _NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=["lat", "lon", "temperature_c"])
    df = df[df["lat"].between(-90.0, 90.0) & df["lon"].between(-180.0, 180.0)]
    if df.empty:
        return []

    df = df.drop_duplicates(subset=["id"], keep="first").copy()

    df["precipitation_mm"] = df["precipitation_mm"].fillna(0.0).clip(lower=0.0)
    df["wind_speed_kmh"] = df["wind_speed_kmh"].fillna(
        _safe_median(df["wind_speed_kmh"], 0.0)
    ).clip(lower=0.0)
    if not df["humidity_pct"].dropna().empty:
        df["humidity_pct"] = df["humidity_pct"].fillna(
            _safe_median(df["humidity_pct"], 0.0)
        ).clip(lower=0.0, upper=100.0)

    df = df.sort_values(by=["region", "name"]).reset_index(drop=True)

    cleaned: list[dict[str, Any]] = []
    for row in df.to_dict(orient="records"):
        weather_code = _to_optional_int(row.get("weather_code"))
        european_aqi = _to_optional_int(row.get("european_aqi"))
        observed_at = row.get("observed_at")

        cleaned.append(
            {
                "id": row["id"],
                "name": row["name"],
                "region": row["region"],
                "lat": round(float(row["lat"]), 4),
                "lon": round(float(row["lon"]), 4),
                "temperature_c": round(float(row["temperature_c"]), 1),
                "humidity_pct": _to_optional_int(row.get("humidity_pct")),
                "wind_speed_kmh": _to_optional_float(row.get("wind_speed_kmh"), 1),
                "precipitation_mm": _to_optional_float(row.get("precipitation_mm"), 1),
                "weather_code": weather_code,
                "weather_label": wmo_weather_label(weather_code),
                "european_aqi": european_aqi,
                "air_quality_category": classify_air_quality(european_aqi),
                "pm2_5": _to_optional_float(row.get("pm2_5"), 1),
                "pm10": _to_optional_float(row.get("pm10"), 1),
                "observed_at": str(observed_at) if pd.notna(observed_at) and observed_at else None,
            }
        )

    return cleaned
