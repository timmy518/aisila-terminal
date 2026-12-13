"""디지털 자산 심리 세부 지표."""
import math
import time
from datetime import datetime, timezone

from regional.crypto.daily import binance_daily
from regional.crypto.percentile import rank
from regional.http import get
from regional.memo import memo

FG_BANDS = [(25, "extreme fear"), (45, "fear"), (55, "neutral"), (75, "greed"), (101, "extreme greed")]  # CNN 지수와 같은 구간


def crypto_sentiment():
    """크립토 공포·탐욕 지수의 세부 항목. 지수를 내는 alternative.me는 종합 점수만 공개하고 세부 점수는 주지 않는다. 그래서 그 지수가 밝힌 재료
    (변동성 25%, 시장 모멘텀·거래량 25%, 소셜 15%, 설문 15%(중단), 비트코인 점유율 10%, 검색량 10%) 가운데 무료로 받을 수 있는 것과, 선물·옵션·자금 지표를
    터미널이 직접 계산한다: 지표마다 지금 값이 지난 1년의 값들 가운데 어디쯤인지를 0~100으로 매긴다 (CNN 주식 지수가 세부 항목을 매기는 것과 같은 생각).
    공식 세부 점수가 아니라 터미널의 추정치이고, 소셜 반응과 검색량은 무료 자료가 없어 빠진다."""
    parts = []

    def add(name, note, fn):
        try: score = fn()
        except Exception as e:
            print(f"[regions] 크립토 심리 {name} 실패: {type(e).__name__}: {str(e)[:80]}")
            return
        if score is not None: parts.append({"name": name, "note": note, "score": score, "rating": next(label for top, label in FG_BANDS if score < top)})

    mean = lambda v: sum(v) / len(v)
    year = lambda series: series[-365:]
    btc = binance_daily("BTCUSDT")
    close, vol = [c for c, _ in btc], [v for _, v in btc]

    def momentum():
        m = [close[i] / mean(close[i - 124:i + 1]) - 1 for i in range(124, len(close))]
        return rank(m[-1], year(m))
    add("가격 모멘텀", "비트코인 가격이 125일 평균보다 얼마나 위에 있나 (지난 1년 가운데 지금 위치)", momentum)

    def volume():
        x = [mean(vol[i - 6:i + 1]) / mean(vol[i - 89:i + 1]) * (close[i] / close[i - 7] - 1) for i in range(89, len(close))]
        return rank(x[-1], year(x))
    add("거래량", "최근 7일 거래대금이 90일 평균의 몇 배인가에 그 7일의 등락을 곱한 것. 오르면서 거래가 터지면 탐욕, 내리면서 터지면 공포", volume)

    def volatility():
        r = [math.log(close[i] / close[i - 1]) for i in range(1, len(close))]
        sd = lambda v: (sum((x - mean(v)) ** 2 for x in v) / (len(v) - 1)) ** 0.5
        rv = [sd(r[i - 29:i + 1]) for i in range(29, len(r))]
        return rank(rv[-1], year(rv), invert=True)
    add("변동성", "비트코인의 최근 30일 실현 변동성. 지난 1년과 견줘 높을수록 공포", volatility)

    def crowding():
        alts = [[c for c, _ in binance_daily(sym)] for sym in ("ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT")]
        n = min(len(close), *(len(a) for a in alts))
        b, alts = close[-n:], [a[-n:] for a in alts]
        rel = [(b[i] / b[i - 30] - 1) - mean([a[i] / a[i - 30] - 1 for a in alts]) for i in range(30, n)]
        return rank(rel[-1], year(rel), invert=True)
    add("비트코인 쏠림", "최근 30일 비트코인 수익률에서 주요 알트(이더리움·솔라나·BNB·리플) 평균 수익률을 뺀 것. 비트코인만 강하면 알트에서 돈이 빠지는 것이라 공포 쪽 (공식 지수의 '점유율'에 해당)", crowding)

    def funding():
        f = [float(x["fundingRate"]) for x in get("https://fapi.binance.com/fapi/v1/fundingRate?symbol=BTCUSDT&limit=1000", timeout=15).json()]
        week = [mean(f[i - 20:i + 1]) for i in range(20, len(f))]  # 8시간마다 한 번이라 21번이 7일
        return rank(week[-1], week)
    add("선물 펀딩비", "비트코인 무기한 선물 펀딩비의 7일 평균. 지난 1년 가까이와 견줘 높을수록 롱 쏠림 = 탐욕", funding)

    def implied():
        now = int(time.time() * 1000)
        d = get(f"https://www.deribit.com/api/v2/public/get_volatility_index_data?currency=BTC&start_timestamp={now - 400 * 86400000}&end_timestamp={now}&resolution=1D", timeout=15).json()["result"]["data"]
        v = [x[4] for x in d]
        return rank(v[-1], year(v), invert=True)
    add("옵션 내재변동성", "데리비트 DVOL(옵션 가격에 담긴 예상 변동성). 지난 1년과 견줘 높을수록 공포", implied)

    def stable():
        pts = memo("llama_stables", 3600, lambda: [(datetime.fromtimestamp(int(x["date"]), timezone.utc).strftime("%Y%m%d"), float(x["totalCirculatingUSD"]["peggedUSD"])) for x in get("https://stablecoins.llama.fi/stablecoincharts/all", timeout=20).json()][-400:])
        v = [x for _, x in pts]
        g = [v[i] / v[i - 30] - 1 for i in range(30, len(v))]
        return rank(g[-1], year(g))
    add("스테이블코인 유입", "스테이블코인 총량의 30일 증가율. 지난 1년과 견줘 빠르게 늘수록 시장으로 돈이 들어오는 것이라 탐욕", stable)
    if not parts: raise RuntimeError("세부 항목을 계산하지 못함")
    return parts
