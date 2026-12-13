"""국내 지도 네이버 현재가."""
import re
import time
from datetime import datetime

from kmap.clock import KST
from kmap.transport import HTTP, NAVER_RT
from kmap.values import _num

RE_NAVER_AT = re.compile(r"(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)")


def _naver_ms(text):
    """네이버 localTradedAt('2026-11-06T15:30:00+09:00' 꼴, 서울 시각) → ms (못 읽으면 0)"""
    m = RE_NAVER_AT.match(str(text or ""))
    if not m: return 0
    y, mo, d, h, mi, s = map(int, m.groups())
    return int(datetime(y, mo, d, h, mi, s, tzinfo=KST).timestamp() * 1000)


def naver_quotes(codes):
    """{종목: (가격, 1D 등락률 %, 거래일 'YYYY-MM-DD', 전일 종가(= 가격 − 전일 대비 금액, 모르면 None), 마지막 체결 시각 ms)} — 50종목씩, 사이 0.3초.
    전일 종가는 반올림된 등락률로 거꾸로 세지 않고 전일 대비 금액으로 정확히 센다 (11-06 — 등락률로 세면 받을 때마다 1D 끝자리가 흔들렸다, 검토 지적)"""
    out = {}
    for i in range(0, len(codes), 50):
        res = HTTP.get(NAVER_RT + ",".join(codes[i:i + 50]), headers={"Referer": "https://m.stock.naver.com/"}, timeout=8)
        res.raise_for_status()
        for row in res.json().get("datas") or []:
            code, price = str(row.get("itemCode") or ""), _num(row.get("closePriceRaw"))
            if not code or not price: continue
            at = str(row.get("localTradedAt") or "")
            try: change = float(row.get("compareToPreviousClosePriceRaw"))
            except (TypeError, ValueError): change = None
            out[code] = (price, _num(row.get("fluctuationsRatioRaw")), at[:10], price - change if change is not None and price - change > 0 else None, _naver_ms(at))
        if i + 50 < len(codes): time.sleep(0.3)
    return out
