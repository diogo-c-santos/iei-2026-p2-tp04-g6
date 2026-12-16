from __future__ import annotations

from typing import Any

import pandas as pd

_ALL_TOKENS = {"", "all", "todas", "todos"}


def _normalize_filter(value: str | None) -> str | None:
    """Normalize filter string, returning None when empty or 'all'."""
    if value is None:
        return None
    stripped = value.strip()
    if stripped.lower() in _ALL_TOKENS:
        return None
    return stripped


def filter_records(
    records: list[dict[str, Any]],
    region: str | None = None,
    air_quality: str | None = None,
    search: str | None = None,
) -> list[dict[str, Any]]:
    """Filter geo-weather records by region, air quality category, and search text."""
    region_norm = _normalize_filter(region)
    aq_norm = _normalize_filter(air_quality)
    search_norm = _normalize_filter(search)

    filtered: list[dict[str, Any]] = []
    for record in records:
        if region_norm and str(record.get("region", "")).lower() != region_norm.lower():
            continue
        if (
            aq_norm
            and str(record.get("air_quality_category", "")).lower() != aq_norm.lower()
        ):
            continue
        if search_norm:
            needle = search_norm.lower()
            name_match = needle in str(record.get("name", "")).lower()
            region_match = needle in str(record.get("region", "")).lower()
            if not (name_match or region_match):
                continue
        filtered.append(record)

    return filtered


def _optional_mean(series: pd.Series, decimals: int = 1) -> float | None:
    """Return rounded mean of non-null values or None if empty."""
    non_null = series.dropna()
    if non_null.empty:
        return None
    return round(float(non_null.mean()), decimals)


def compute_stats(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute global and per-region summary statistics using Pandas."""
    if not records:
        return {
            "total_locations": 0,
            "global_avg_temperature_c": None,
            "global_min_temperature_c": None,
            "global_max_temperature_c": None,
            "global_avg_european_aqi": None,
            "air_quality_distribution": {},
            "by_region": [],
        }

    df = pd.DataFrame(records)
    aq_counts = {
        str(k): int(v)
        for k, v in df["air_quality_category"].value_counts().to_dict().items()
    }

    by_region: list[dict[str, Any]] = []
    for region_name, group in df.groupby("region", sort=True):
        by_region.append(
            {
                "region": str(region_name),
                "count": int(len(group)),
                "avg_temperature_c": round(float(group["temperature_c"].mean()), 1),
                "min_temperature_c": round(float(group["temperature_c"].min()), 1),
                "max_temperature_c": round(float(group["temperature_c"].max()), 1),
                "avg_humidity_pct": _optional_mean(group["humidity_pct"], 1),
                "avg_european_aqi": _optional_mean(group["european_aqi"], 1),
            }
        )

    return {
        "total_locations": int(len(df)),
        "global_avg_temperature_c": round(float(df["temperature_c"].mean()), 1),
        "global_min_temperature_c": round(float(df["temperature_c"].min()), 1),
        "global_max_temperature_c": round(float(df["temperature_c"].max()), 1),
        "global_avg_european_aqi": _optional_mean(df["european_aqi"], 1),
        "air_quality_distribution": aq_counts,
        "by_region": by_region,
    }
