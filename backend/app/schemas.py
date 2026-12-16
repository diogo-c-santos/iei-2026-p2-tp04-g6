from __future__ import annotations

from pydantic import BaseModel


class GeoRecord(BaseModel):
    """Single cleaned geo-weather and air quality observation."""

    id: str
    name: str
    region: str
    lat: float
    lon: float
    temperature_c: float
    humidity_pct: int | None = None
    wind_speed_kmh: float | None = None
    precipitation_mm: float | None = None
    weather_code: int | None = None
    weather_label: str
    european_aqi: int | None = None
    air_quality_category: str
    pm2_5: float | None = None
    pm10: float | None = None
    observed_at: str | None = None


class GeoDataResponse(BaseModel):
    """Response payload for GET /api/data."""

    source: str
    fetched_at_iso: str
    count: int
    total_available: int
    filters: dict[str, str | None]
    available_regions: list[str]
    available_air_quality: list[str]
    records: list[GeoRecord]


class RegionStats(BaseModel):
    """Aggregated weather and air quality metrics per region."""

    region: str
    count: int
    avg_temperature_c: float
    min_temperature_c: float
    max_temperature_c: float
    avg_humidity_pct: float | None = None
    avg_european_aqi: float | None = None


class StatsResponse(BaseModel):
    """Response payload for GET /api/stats."""

    source: str
    fetched_at_iso: str
    total_locations: int
    global_avg_temperature_c: float | None = None
    global_min_temperature_c: float | None = None
    global_max_temperature_c: float | None = None
    global_avg_european_aqi: float | None = None
    air_quality_distribution: dict[str, int]
    by_region: list[RegionStats]
