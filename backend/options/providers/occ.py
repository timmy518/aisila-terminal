"""OCC 미결제약정."""
from options.providers.occ_rows import open_interest
from markets.http import SESSION
from options.quota import OPT_SRC
from options.values import OptSkip

def _opt_occ(code, roots):
    """OCC series-search — 만기·행사가별 콜·풋 미결제약정 (열쇠 없음, 탭으로 나뉜 글: 뿌리·빈칸·년·월·일·행사가 정수·소수·C/P·콜 OI·풋 OI·포지션 한도)"""
    OPT_SRC["occ"]["calls"] += 1
    res = SESSION.get("https://marketdata.theocc.com/series-search", params={"symbolType": "U", "symbol": code}, timeout=60)
    res.raise_for_status()
    out = open_interest(res.content, roots)
    if not out: raise OptSkip("그 종목 옵션 없음")
    return out
