"""강수 레이더 지도."""
from monitoring.cache import cached
from monitoring.http import fetch

def live_radar(q):
    """비 레이더 타일 주소 (RainViewer). 타일은 브라우저가 직접 받는다."""
    def make():
        body = fetch("https://api.rainviewer.com/public/weather-maps.json").json()
        last = (body.get("radar") or {}).get("past")[-1]
        return {"tiles": f"{body['host']}{last['path']}/256/{{z}}/{{x}}/{{y}}/2/1_1.png", "ts": last["time"]}
    return cached("radar", 300, make)
