import os
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from app.analytics import compute_stats, filter_records
from app.schemas import GeoDataResponse, StatsResponse
from app.services import get_cache_status, get_geo_data

CACHE_DIR = os.getenv("CACHE_DIR", "/data/cache")
CACHE_TTL_SECONDS = int(os.getenv("CACHE_TTL_SECONDS", "600"))
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:8080").split(",")
    if origin.strip()
]

app = FastAPI(
    title="IEI Geo-Dados API",
    version="0.2.0",
    description="API de meteorologia e qualidade do ar (Open-Meteo).",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)


def _load_geo_payload(refresh: bool = False) -> dict[str, Any]:
    """Load geo-weather payload from cache/Open-Meteo or raise HTTP 503."""
    try:
        return get_geo_data(
            cache_dir=CACHE_DIR,
            ttl_seconds=CACHE_TTL_SECONDS,
            force_refresh=refresh,
        )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=503,
            detail="Serviço Open-Meteo temporariamente indisponível e sem cache local.",
        ) from exc


@app.get("/api/health")
def health_check() -> dict[str, Any]:
    """Return service and cache configuration health status."""
    return {
        "status": "ok",
        "service": "backend",
        "cache_dir": CACHE_DIR,
        "cache": get_cache_status(CACHE_DIR, CACHE_TTL_SECONDS),
    }


@app.get("/api/data", response_model=GeoDataResponse)
def get_data(
    region: str | None = Query(default=None, description="Filtrar por região"),
    air_quality: str | None = Query(
        default=None, description="Filtrar por categoria de qualidade do ar"
    ),
    search: str | None = Query(
        default=None, description="Pesquisar por nome de localidade ou região"
    ),
    refresh: bool = Query(
        default=False, description="Forçar atualização na API Open-Meteo"
    ),
) -> dict[str, Any]:
    """Return cleaned geo-weather records with optional dynamic filtering."""
    payload = _load_geo_payload(refresh=refresh)
    all_records = payload.get("records", [])
    filtered = filter_records(
        all_records,
        region=region,
        air_quality=air_quality,
        search=search,
    )

    available_regions = sorted({str(r["region"]) for r in all_records})
    available_aq = sorted({str(r["air_quality_category"]) for r in all_records})

    return {
        "source": payload["source"],
        "fetched_at_iso": payload["fetched_at_iso"],
        "count": len(filtered),
        "total_available": len(all_records),
        "filters": {
            "region": region,
            "air_quality": air_quality,
            "search": search,
        },
        "available_regions": available_regions,
        "available_air_quality": available_aq,
        "records": filtered,
    }


@app.get("/api/stats", response_model=StatsResponse)
def get_stats(
    region: str | None = Query(default=None, description="Filtrar por região"),
    air_quality: str | None = Query(
        default=None, description="Filtrar por categoria de qualidade do ar"
    ),
    search: str | None = Query(
        default=None, description="Pesquisar por nome de localidade ou região"
    ),
    refresh: bool = Query(
        default=False, description="Forçar atualização na API Open-Meteo"
    ),
) -> dict[str, Any]:
    """Return aggregated statistics globally and grouped by region."""
    payload = _load_geo_payload(refresh=refresh)
    filtered = filter_records(
        payload.get("records", []),
        region=region,
        air_quality=air_quality,
        search=search,
    )
    stats = compute_stats(filtered)
    return {
        "source": payload["source"],
        "fetched_at_iso": payload["fetched_at_iso"],
        **stats,
    }
