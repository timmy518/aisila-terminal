"""심해 부표 지도 레이어."""
from coastal.buoys.snapshot import dart_state

MODE_KO = {"event": "이벤트 모드 (부표가 해수면 이상 감지)", "normal": "평소 (15분 값, 1시간마다)", "stale": "자료 끊김"}
BADGE = {"event": "감지", "normal": "DART", "stale": "끊김"}


def layer_dart(q):
    """레이어 'DART 심해 쓰나미 부표' — 부표마다 상태 표지"""
    cols = ["lon", "lat", "b", "mode", "id", "name", "state", "h", "dev", "ts", "since"]
    rows = [[r["lon"], r["lat"], BADGE[r["mode"]], r["mode"], r["id"], r["name"], MODE_KO[r["mode"]] + (f" · {r['error']}" if r["error"] else ""), r["h"], r["dev"], r["ts"], r["since"]] for r in dart_state()]
    return {"cols": cols, "rows": rows, "every": 60}
