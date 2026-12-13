"""자산군 수익률·변동성."""
from datetime import datetime, timezone

from markets.cache import Cache
from markets.refresh import map_ttl
from markets.spark import yahoo_spark

# 자산군 성적표: (종목, 이름)
ASSET_CLASSES = [("SPY", "S&P 500"), ("QQQ", "나스닥 100"), ("IWM", "미국 소형주"), ("EFA", "선진국 주식"), ("EEM", "신흥국 주식"),
                 ("^KS11", "코스피"), ("TLT", "미 장기 국채"), ("HYG", "하이일드 채권"), ("GLD", "금"), ("CL=F", "WTI 유가"),
                 ("DX-Y.NYB", "달러지수"), ("BTC-USD", "비트코인")]
# 변동성 지표: (종목, 이름, 설명)
VOL_GAUGES = [("^VIX9D", "VIX 9일", "앞으로 9일의 예상 변동성"), ("^VIX", "VIX", "앞으로 30일의 예상 변동성"),
              ("^VIX3M", "VIX 3개월", "앞으로 3개월의 예상 변동성"), ("^VVIX", "VVIX", "VIX 자체의 변동성"),
              ("^MOVE", "MOVE", "미 국채 시장의 예상 변동성"), ("^SKEW", "SKEW", "급락에 대비하는 옵션 수요. 높을수록 꼬리 위험을 크게 본다")]


def load_assets():
    """자산군별 수익률(1일·1주·1달·연초 이후)과 변동성 지표."""
    raw = yahoo_spark([s for s, _ in ASSET_CLASSES] + [s for s, _, _ in VOL_GAUGES], "1y", "1d")
    this_year = datetime.now(timezone.utc).year

    def series(sym):
        v = raw.get(sym, {})
        return [(t, c) for t, c in zip(v.get("timestamp") or [], v.get("close") or []) if c is not None]

    assets = []
    for sym, name in ASSET_CLASSES:
        s = series(sym)
        if len(s) < 25: continue
        closes = [c for _, c in s]
        chg = lambda base: round((closes[-1] / base - 1) * 100, 2)
        before_year = [c for t, c in s if datetime.fromtimestamp(t, timezone.utc).year < this_year]  # 작년 마지막 종가가 연초 이후의 기준
        assets.append({"sym": sym, "name": name, "d1": chg(closes[-2]), "w1": chg(closes[-6]), "m1": chg(closes[-22]),
                       "ytd": chg(before_year[-1]) if before_year else None})
    vol = []
    for sym, name, note in VOL_GAUGES:
        closes = [c for _, c in series(sym)]
        if len(closes) < 2: continue
        vol.append({"sym": sym, "name": name, "note": note, "value": round(closes[-1], 2), "chg": round(closes[-1] - closes[-2], 2),
                    "spark": [round(c, 2) for c in closes[-60:]]})
    if not assets: raise RuntimeError("자산군 시세를 받지 못함")
    return {"assets": assets, "vol": vol}


ASSETS = Cache("자산군", load_assets, lambda: 300 if map_ttl() == 120 else 1800)
