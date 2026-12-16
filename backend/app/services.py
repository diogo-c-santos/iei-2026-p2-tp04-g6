from __future__ import annotations

import json
import os
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from app.cleaning import clean_geo_records
from app.locations import PORTUGAL_LOCATIONS

WEATHER_API_URL = "https://api.open-meteo.com/v1/forecast"
AIR_QUALITY_API_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
CACHE_FILENAME = "geo_data.json"
_CACHE_LOCK = threading.Lock()


def _normalize_batch_response(data: Any) -> list[dict[str, Any]]:
    """Normalize Open-Meteo single-object or list JSON response to a list."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return [data]
    return []


def fetch_open_meteo_raw(
    locations: list[dict[str, Any]] = PORTUGAL_LOCATIONS,
    timeout: float = 10.0,
) -> list[dict[str, Any]]:
    """Fetch current weather and air quality from Open-Meteo for all locations."""
    if not locations:
        return []

    latitudes = ",".join(str(loc["lat"]) for loc in locations)
    longitudes = ",".join(str(loc["lon"]) for loc in locations)

    weather_params = {
        "latitude": latitudes,
        "longitude": longitudes,
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,precipitation,weather_code",
        "timezone": "Europe/Lisbon",
    }
    air_params = {
        "latitude": latitudes,
        "longitude": longitudes,
        "current": "european_aqi,pm2_5,pm10",
        "timezone": "Europe/Lisbon",
    }

    with httpx.Client(timeout=timeout) as client:
        weather_resp = client.get(WEATHER_API_URL, params=weather_params)
        weather_resp.raise_for_status()
        air_resp = client.get(AIR_QUALITY_API_URL, params=air_params)
        air_resp.raise_for_status()

    weather_items = _normalize_batch_response(weather_resp.json())
    air_items = _normalize_batch_response(air_resp.json())

    raw_records: list[dict[str, Any]] = []
    for idx, loc in enumerate(locations):
        weather_curr = (
            weather_items[idx].get("current", {}) if idx < len(weather_items) else {}
        )
        air_curr = air_items[idx].get("current", {}) if idx < len(air_items) else {}

        raw_records.append(
            {
                "id": loc["id"],
                "name": loc["name"],
                "region": loc["region"],
                "lat": loc["lat"],
                "lon": loc["lon"],
                "temperature_c": weather_curr.get("temperature_2m"),
                "humidity_pct": weather_curr.get("relative_humidity_2m"),
                "wind_speed_kmh": weather_curr.get("wind_speed_10m"),
                "precipitation_mm": weather_curr.get("precipitation"),
                "weather_code": weather_curr.get("weather_code"),
                "european_aqi": air_curr.get("european_aqi"),
                "pm2_5": air_curr.get("pm2_5"),
                "pm10": air_curr.get("pm10"),
                "observed_at": weather_curr.get("time") or air_curr.get("time"),
            }
        )

    return raw_records


def load_cache(
    cache_file: Path,
    ttl_seconds: int,
    allow_stale: bool = False,
) -> dict[str, Any] | None:
    """Load cached JSON payload if it exists, is valid, and respects TTL."""
    if not cache_file.exists():
        return None

    try:
        payload = json.loads(cache_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None

    if not isinstance(payload, dict) or "records" not in payload:
        return None

    fetched_at = payload.get("fetched_at")
    if not isinstance(fetched_at, (int, float)):
        return None

    if not allow_stale and (time.time() - fetched_at) > ttl_seconds:
        return None

    return payload


def save_cache(cache_file: Path, payload: dict[str, Any]) -> None:
    """Atomically write JSON payload to the cache file."""
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(
        prefix=".geo_cache_",
        suffix=".tmp",
        dir=str(cache_file.parent),
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
            json.dump(payload, tmp_file, ensure_ascii=False, indent=2)
        os.replace(tmp_path, cache_file)
    except Exception:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


def get_geo_data(
    cache_dir: str | Path,
    ttl_seconds: int = 600,
    force_refresh: bool = False,
) -> dict[str, Any]:
    """Return cleaned geo-weather data, using JSON cache or fetching Open-Meteo."""
    cache_file = Path(cache_dir) / CACHE_FILENAME

    if not force_refresh:
        cached = load_cache(cache_file, ttl_seconds=ttl_seconds, allow_stale=False)
        if cached is not None:
            return {**cached, "source": "cache"}

    with _CACHE_LOCK:
        if not force_refresh:
            cached = load_cache(cache_file, ttl_seconds=ttl_seconds, allow_stale=False)
            if cached is not None:
                return {**cached, "source": "cache"}

        try:
            raw_records = fetch_open_meteo_raw()
        except httpx.HTTPError:
            stale = load_cache(cache_file, ttl_seconds=ttl_seconds, allow_stale=True)
            if stale is not None:
                return {**stale, "source": "stale-cache"}
            raise

        records = clean_geo_records(raw_records)
        now_ts = time.time()
        payload: dict[str, Any] = {
            "fetched_at": now_ts,
            "fetched_at_iso": datetime.fromtimestamp(now_ts, tz=timezone.utc).isoformat(),
            "count": len(records),
            "source": "open-meteo",
            "records": records,
        }
        save_cache(cache_file, payload)
        return payload


def get_cache_status(
    cache_dir: str | Path,
    ttl_seconds: int = 600,
) -> dict[str, Any]:
    """Return metadata about the JSON cache state for health checks."""
    cache_file = Path(cache_dir) / CACHE_FILENAME
    stale = load_cache(cache_file, ttl_seconds=ttl_seconds, allow_stale=True)
    if stale is None:
        return {
            "exists": False,
            "fresh": False,
            "age_seconds": None,
            "records_count": 0,
        }

    age_seconds = max(0, int(time.time() - float(stale["fetched_at"])))
    return {
        "exists": True,
        "fresh": age_seconds <= ttl_seconds,
        "age_seconds": age_seconds,
        "records_count": len(stale.get("records", [])),
    }
