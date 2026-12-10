from __future__ import annotations

import math
from typing import Any

PORTUGAL_LOCATIONS: list[dict[str, Any]] = [
    # Norte
    {"id": "viana-do-castelo", "name": "Viana do Castelo", "region": "Norte", "lat": 41.6932, "lon": -8.8329},
    {"id": "braga", "name": "Braga", "region": "Norte", "lat": 41.5454, "lon": -8.4265},
    {"id": "porto", "name": "Porto", "region": "Norte", "lat": 41.1579, "lon": -8.6291},
    {"id": "vila-real", "name": "Vila Real", "region": "Norte", "lat": 41.3006, "lon": -7.7441},
    {"id": "braganca", "name": "Bragança", "region": "Norte", "lat": 41.8061, "lon": -6.7567},
    # Centro
    {"id": "aveiro", "name": "Aveiro", "region": "Centro", "lat": 40.6405, "lon": -8.6538},
    {"id": "viseu", "name": "Viseu", "region": "Centro", "lat": 40.6566, "lon": -7.9125},
    {"id": "guarda", "name": "Guarda", "region": "Centro", "lat": 40.5373, "lon": -7.2676},
    {"id": "coimbra", "name": "Coimbra", "region": "Centro", "lat": 40.2033, "lon": -8.4103},
    {"id": "castelo-branco", "name": "Castelo Branco", "region": "Centro", "lat": 39.8222, "lon": -7.4919},
    {"id": "leiria", "name": "Leiria", "region": "Centro", "lat": 39.7436, "lon": -8.8071},
    # Lisboa
    {"id": "santarem", "name": "Santarém", "region": "Lisboa", "lat": 39.2362, "lon": -8.6859},
    {"id": "lisboa", "name": "Lisboa", "region": "Lisboa", "lat": 38.7223, "lon": -9.1393},
    {"id": "setubal", "name": "Setúbal", "region": "Lisboa", "lat": 38.5244, "lon": -8.8882},
    # Alentejo
    {"id": "portalegre", "name": "Portalegre", "region": "Alentejo", "lat": 39.2967, "lon": -7.4285},
    {"id": "evora", "name": "Évora", "region": "Alentejo", "lat": 38.5714, "lon": -7.9135},
    {"id": "beja", "name": "Beja", "region": "Alentejo", "lat": 38.0151, "lon": -7.8632},
    # Algarve
    {"id": "faro", "name": "Faro", "region": "Algarve", "lat": 37.0194, "lon": -7.9322},
    # Ilhas
    {"id": "funchal", "name": "Funchal", "region": "Ilhas", "lat": 32.6669, "lon": -16.9241},
    {"id": "ponta-delgada", "name": "Ponta Delgada", "region": "Ilhas", "lat": 37.7412, "lon": -25.6756},
]

_WMO_WEATHER_LABELS: dict[int, str] = {
    0: "Céu limpo",
    1: "Maioritariamente limpo",
    2: "Parcialmente nublado",
    3: "Nublado",
    45: "Nevoeiro",
    48: "Nevoeiro",
    51: "Chuvisco",
    53: "Chuvisco",
    55: "Chuvisco",
    56: "Chuvisco",
    57: "Chuvisco",
    61: "Chuva",
    63: "Chuva",
    65: "Chuva",
    66: "Chuva",
    67: "Chuva",
    71: "Neve",
    73: "Neve",
    75: "Neve",
    77: "Neve",
    80: "Aguaceiros",
    81: "Aguaceiros",
    82: "Aguaceiros",
    85: "Aguaceiros de neve",
    86: "Aguaceiros de neve",
    95: "Trovoada",
    96: "Trovoada",
    99: "Trovoada",
}


def wmo_weather_label(code: int | None) -> str:
    """Map a WMO weather code to a human-readable Portuguese label."""
    if code is None:
        return "Desconhecido"
    return _WMO_WEATHER_LABELS.get(int(code), "Desconhecido")


def classify_air_quality(aqi: float | int | None) -> str:
    """Classify European AQI into Portuguese air quality categories."""
    if aqi is None or (isinstance(aqi, float) and math.isnan(aqi)):
        return "Desconhecida"
    if aqi <= 40:
        return "Boa"
    if aqi <= 60:
        return "Moderada"
    return "Fraca"
