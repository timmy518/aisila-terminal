"""교통 안전 공지 레이어."""
import its_feeds
from monitoring.config import conf
from monitoring.records import table

# 2026-10-17 사용자: "VMS정보도 각위치별로 지도에", "재난상황정보나 위험물질 운송차량정보는 주기적으로 호출걸어서 … 지도에 위치 핑박아서 띄우고 동시에 사건탭에도",
# "가변형 속도제한표지정보도 가변형제한구간인곳들에서 같이 지도에" — 받기·고르기는 its_feeds.py (길 찾기와 같이 쓴다). 화면이 켜져 있는 동안 레이어의 every마다 부른다
def _its_layer(cols, rows_of):
    if not conf("its_kr_key"): return table(cols, [], need="its_kr_key")
    try: return table(cols, rows_of())
    except its_feeds.FeedError as err: raise RuntimeError(str(err)) from None


def live_disaster_kr(q): return _its_layer(its_feeds.INCIDENT_COLS, its_feeds.disaster_rows)


def live_hazmat_kr(q): return _its_layer(its_feeds.INCIDENT_COLS, its_feeds.hazmat_rows)
