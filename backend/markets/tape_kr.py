"""국내 체결 테이프 조회."""
import time
from datetime import datetime, timedelta, timezone

from markets.cache import Cache
from markets.http import SESSION
from markets.tape_symbols import TAPE_STOCKS_KR

def load_tape_kr():
    """국내 체결 테이프의 기준값 (토스는 부르지 않는다 — 네이버 실시간 시세 한 번에 40종목): 지금 가격 · 전일 종가(= 현재가 − 전일 대비, 부호 있음) ·
    오늘 국내 장이 열렸나(마지막 체결이 서울 날짜로 오늘인 종목이 있나 — 휴장일이면 화면이 국내 대신 크립토를 띄운다)"""
    codes = {sym[:6]: sym for sym in TAPE_STOCKS_KR}
    res = SESSION.get("https://polling.finance.naver.com/api/realtime/domestic/stock/" + ",".join(codes), headers={"Referer": "https://m.stock.naver.com/"}, timeout=8)
    res.raise_for_status()
    today, rows, opened = (datetime.now(timezone.utc) + timedelta(hours=9)).strftime("%Y-%m-%d"), [], False
    for d in res.json().get("datas") or []:
        sym = codes.get(d.get("itemCode"))
        try: price, change = float(d.get("closePriceRaw") or 0), float(d.get("compareToPreviousClosePriceRaw") or 0)
        except (TypeError, ValueError): continue
        if not sym or not price: continue
        rows.append({"sym": sym, "price": price, "prev": price - change})
        if str(d.get("localTradedAt") or "").startswith(today): opened = True
    if not rows: raise RuntimeError("네이버 국내 시세 응답 종목 없음")
    return {"source": "naver", "rows": rows, "open_today": opened, "ts": time.time()}  # ts: 이 값(open_today 포함)을 셈한 시각 — 받기에 실패하면 캐시가 옛 값을 그대로 주므로 언제 것인지 알 수 있게


TAPE_KR = Cache("국내체결기준", load_tape_kr, 30)  # 국내 테이프의 전일 종가·오늘 장 열림 (네이버 한 번에 40종목, 30초)
