"""미결제약정 전용 옵션 체인."""
import time

from options.sessions import _md_session


def with_interest_fallback(base, used, occ, tried):
    partial = []
    if base is None:
        if not occ: raise RuntimeError("옵션 자료를 주는 곳이 없음: " + " · ".join(t["src"] + " " + t["why"] for t in tried))
        base, used, partial = {"chain": {k: [k[3], 0.0, 0.0, 0.0, 0, v, None, None, None, None, None] for k, v in occ.items()}, "spot": None, "when": time.time(), "session": None, "live": False,
                               "next": min(time.time() + 3600, _md_session()[1]), "note": "OCC 미결제약정만 — 호가·거래량·IV·그릭스 없음"}, "occ", ["호가", "거래량", "IV", "그릭스"]
    return base, used, partial
