"""OCC 미결제약정."""
from markets.http import SESSION
from options.contracts import _opt_key
from options.quota import OPT_SRC
from options.values import OptSkip

def _opt_occ(code, roots):
    """OCC series-search — 만기·행사가별 콜·풋 미결제약정 (열쇠 없음, 탭으로 나뉜 글: 뿌리·빈칸·년·월·일·행사가 정수·소수·C/P·콜 OI·풋 OI·포지션 한도)"""
    OPT_SRC["occ"]["calls"] += 1
    res = SESSION.get("https://marketdata.theocc.com/series-search", params={"symbolType": "U", "symbol": code}, timeout=60)
    res.raise_for_status()
    out = {}
    for line in res.content.decode("utf-8", "replace").splitlines():
        p = [x.strip() for x in line.split("\t")]
        if len(p) < 10 or p[0] not in roots or not all(x.isdigit() for x in p[2:7]): continue
        strike = int(p[5]) + int(p[6]) / 10 ** len(p[6])
        for side, i in (("C", 8), ("P", 9)):
            if side in p[7] and p[i].replace(",", "").isdigit(): out[_opt_key(p[0], p[2][2:], p[3].zfill(2), p[4].zfill(2), side, strike)] = int(p[i].replace(",", ""))
    if not out: raise OptSkip("그 종목 옵션 없음")
    return out
