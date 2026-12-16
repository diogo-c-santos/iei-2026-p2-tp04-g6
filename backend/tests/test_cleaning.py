from app.cleaning import clean_geo_records
from app.locations import classify_air_quality, wmo_weather_label


def test_clean_geo_records_empty_input() -> None:
    assert clean_geo_records([]) == []


def test_clean_geo_records_drops_invalid_and_duplicates() -> None:
    raw = [
        {
            "id": "porto",
            "name": "Porto",
            "region": "Norte",
            "lat": 41.1579,
            "lon": -8.6291,
            "temperature_c": 15.2,
            "humidity_pct": None,
            "wind_speed_kmh": None,
            "precipitation_mm": None,
            "weather_code": 0,
            "european_aqi": 28,
        },
        {
            "id": "porto",
            "name": "Porto Duplicado",
            "region": "Norte",
            "lat": 41.1579,
            "lon": -8.6291,
            "temperature_c": 99.9,
        },
        {
            "id": "bad-lat",
            "name": "Invalido",
            "region": "Centro",
            "lat": 120.0,
            "lon": -8.0,
            "temperature_c": 14.0,
        },
        {
            "id": "bad-lon",
            "name": "Invalido Lon",
            "region": "Centro",
            "lat": 40.0,
            "lon": -200.0,
            "temperature_c": 14.0,
        },
        {
            "id": "no-temp",
            "name": "Sem Temp",
            "region": "Centro",
            "lat": 40.0,
            "lon": -8.0,
            "temperature_c": None,
        },
        {
            "id": "aveiro",
            "name": "Aveiro",
            "region": "Centro",
            "lat": 40.6405,
            "lon": -8.6538,
            "temperature_c": 16.4,
            "humidity_pct": 60,
            "wind_speed_kmh": 12.0,
            "precipitation_mm": 0.4,
            "weather_code": 61,
            "european_aqi": 52,
        },
    ]

    cleaned = clean_geo_records(raw)
    assert len(cleaned) == 2
    assert [item["id"] for item in cleaned] == ["aveiro", "porto"]

    porto = cleaned[1]
    assert porto["precipitation_mm"] == 0.0
    assert porto["wind_speed_kmh"] == 12.0
    assert porto["humidity_pct"] == 60
    assert porto["weather_label"] == "Céu limpo"
    assert porto["air_quality_category"] == "Boa"

    aveiro = cleaned[0]
    assert aveiro["weather_label"] == "Chuva"
    assert aveiro["air_quality_category"] == "Moderada"


def test_clean_geo_records_all_optional_missing_produces_no_nan() -> None:
    raw = [
        {
            "id": "faro",
            "name": "Faro",
            "region": "Algarve",
            "lat": 37.0194,
            "lon": -7.9322,
            "temperature_c": 18.0,
            "humidity_pct": None,
            "wind_speed_kmh": None,
            "precipitation_mm": None,
            "weather_code": None,
            "european_aqi": None,
            "pm2_5": None,
            "pm10": None,
        }
    ]
    cleaned = clean_geo_records(raw)
    assert len(cleaned) == 1
    rec = cleaned[0]
    assert rec["precipitation_mm"] == 0.0
    assert rec["wind_speed_kmh"] == 0.0
    assert rec["humidity_pct"] is None
    assert rec["european_aqi"] is None
    assert rec["pm2_5"] is None
    assert rec["air_quality_category"] == "Desconhecida"
    assert rec["weather_label"] == "Desconhecido"


def test_wmo_weather_label_and_air_quality_thresholds() -> None:
    assert wmo_weather_label(0) == "Céu limpo"
    assert wmo_weather_label(95) == "Trovoada"
    assert wmo_weather_label(999) == "Desconhecido"
    assert classify_air_quality(20) == "Boa"
    assert classify_air_quality(40) == "Boa"
    assert classify_air_quality(41) == "Moderada"
    assert classify_air_quality(60) == "Moderada"
    assert classify_air_quality(61) == "Fraca"
    assert classify_air_quality(None) == "Desconhecida"
