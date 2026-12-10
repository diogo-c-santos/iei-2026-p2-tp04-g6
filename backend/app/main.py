import os
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.services import get_cache_status

CACHE_DIR = os.getenv("CACHE_DIR", "/data/cache")
CACHE_TTL_SECONDS = int(os.getenv("CACHE_TTL_SECONDS", "600"))
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:8080").split(",")
    if origin.strip()
]

app = FastAPI(
    title="IEI Geo-Dados API",
    version="0.1.0",
    description="API de meteorologia e qualidade do ar (Open-Meteo).",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check() -> dict[str, Any]:
    """Return service and cache configuration health status."""
    return {
        "status": "ok",
        "service": "backend",
        "cache_dir": CACHE_DIR,
        "cache": get_cache_status(CACHE_DIR, CACHE_TTL_SECONDS),
    }
