"""바이낸스 일별 가격·거래량."""
from regional.http import get

def binance_daily(sym, limit=500):
    """바이낸스 현물 일봉: [(종가, 거래대금)…] 오래된 것부터. 아직 끝나지 않은 오늘 봉은 뺀다"""
    rows = get(f"https://api.binance.com/api/v3/klines?symbol={sym}&interval=1d&limit={limit}", timeout=15).json()
    return [(float(r[4]), float(r[7])) for r in rows[:-1]]
