"""항공 관측소 위치 해석."""
import json

from weather_kr.values import f

def parse_air_stations(text):
    out = {}
    def dig(x):
        if isinstance(x, dict):
            if "stn_id" in x and "lon" in x:
                lon, lat = f(x.get("lon"), -181), f(x.get("lat"), -91)
                if lon is not None and lat is not None: out[str(x["stn_id"])] = [round(lon, 4), round(lat, 4), str(x.get("stn_ko") or x["stn_id"])]
            for v in x.values(): dig(v)
        elif isinstance(x, list):
            for v in x: dig(v)
    try: dig(json.loads(text))
    except ValueError: pass
    return out
