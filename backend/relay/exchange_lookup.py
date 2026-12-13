"""보조 시세의 거래소 후보 대조."""
import time

from relay.limits import GOOGLE_PAIRS


def find_exchanges(syms, exch, query):
    unknown = [s for s in syms if s not in exch]
    for i in range(0, len(unknown), GOOGLE_PAIRS // 2):  # 거래소를 모르는 종목: 나스닥·뉴욕 두 후보를 같이
        part = unknown[i:i + GOOGLE_PAIRS // 2]
        for sym, ex, _, _ in query([[s.replace("-", "."), e] for s in part for e in ("NASDAQ", "NYSE")]): exch[sym] = ex
        for s in part: exch.setdefault(s, "")  # 둘 다 아니면 빈칸 (다시 묻지 않는다)
        time.sleep(1)
    return unknown
