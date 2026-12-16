from pathlib import Path
from typing import Any

import httpx
from fastapi.testclient import TestClient

from app import main
from app.services import CACHE_FILENAME, save_cache

SAMPLE_RAW_RECORDS: list[dict[str, Any]] = [
    {
        "id": "aveiro",
        "name": "Aveiro",
        "region": "Centro",
        "lat": 40.6405,
        "lon": -8.6538,
        "temperature_c": 15.0,
        "humidity_pct": 60,
        "wind_speed_kmh": 10.0,
        "precipitation_mm": 0.0,
        "weather_code": 0,
        "european_aqi": 30,
        "pm2_5": 8.2,
        "pm10": 12.1,
        "observed_at": "2026-12-10T13:00",
    },
    {
        "id": "porto",
        "name": "Porto",
        "region": "Norte",
        "lat": 41.1579,
        "lon": -8.6291,
        "temperature_c": 13.0,
        "humidity_pct": 70,
        "wind_speed_kmh": 14.0,
        "precipitation_mm": 1.2,
        "weather_code": 61,
        "european_aqi": 50,
        "pm2_5": 15.4,
        "pm10": 22.0,
        "observed_at": "2026-12-10T13:00",
    },
    {
        "id": "lisboa",
        "name": "Lisboa",
        "region": "Lisboa",
        "lat": 38.7223,
        "lon": -9.1393,
        "temperature_c": 17.0,
        "humidity_pct": 55,
        "wind_speed_kmh": 8.5,
        "precipitation_mm": 0.0,
        "weather_code": 2,
        "european_aqi": 72,
        "pm2_5": 24.0,
        "pm10": 35.0,
        "observed_at": "2026-12-10T13:00",
    },
]

client = TestClient(main.app)


def test_health_endpoint(monkeypatch: Any, tmp_path: Path) -> None:
    monkeypatch.setattr(main, "CACHE_DIR", str(tmp_path))
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["cache"]["exists"] is False


def test_data_endpoint_fetch_cache_and_filters(
    monkeypatch: Any, tmp_path: Path
) -> None:
    fetch_calls = 0

    def fake_fetch() -> list[dict[str, Any]]:
        nonlocal fetch_calls
        fetch_calls += 1
        return SAMPLE_RAW_RECORDS

    monkeypatch.setattr(main, "CACHE_DIR", str(tmp_path))
    monkeypatch.setattr("app.services.fetch_open_meteo_raw", fake_fetch)

    # First call fetches from upstream and populates cache
    resp1 = client.get("/api/data")
    assert resp1.status_code == 200
    data1 = resp1.json()
    assert data1["source"] == "open-meteo"
    assert data1["count"] == 3
    assert data1["total_available"] == 3
    assert fetch_calls == 1

    # Second call uses cache
    resp2 = client.get("/api/data")
    assert resp2.status_code == 200
    assert resp2.json()["source"] == "cache"
    assert fetch_calls == 1

    # Force refresh hits upstream again
    resp_refresh = client.get("/api/data?refresh=true")
    assert resp_refresh.status_code == 200
    assert resp_refresh.json()["source"] == "open-meteo"
    assert fetch_calls == 2

    # Filter by region (case-insensitive)
    resp_region = client.get("/api/data?region=centro")
    assert resp_region.status_code == 200
    assert resp_region.json()["count"] == 1
    assert resp_region.json()["records"][0]["id"] == "aveiro"

    # Filter by air quality category
    resp_aq = client.get("/api/data?air_quality=Fraca")
    assert resp_aq.status_code == 200
    assert resp_aq.json()["count"] == 1
    assert resp_aq.json()["records"][0]["id"] == "lisboa"

    # Filter by search substring
    resp_search = client.get("/api/data?search=por")
    assert resp_search.status_code == 200
    assert resp_search.json()["count"] == 1
    assert resp_search.json()["records"][0]["id"] == "porto"

    # Filter with no matches
    resp_empty = client.get("/api/data?region=Algarve")
    assert resp_empty.status_code == 200
    assert resp_empty.json()["count"] == 0
    assert resp_empty.json()["records"] == []


def test_stats_endpoint(monkeypatch: Any, tmp_path: Path) -> None:
    monkeypatch.setattr(main, "CACHE_DIR", str(tmp_path))
    monkeypatch.setattr(
        "app.services.fetch_open_meteo_raw", lambda: SAMPLE_RAW_RECORDS
    )

    resp = client.get("/api/stats")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_locations"] == 3
    assert body["global_avg_temperature_c"] == 15.0
    assert body["global_min_temperature_c"] == 13.0
    assert body["global_max_temperature_c"] == 17.0
    assert body["global_avg_european_aqi"] == 50.7
    assert body["air_quality_distribution"] == {"Boa": 1, "Moderada": 1, "Fraca": 1}
    assert len(body["by_region"]) == 3

    resp_filtered = client.get("/api/stats?region=Norte")
    assert resp_filtered.status_code == 200
    filtered_body = resp_filtered.json()
    assert filtered_body["total_locations"] == 1
    assert filtered_body["by_region"][0]["region"] == "Norte"
    assert filtered_body["by_region"][0]["avg_temperature_c"] == 13.0

    resp_search = client.get("/api/stats?search=avei")
    assert resp_search.status_code == 200
    assert resp_search.json()["total_locations"] == 1
    assert resp_search.json()["by_region"][0]["region"] == "Centro"


def test_upstream_failure_uses_stale_cache_or_returns_503(
    monkeypatch: Any, tmp_path: Path
) -> None:
    monkeypatch.setattr(main, "CACHE_DIR", str(tmp_path))

    def failing_fetch() -> list[dict[str, Any]]:
        raise httpx.ConnectError("upstream down")

    monkeypatch.setattr("app.services.fetch_open_meteo_raw", failing_fetch)

    # Without cache -> 503
    resp_503 = client.get("/api/data")
    assert resp_503.status_code == 503

    # With stale cache -> fallback works
    save_cache(
        tmp_path / CACHE_FILENAME,
        {
            "fetched_at": 0.0,
            "fetched_at_iso": "1970-01-01T00:00:00+00:00",
            "count": 1,
            "source": "open-meteo",
            "records": [
                {
                    "id": "aveiro",
                    "name": "Aveiro",
                    "region": "Centro",
                    "lat": 40.6405,
                    "lon": -8.6538,
                    "temperature_c": 15.0,
                    "humidity_pct": 60,
                    "wind_speed_kmh": 10.0,
                    "precipitation_mm": 0.0,
                    "weather_code": 0,
                    "weather_label": "Céu limpo",
                    "european_aqi": 30,
                    "air_quality_category": "Boa",
                    "pm2_5": 8.0,
                    "pm10": 12.0,
                    "observed_at": "2026-12-10T13:00",
                }
            ],
        },
    )
    resp_stale = client.get("/api/data")
    assert resp_stale.status_code == 200
    assert resp_stale.json()["source"] == "stale-cache"
    assert resp_stale.json()["count"] == 1
