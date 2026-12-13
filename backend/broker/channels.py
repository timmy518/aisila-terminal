"""토스 실시간 채널 상태."""
import re

# 국내: 화면이 보는 국내 종목(streaming.trades._watched — 시장 탭 국내 체결 테이프 40종목·차트·리서치 탭)을, 남는 자리에 한국 지도(kr_map.live_syms)를 체결마다 시세 합류 줄에 (streaming.trades._emit, 출처 't').
#   네이버 2초 조회(출처 'n')는 그대로 둔다: 화면은 종목마다 시각이 가장 새로운 값만 쓰므로 겹쳐도 되고, 토스가 끊기면 네이버가 이어 준다. 국내 장(평일 08~20시)일 때만
#   + 한국 지도를 보는 동안(11-06) 지도 종목을 시가총액 큰 순으로 남는 자리에 (테이프·차트가 먼저 — kr_wanted). 지도 때문에만 받는 종목의 체결은
#     시세 합류 줄이 아니라 kr_map.push(지도 전용 줄)로 보낸다(_send_kr) — /trades 를 받는 다른 화면에 가지 않고, market 수집도 깨우지 않는다.
#     서버가 구독을 확정한 코드(SUBS)와 보낸 선언(DECL)이 겹치는 것만 '실시간 연결로 받는 중' — 지도의 토스 현재가 조회(kr_map._rest_loop)는 그 종목을 건너뛴다
# 미국: us_loop 이 고른 100종목만 (데이마켓, 또는 Yahoo가 끊긴 동안) → yahoo_relay.inject
# 볼 종목이 1분 동안 없으면 닫는다 (연결 자리를 비워 둔다)
WS_HOST, WS_PATH, WS_MAX, WS_IDLE, WS_PING = "openapi-ws.tossinvest.com", "/ws/v1", 100, 60, 60
RE_KR = re.compile(r"^[0-9A-Z]{6}\.(KS|KQ)$")  # 국내 종목코드: 숫자 6자리, 또는 영문이 섞인 6자리(0126Z0 — 토스 문서 '숫자 또는 영문·숫자 조합', 11-06 넓힘)
STREAMS = {kind: {"state": "쉬는 중", "codes": 0, "subscribed": 0, "rejected": {}, "msgs": 0, "trades": 0, "connects": 0, "error": "", "last_trade": 0.0} for kind in ("kr", "us")}
SUBS = {"kr": set(), "us": set()}  # 서버가 구독을 확정한 코드 (선언 ack 의 subscribed, 'trade:kr:005930' → '005930') — 연결이 닫히면 비운다 (11-06)
DECL = {"kr": set(), "us": set()}  # 마지막으로 보낸 선언의 코드 (11-06) — 보냄~확인 사이나 선언이 실패한 동안 빠진 종목은 현재가 조회가 메운다
KR_ROUTE = {"watch": set(), "map": set()}  # kr_wanted 가 고른 국내 코드의 출처: 화면(테이프·차트) · 한국 지도 — 체결을 넘길 곳을 가른다 (_send_kr, 11-06)
KR_LIVE_QUIET = 30  # 국내 연결에서 이 초 동안 체결이 없으면 '조용함'으로 보고 지도는 그 종목도 현재가로 조회한다 (11-06)
STREAM = STREAMS["kr"]
CHANNEL = {"kr": "trade:kr", "us": "trade:us"}

US_WANT = {"codes": {}, "at": 0.0}  # us_loop 이 고른 미국 종목 {토스 이름(BRK.B): 화면 이름(BRK-B)} · 고른 때
