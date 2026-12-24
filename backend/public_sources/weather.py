"""Fixed city centers only. Weather returned here is a current reading, not a forecast."""
from datetime import datetime, timezone

from public_sources.errors import SourceError
from public_sources.observations import number
from public_sources.transport import fetch_json

CITIES = {
    "seoul":("서울",37.57,126.98), "busan":("부산",35.18,129.08),
    "jeju":("제주",33.50,126.53), "tokyo":("도쿄",35.68,139.69),
    "singapore":("싱가포르",1.29,103.85), "hongkong":("홍콩",22.32,114.17),
    "nyc":("뉴욕",40.71,-74.01), "toronto":("토론토",43.65,-79.38),
    "vancouver":("밴쿠버",49.28,-123.12), "london":("런던",51.51,-0.13),
    "paris":("파리",48.86,2.35), "rotterdam":("로테르담",51.92,4.48),
    "sydney":("시드니",-33.87,151.21), "losangeles":("로스앤젤레스",34.05,-118.24),
}
CHOICES = {k:v[0] for k,v in CITIES.items()}


def _value(value, unit):
    n = number(value)
    return f"{n:g} {unit}" if n is not None else "미제공"


def lookup(query, credential):
    if query not in CITIES:
        raise SourceError("input")
    city, lat, lon = CITIES[query]
    raw = fetch_json("openweather", "/data/2.5/weather",
                     params={"units":"metric","lat":lat,"lon":lon,"appid":credential})
    if str(raw.get("cod")) != "200":
        raise SourceError("format")
    moment = datetime.fromtimestamp(int(raw["dt"]), timezone.utc).isoformat(timespec="seconds")
    main = raw["main"]
    fields = {"기온":_value(main.get("temp"),"°C"), "습도":_value(main.get("humidity"),"%"),
              "풍속":_value((raw.get("wind") or {}).get("speed"),"m/s"),
              "시간당 강수":_value((raw.get("rain") or {}).get("1h"),"mm"),
              "기압":_value(main.get("pressure"),"hPa")}
    row = {"key":query+"-"+moment, "title":city, "date":moment, "fields":fields,
           "url":"https://openweathermap.org/"}
    return {"records":[row], "caption":"OpenWeather · 도시별 현재 기상 · UTC"}
