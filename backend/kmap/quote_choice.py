"""국내 종목별 기준가와 실시간 시세 선택."""
from kmap.clock import _ms_day
from kmap.state import TOSS_LAST


def choose_quote(symbol, q, today, live, receiving, ws, rest_ok):
    price, d1, day, prev_x, naver_ms = (tuple(q) + (None, None, "", None, 0)[len(q):])[:5]  # (옛 보관 값은 3칸)
    # 오늘 기준 전일 종가 (11-06): 네이버 마지막 거래일이 오늘이면 가격 − 전일 대비 금액(없으면 가격÷(1+1D)), 오늘 거래가 아직 없으면(장 전) 그 가격이 곧 전일 종가
    if price and day == today: prev = prev_x or (price / (1 + d1 / 100) if d1 is not None and d1 > -100 else None)
    else: prev = price or None
    tl, t, ref = TOSS_LAST.get(symbol), naver_ms or 0, day
    # 토스 값은 지금 살아 있을 때만 쓴다 (11-06 검토: 토스가 멈추거나 받는 화면이 없으면 그날 마지막 토스 값으로 굳었다) —
    # 장 시간 · 지도 줄을 받는 화면 있음 · 그 종목이 실시간 연결로 받는 중이거나 현재가 조회가 방금 성공 · 오늘 체결 · 네이버 마지막 체결보다 새것
    if tl and prev and live and receiving and (symbol in ws or rest_ok) and _ms_day(tl[1]) == today and tl[1] >= (naver_ms or 0):
        price, t = tl[0], tl[1]
    if live and price and prev:  # 장중(평일 08~20시)엔 모든 칸을 오늘 기준으로 — 장 전 08~09시에 오늘 체결이 없는 칸은 0.00% (어제 등락과 섞이지 않게, 검토 지적)
        d1, ref = (price / prev - 1) * 100, today
    return price, prev, d1, ref, t
