"""차트 봉 조회 API."""
import re
import time
from urllib.parse import quote

from fastapi import APIRouter, HTTPException

from markets.http import SESSION
from streaming.aggregate import four_hour_bars
from streaming.delay import _yahoo_delay
from streaming.ohlc import candle_rows

router = APIRouter()

# 실시간 차트(차트 탭·리서치 탭)의 지난 봉. 화면이 이 봉들 뒤에 실시간 틱을 이어 붙인다
CANDLE_TF = {"1": ("1m", "5d"), "5": ("5m", "1mo"), "15": ("15m", "1mo"), "60": ("60m", "6mo"), "240": ("60m", "1y"), "D": ("1d", "5y"), "W": ("1wk", "max")}
CANDLES = {}


@router.get("/candles")
def get_candles(sym: str, tf: str = "D"):
    """Yahoo의 봉 자료. tf: 1·5·15·60·240(분), D(일), W(주). 4시간봉은 1시간봉 넷을 묶어 만든다. 장전·장후 거래도 넣는다."""
    sym = sym.strip().upper()[:24]
    if tf not in CANDLE_TF or not re.match(r"^[A-Z0-9^=.\-]{1,24}$", sym): raise HTTPException(status_code=400, detail="종목이나 주기를 읽을 수 없습니다")
    key, now = (sym, tf), time.time()
    hit = CANDLES.get(key)
    if hit and now - hit[0] < (120 if tf in ("D", "W") else 20): return hit[1]
    interval, rng = CANDLE_TF[tf]
    res = SESSION.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(sym)}", params={"range": rng, "interval": interval, "includePrePost": "true"}, timeout=20)
    found = (res.json().get("chart") or {}).get("result") or [] if res.status_code == 200 else []
    if not found: raise HTTPException(status_code=404, detail="Yahoo에 없는 종목입니다")
    r = found[0]
    rows = candle_rows(r)
    if not rows and tf not in ("D", "W"): return get_candles(sym, "D")  # 분·시간봉이 없는 종목(거래가 뜸한 옵션, 펀드 등)은 일봉을 준다. 화면은 돌아온 tf를 보고 안다
    if not rows: raise HTTPException(status_code=404, detail="Yahoo에 봉 자료가 없는 종목입니다")
    if tf == "240":
        rows = four_hour_bars(rows)
    meta = r["meta"]
    delay, is_open = _yahoo_delay(meta, now)
    out = {"sym": sym, "tf": tf, "rows": rows, "name": " ".join(str(meta.get("shortName") or meta.get("longName") or sym).split()), "gmtoffset": meta.get("gmtoffset") or 0, "prev": meta.get("chartPreviousClose") or meta.get("previousClose"),
           "price": meta.get("regularMarketPrice"), "currency": meta.get("currency") or "", "exchange": meta.get("fullExchangeName") or meta.get("exchangeName") or ""}
    out.update({"type": meta.get("instrumentType") or "", "delay": delay, "open": is_open})  # delay: 몇 분 늦은 값인지 (화면이 이름 옆에 '지연'이라고 적는다)
    CANDLES[key] = (now, out)
    if len(CANDLES) > 200:
        for old in sorted(CANDLES, key=lambda k: CANDLES[k][0])[:60]: del CANDLES[old]
    return out
