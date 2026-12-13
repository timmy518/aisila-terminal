"""옵션 자료 출처와 필드 명세."""
import re

# ---- 옵션 체인: 무료 출처 넷을 서로 받쳐 쓴다 (2026-12-08)
# 예전 출처 CBOE 지연 시세(cdn.cboe.com …/delayed_quotes/options)는 12-08 부터 Cloudflare 403 이고, 그쪽 안내도 자동 수집을 막아 버렸다.
# 사용자 「직전거래일이라도 괜찮으니 전부 복구가 가능한곳으로해 … 저거 4개를 각각 서로간 보간 백업으로 겹치는건 두는구조가 좋은거같은데」.
#  marketdata  MarketData.app — 열쇠 marketdata_token(무료 가입). 무료는 하루 100크레딧(미 동부 9:30 초기화)이고 '다 닫힌 장'만 준다:
#              그날 자료는 다음 거래일 9:30:01 ET 에 열린다. 날짜를 주면 계약 1,000개당 1크레딧, expiration=all 이어야 만기 전부(안 주면 가까운 월물 하나).
#              호가·거래량·미결제·IV·그릭스 전부. 열쇠 없이도 AAPL 은 열린다(그쪽 견본)
#  alpaca      Alpaca 모의계좌 — 열쇠 alpaca_key_id·alpaca_secret(무료). 분당 200번, 하루 한도 없음. 스냅숏(참고 호가 indicative · 15분 지연 체결 · 그날 거래량 ·
#              IV·그릭스 — 당일 만기는 IV·그릭스 없음) + 계약 목록의 미결제약정 + 기초자산 IEX 값. 주식·ETF 옵션만(지수 옵션 없음)
#  tradytics   Tradytics — 열쇠 tradytics_key(무료). 분당 5번·하루 50번(00:00 UTC 초기화), 한 번에 1,000계약. 무료는 직전 장 마감의 호가·거래량·미결제·IV·그릭스
#  occ         OCC series-search — 열쇠 없음. 만기·행사가별 콜·풋 미결제약정만
# 차례(settings.json 의 options_order 로 바꿀 수 있다)대로 부르다 체인 전체를 준 곳 하나를 바탕으로 쓰고 빈 칸만 채운다(바탕 값은 고치지 않는다):
# 미결제약정이 비면 OCC 값 · IV 와 감마가 함께 비면(Alpaca 당일 만기 등) 호가 중간값으로 블랙-숄즈(화면과 같은 금리 4%·배당 없음) IV, 그 IV 로 그릭스.
# 체인을 주는 곳이 하나도 없으면 OCC 미결제약정만으로 낸다(맥스 페인·미결제 그림은 되고 호가·IV·감마는 빈다).
# 화면이 열 때만 받고 다음 자료가 나올 때까지 종목별로 기억한다 — 크레딧을 아끼려고 미리 받아 두는 정기 수집은 두지 않는다.
OPT_KEYS = {"marketdata_token": "marketdata", "alpaca_key_id": "alpaca", "alpaca_secret": "alpaca", "tradytics_key": "tradytics"}  # 열쇠 이름 → 출처 (암호화 볼트)

OPT_NAMES = {"marketdata": "MarketData.app", "alpaca": "Alpaca", "tradytics": "Tradytics", "occ": "OCC"}
# 지수 옵션의 표준 뿌리 — OCC 의 2SPX·4SPX·2AAPL 처럼 숫자가 붙은 뿌리(FLEX·조정 계약)와 SPXO 는 뺀다 (예전 CBOE 체인도 표준 뿌리만이었다)
OPT_ROOTS = {"SPX": ("SPX", "SPXW"), "NDX": ("NDX", "NDXP"), "RUT": ("RUT", "RUTW"), "VIX": ("VIX", "VIXW"), "XSP": ("XSP",), "DJX": ("DJX",), "OEX": ("OEX",), "XEO": ("XEO",)}

OPT_FIELDS = ["strike", "bid", "ask", "last", "vol", "oi", "iv", "delta", "gamma", "theta", "vega"]

RE_OPT_KEY = re.compile(r"^[!-~]{0,512}$")  # 보이는 아스키만 (띄어쓰기·줄바꿈 없음)
