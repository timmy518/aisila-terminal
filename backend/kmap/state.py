"""국내 지도 실시간 상태."""
import os
import threading

# 사용자 「지도쪽에 코스피 코스닥이 실시간으로 안변하는데」 · 「토스쪽에서 받는값으로 실시간갱신되도록」 → 토스 한도 확인 뒤 「진행해」.
# 화면이 한국 지도를 보는 동안 · 국내 장 시간(_kr_open)에만. 화면은 지도 전용 실시간 줄 GET /kmap/ticks 를 이어 받는다 — /trades 와 따로다
# (검토 지적: /trades 를 부르면 market 의 네이버 2초·구글·Finnhub 수집이 깨어나 네이버 부하가 늘고, 지도 값이 /trades 를 받는 다른 화면에도 갔다).
#  ① 지도 종목을 시가총액 큰 순으로 토스 국내 실시간 연결에 더한다 — toss.kr_wanted 가 live_syms() 를 읽어 테이프·차트 다음 남는 자리(연결당 100)에.
#     체결마다(종목당 1초 묶음), 호출 한도 밖. 지도 때문에 받는 종목의 체결은 toss._send_kr 가 push() 로 넘긴다.
#  ② 실시간 연결로 받는 중이 아닌 지도 종목(toss.kr_live_codes 밖)은 토스 현재가(한 번에 200종목, MARKET_DATA 묶음)를 REST_EVERY 초마다
#     — 지도 하나에 3초에 1번(초당 0.33번, 한도 15의 약 2%). 오늘 체결이고 가격·시각이 바뀐 것만 push().
#  /kmap 은 토스에서 받은 오늘 값이 있으면 그 가격으로 1D·5D·20D 를 셈한다(네이버 값과 번갈아 보이지 않게 — NXT 장전·장후엔 둘이 다르다).
#  화면이 체결로 칸을 고칠 때 쓸 오늘 기준 종가(b1·b5·b20)와 그 가격의 체결 시각(t)도 같이 준다. 네이버 10초 보관 값은 전일 종가·예비로 그대로.
#  market 은 불러오지 않는다(맨 위 까닭). 현재가 조회 스레드는 market 이 있을 때(NAS)만 띄운다 — PC 시험에서 토스를 불러 NAS 토큰을 죽이지 않게. 시험할 때는 TOSS_THREADS=0.
VIEW_TTL, REST_EVERY, REST_BATCH, TICK_MAX, TICK_GATHER = 30, 3.0, 200, 6000, 0.25
THREADS = os.getenv("TOSS_THREADS", "1") != "0"
LIVE = {"views": {}, "syms": {}, "merged": ((), 0.0, []), "thread": None, "state": "쉬는 중", "polls": 0, "rows": 0, "fails": 0, "error": "",
        "rest_syms": 0, "last": {}, "tick_seen": 0.0, "ok_at": 0.0}  # ok_at: 현재가 조회가 마지막으로 성공한 때 (토스 값을 믿어도 되나 — /kmap)
LIVE_LOCK = threading.Lock()
TICKS = {"seq": 0, "rows": [], "waiting": 0}  # 지도 전용 줄: (번호, Yahoo 꼴, 가격, 체결 시각 ms, 출처) — 번호는 1씩 늘어 앞에서만 잘린다
TICK_COND = threading.Condition()
TOSS_LAST = {}  # 코드 6자리 -> (가격, 체결 시각 ms) — 토스에서 받은 마지막 값 (/kmap 은 오늘 것만 쓴다)
