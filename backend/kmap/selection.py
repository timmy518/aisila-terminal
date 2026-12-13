"""지도 구성 종목과 대표 업종."""
from kmap.membership_cache import CONS
from kmap.sector_source import SECT
from kmap.values import INDEXES

def _basis(idx, real, stocks):
    """화면 설명 줄·점검용: 지금 지도 명단이 실제 구성 종목인지(출처·기준일·운용사 명단 수·그린 수) 시가총액 근사인지(까닭)"""
    err = "게시본은 운용사 웹 수집을 끄고 시가총액 순으로 근사합니다"
    if real: return {"kind": "real", "src": real.get("src") or "", "date": real.get("date") or "", "listed": len(real["codes"]), "n": len(stocks), "error": err}
    return {"kind": "approx", "why": err or ("구성 종목 받는 중" if idx in CONS["busy"] else "구성 종목을 아직 받지 못함")}


def pick(idx, real=None):
    """지수 명단: 실제 구성 종목(real — cons_of 결과)이 있으면 그 종목들, 없으면 그 시장 보통주를 시가총액 순으로 앞에서 N개(근사).
    종목마다 대표 업종(대분류·중분류)과 후보들. 시가총액을 모르는 종목은 칸 크기를 정할 수 없어 뺀다."""
    mkt, n, _, _ = INDEXES[idx]
    data = SECT["data"]
    secs, members, extra = data["sectors"], data["members"], data.get("extra_caps") or {}
    names = data["universe"].get(mkt) or {}
    if real:  # 다른 시장 종목은 뺀다(Yahoo 꼬리 .KS·.KQ 와 실시간 줄이 시장으로 갈린다). 이름은 토스 종목 목록 → 토스 섹터 → 운용사 순
        other = {sym for m, u in data["universe"].items() if m != mkt for sym in u}
        names = {sym: names.get(sym) or (members.get(sym) or {}).get("name") or nm for sym, nm in real["codes"].items() if sym not in other}
    caps = {sym: (members.get(sym) or {}).get("cap") or extra.get(sym) or 0.0 for sym in names}
    chosen = sorted((sym for sym in names if caps[sym] > 0), key=lambda s: -caps[s])[:None if real else n]  # 실제 명단은 자르지 않는다(분할 신설 종목 등으로 잠시 N 을 넘을 수 있다)
    out = []
    for sym in chosen:
        m = members.get(sym) or {"d0": [], "d1": []}
        d1 = [sid for sid in m["d1"] if sid in secs]
        d0 = [sid for sid in m["d0"] if sid in secs]
        cands = sorted(([secs.get(secs[sid]["parent"], {}).get("name") or "기타", secs[sid]["name"], secs[sid]["n"], round(secs[sid]["cap"])] for sid in d1), key=lambda c: -c[3])
        if cands: sector, ind = cands[0][0], cands[0][1]
        elif d0:
            top = max(d0, key=lambda sid: secs[sid]["cap"])
            sector = ind = secs[top]["name"]
        else: sector = ind = "기타"
        out.append({"sym": sym, "name": names.get(sym) or m.get("name") or sym, "cap": caps[sym], "sector": sector, "ind": ind, "cands": cands[:6]})
    return out
