"""차트 시세 지연 판정."""
from markets.instruments import RE_KR_TICKER
from streaming.naver import N_INDEX

YAHOO_LIVE = {"NMS", "NGM", "NCM", "NYQ", "PCX", "ASE", "BTS", "PNK", "SNP", "DJI", "NIM", "CCY", "CCC"}  # Yahoo가 실시간으로 주는 곳: 미국 거래소, 미국 주요 지수, 환율, 크립토


def _yahoo_delay(meta, now):
    """Yahoo가 이 종목의 값을 몇 분 늦게 주는지(0 = 실시간)와 지금 장중인지. 장중이면 마지막 값의 시각으로 재고, 장이 닫혀 있으면 부류로 짐작한다 (선물 10분, 그 밖의 해외 거래소·지수 15분)."""
    kind, code, sym = meta.get("instrumentType"), meta.get("exchangeName"), str(meta.get("symbol") or "")
    periods = meta.get("currentTradingPeriod") or {}
    start, end = (periods.get("pre") or {}).get("start") or 0, (periods.get("post") or {}).get("end") or 0
    is_open = start <= now <= end
    if kind in ("CURRENCY", "CRYPTOCURRENCY") or code in YAHOO_LIVE: return 0, is_open
    if sym in N_INDEX or RE_KR_TICKER.match(sym): return 0, is_open  # 국내 종목과 지수는 화면이 네이버의 실시간 값을 같이 받는다
    lag = (now - (meta.get("regularMarketTime") or 0)) / 60
    if is_open and lag < 45: return (round(lag) if lag >= 4 else 0), True
    return (10 if kind == "FUTURE" or code in ("NYB", "CBT", "CME", "NYM", "CMX") else 15), is_open
