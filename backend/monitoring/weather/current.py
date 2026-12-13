"""관제 지점 날씨."""
from monitoring.cache import cached
from monitoring.http import fetch
from monitoring.records import num

def live_weather(q):
    lat, lon = round(num(q.get("lat"), 37.5), 2), round(num(q.get("lon"), 127.0), 2)
    return cached(f"weather:{lat}:{lon}", 900, lambda: fetch("https://api.open-meteo.com/v1/forecast", params={"latitude": lat, "longitude": lon, "current": "temperature_2m,wind_speed_10m,wind_direction_10m,weather_code,precipitation,cloud_cover"}).json().get("current") or {})
