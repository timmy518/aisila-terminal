"""기상 관측소 자료 갱신."""
import json
import os
import threading
import time

from weather_kr.clock import kst_now, ymd
from weather_kr.errors import KmaError
from weather_kr.hub import hub_text
from weather_kr.paths import STN_FILE
from weather_kr.stations_air import parse_air_stations
from weather_kr.stations_text import parse_stations

STN_SRC = {"SFC": ("/api/typ01/url/stn_inf.php", {"inf": "SFC", "stn": "", "help": "0"}), "AWS": ("/api/typ01/url/stn_inf.php", {"inf": "AWS", "stn": "", "help": "0"}),
           "UPP": ("/api/typ01/url/stn_inf.php", {"inf": "UPP", "stn": "", "help": "0"}), "NKO": ("/api/typ01/url/stn_inf.php", {"inf": "NKO", "stn": "", "help": "0"}),
           "UV": ("/api/typ01/url/stn_inf.php", {"inf": "UV", "stn": "", "help": "0"}), "WPF": ("/api/typ01/url/stn_wpf.php", {"stn": "0", "raw": "0", "help": "0"}),
           "AIR": ("/api/typ02/openApi/SfcYearlyInfoService/getrAirStnLstTbl", {"pageNo": "1", "numOfRows": "200", "dataType": "JSON", "year": "2016"})}
STN, STN_BAD, STN_LOCK = {}, {}, threading.Lock()


def stations(kind):
    """지점 표를 돌려준다. 한 주가 지났으면 다시 받고, 못 받으면 전에 받은 것을 쓴다. 받지 못한 직후 10분은 다시 부르지 않는다(호출을 아낀다)"""
    with STN_LOCK:
        if not STN:
            try:
                with open(STN_FILE, "r", encoding="utf-8") as fh: STN.update(json.load(fh))
            except Exception: pass
        hit, now = STN.get(kind), time.time()
        if hit and hit.get("rows") and now - hit.get("at", 0) < 7 * 86400: return hit["rows"]
        if now - STN_BAD.get(kind, 0) < 600: return (hit or {}).get("rows") or {}
        path, params = STN_SRC[kind]
        try:
            if kind != "AIR": params = {**params, "tm": ymd(kst_now())}
            text = hub_text(path, params, "stn")
            rows = parse_air_stations(text) if kind == "AIR" else parse_stations(text)
            if not rows: raise KmaError("지점 정보를 읽지 못했습니다")
        except KmaError:
            STN_BAD[kind] = now
            return (hit or {}).get("rows") or {}
        STN[kind] = {"at": now, "rows": rows}
        try:
            tmp = STN_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh: json.dump(STN, fh, ensure_ascii=False)
            os.replace(tmp, STN_FILE)
        except Exception: pass
        return rows
