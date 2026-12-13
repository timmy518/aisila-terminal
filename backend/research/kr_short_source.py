"""국내 공매도 제공처 조회."""

# ---- 국내 종목 공매도 (12-08 사용자 「한국종목 공매도 자료도 … 리서치탭에서 못붙이나?」 → 「그럼 붙여봐 근데 토스 호출한도는 괜찮은지 붙이기전에 확인해봐」)
# 토스증권 Open API 두 갈래: 공매도 동향(그날 공매도 거래량·거래대금·전체 거래 대비 비중) · 대차거래 동향(체결·상환·잔고).
#  - KRX 정보데이터시스템은 로그인 뒤에만 준다(11-11 'LOGOUT'). 토스 묶음 STOCK_TRADING_TREND(초당 10회 — 시세 묶음과 한도가 따로)는 여기서만 쓴다.
#  - 화면이 국내 종목을 열 때만 두 번 부르고 _kr_short_ttl 동안 기억한다. 부르는 빠르기·429 쉬기·토큰은 toss.get 이 맡는다(토큰을 새로 받지 않는다).
#  - 토스에 없는 것: KRX 공매도 순보유잔고(이틀 늦게 공개). 대차잔고는 헤지 등 공매도가 아닌 목적으로 빌린 주식도 들어 있어 그 값과 다르다.
#  - 비중의 분모는 시간외종가·애프터마켓까지 넣은 그날 전체 거래다(토스 문서) — KRX 화면 숫자와 조금 다를 수 있다.
KR_SHORT_DAYS = 60  # 받는 거래일 수(약 석 달) — 토스는 한 번에 100까지 주고, 몇 개를 받든 한 번 부르는 것은 같다
KR_SHORT_GONE = ("unsupported-market", "stock-not-found", "invalid-request")  # 그 종목엔 없는 자료라는 토스 오류 — 다시 불러도 같다


def _kr_short_part(path):
    """한 갈래(최신순 기록) 받기 → (기록, 못 받은 까닭). 그 종목엔 없는 자료면 빈 목록과 까닭,
    연결·한도·토큰·권한 문제는 그대로 올려 Cache 가 잠시 뒤 다시 부르게 한다"""
    import toss  # 늦게 불러온다 — toss 를 못 불러와도 market 은 뜬다(main.py 가 모듈마다 따로 불러오는 것과 같은 뜻)
    try:
        res = toss.get(path, {"count": KR_SHORT_DAYS}) or {}
    except toss.TossError as e:
        if e.code in KR_SHORT_GONE: return [], e.message
        raise
    return [r for r in (res.get("records") or []) if isinstance(r, dict) and r.get("date")], ""
