"""한국 시장 지도 — 코스피 200 · 코스닥 150 (2026-10-28 사용자 "지도창에 대해서 한국쪽 주식도 동일한 형식으로 볼수있게 탭만들어서" → "코스피200 코스닥150에 대해서 일단 각각 만들어봐").

미국 지도(market.load_map: S&P 500 · 섹터 > 업종 > 종목 · 칸 크기 = 지수 안 비중 · 색 = 1D·5D·20D)와 같은 꼴로 그릴 자료를 만든다. GET /api/mkt/kmap?idx=k200|q150

- 종목 범위: 지수 실제 구성 종목 — 운용사(삼성자산운용)가 날마다 공시하는 ETF 구성 종목(PDF)의 주식 (KODEX 200 → 코스피 200 · KODEX 코스닥150 → 코스닥 150,
  둘 다 지수 종목을 모두 담는다). 아래 '구성 종목' 칸. 거래소(KRX 정보데이터시스템)는 구성 종목을 로그인 뒤에만 준다.
  구성 종목을 못 받았고 받아 둔 명단도 없으면 토스증권 Open API /stocks/all (코스피·코스닥 보통주, securityType=STOCK)의
  시가총액 상위 200(코스피 200 근사) · 코스닥 상위 150(코스닥 150 근사)으로 고른다 (응답 basis 에 어느 쪽인지).
- 업종: 토스 섹터 — 대분류(depth 0) > 중분류(depth 1). 토스 자체 산업 분류이고 한 종목이 여러 섹터에 들 수 있다(문서). 하루 한 번(문서 권장) 받아 data/kr_sectors.json 에 남긴다.
  여러 중분류에 든 종목은 국내 시가총액 합이 가장 큰 중분류에 놓는다(삼성전자 → 반도체). 다른 후보는 cands 로 같이 내보낸다(화면에서 바꿔 볼 수 있게).
- 시가총액(칸 크기): 토스 섹터 구성 주식의 marketCapitalization(매일 갱신). 섹터에 없는 종목은 토스 /stocks 발행주식수 × /prices 현재가.
- 가격·1D: 네이버 실시간(polling.finance.naver.com — robots.txt 없음, 터미널이 이미 쓰는 곳, 한 번에 50종목). 평일 08~20시엔 10초 보관, 그 밖엔 30분.
- 장중 실시간(11-06, 아래 '실시간' 칸): 지도를 보는 동안 시가총액 큰 종목은 토스 국내 실시간 연결(체결마다)에, 나머지는 토스 현재가 3초 조회로 받아
  지도 전용 줄(GET /api/mkt/kmap/ticks)에 넣는다 — 화면은 그 줄을 이어 받아 그 칸만 고친다. 네이버 10초 보관 값은 전일 종가·예비.
- 5D·20D 기준 종가: Yahoo 일봉 3개월(005930.KS · 091990.KQ 꼴) — 미국 지도와 같은 셈(거래한 날을 빼고 5·20거래일 전 종가). 3시간 보관.
- 쓰지 않은 곳(까닭): 네이버 증권 화면·m.stock.naver.com·finance.naver.com 지수 편입 종목(robots.txt 가 모두 막음) · 와이즈인덱스 WICS(같음)
  · KRX 정보데이터시스템(로그인 필요 — 구성 종목 조회가 'LOGOUT') · KRX Open API(인증키 필요, 지수 구성 종목 서비스를 찾지 못함).
토스 호출은 toss.get 위에서만(허용 주소·묶음 빠르기·토큰 한 개). 하루 약 (대·중분류 섹터 수 + 2 + 몇)번.
market.py 를 불러오지 않는다(PC 시험 때 market 을 불러오면 바깥 수집이 실제로 돈다 — 10-28 번역 창 사고).
"""
from kmap.updates import router as kmap_updates
from kmap.snapshot import router as kmap_snapshot

from fastapi import APIRouter

from kmap.clock import _kr_open, _ms_day, _today
from kmap.sector_source import SECT
from kmap.sector_cache import ensure_sectors
from kmap.state import LIVE, TICKS, TOSS_LAST
from kmap.viewers import _viewing, live_syms
from kmap.ticks import push
from kmap.coverage import _live_info

router = APIRouter(prefix="/api/mkt")
# ---------------------------------------------------------------- 업종 (토스 섹터, 하루 한 번)

# ---------------------------------------------------------------- 구성 종목 (운용사 ETF 구성 종목, 6시간마다)
# ---------------------------------------------------------------- 가격 (네이버 실시간) · 일봉 (Yahoo)

# ---------------------------------------------------------------- 실시간 (11-06)
router.include_router(kmap_snapshot)

router.include_router(kmap_updates)

@router.get("/kmap/live")
def get_kmap_live():
    """실시간 점검용 (11-06): 보는 지도 · 장 시간 · 지도 종목 가운데 토스 실시간 연결로 받는 수 · 현재가 조회 상태 · 지도 전용 줄 (토스를 부르지 않는다)"""
    views = _viewing()
    stocks = [{"sym": sym[:6]} for idx in views for _, sym in LIVE["syms"].get(idx) or []]
    return {"viewing": list(views), "open": _kr_open(), "map_syms": len(stocks), "rows_sent": LIVE["rows"],
            "ticks": {"seq": TICKS["seq"], "kept": len(TICKS["rows"]), "waiting": TICKS["waiting"], "toss_today": sum(1 for p, ms in list(TOSS_LAST.values()) if _ms_day(ms) == _today())},
            **_live_info(stocks)}


@router.get("/kmap/sectors")
def get_kmap_sectors():
    """업종 자료 점검용: 섹터 수·종목 수·여러 섹터에 든 종목 수 (대표 업종 고르는 규칙을 손볼 때 본다)"""
    ensure_sectors()
    data = SECT["data"]
    if not data: return {"building": SECT["busy"], "progress": SECT["progress"], "error": SECT["error"]}
    secs, members = data["sectors"], data["members"]
    multi = [len(m["d1"]) for m in members.values()]
    return {"ts": data.get("ts"), "sectors": {"depth0": sum(1 for s in secs.values() if s["depth"] == 0), "depth1": sum(1 for s in secs.values() if s["depth"] == 1),
            "depth2": sum(1 for s in secs.values() if s["depth"] == 2)}, "members": len(members), "universe": {k: len(v) for k, v in data["universe"].items()},
            "extra_caps": len(data.get("extra_caps") or {}), "d1_per_stock": {str(k): multi.count(k) for k in sorted(set(multi))},
            "top_depth0": sorted(([s["name"], s["n"], round(s["cap"])] for s in secs.values() if s["depth"] == 0), key=lambda x: -x[2])[:30],
            "building": SECT["busy"], "error": SECT["error"]}
