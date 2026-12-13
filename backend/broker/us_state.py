"""토스 미국장 거래 구분."""
import re

# 화면이 부르는 미국 종목(yahoo_relay 의 WANTED — 지도 503 · 시장 목록 · 테이프 · 차트) 가운데 앞의 100개(차트·시장 목록 > 테이프 > 지도 큰 칸)는
# 웹소켓(trade:us, 한도 밖)으로 체결마다, 나머지는 현재가 조회(200종목씩)로 3초마다(묶음을 한도의 절반 넘게 쓰고 있으면 6초). 바뀐(체결 시각이 새로운) 값만 yahoo_relay.inject.
# 장 구분: 데이마켓 4 · 프리/애프터 2 · 정규장 1 (토스 장 운영 시간으로 가른다 — 아는 구간 밖의 체결은 버린다). 화면은 1이 아니면 시간외로 다룬다(지도는 '시간외 포함'일 때)
US_REST_EVERY, US_BATCH = 3.0, 200
RE_US = re.compile(r"^[A-Z]{1,5}(-[A-Z])?$")
HOURS = {"dayMarket": 4, "preMarket": 2, "regularMarket": 1, "afterMarket": 2}
SESS = {"windows": [], "cal_at": 0.0, "error": ""}  # [(시작 초, 끝 초, 장 이름)]
US = {"mode": "쉬는 중", "src": "", "polls": 0, "rows": 0, "ws_syms": 0, "rest_syms": 0, "missing": 0, "error": "", "last": {}, "rest_at": 0.0}
SESSION_KO = {"dayMarket": "데이마켓", "preMarket": "프리마켓", "regularMarket": "정규장", "afterMarket": "애프터마켓"}
