"""만기별 등가격 콜·풋 변동성."""
from options.maturity import years_remaining
from options.variance import interpolate_iv30

def _opt_iv30(expiries, spot, when):
    """30일 IV(%): 만기마다 현재가에 가장 가까운 행사가의 콜·풋 IV 평균을 분산(IV²×T)으로 30일에 맞춰 잇는다 (CBOE 가 주던 iv30 대신)"""
    pts = []
    for e in expiries:
        T = years_remaining(e["date"], when)
        calls, puts = {r[0]: r[6] for r in e["calls"]}, {r[0]: r[6] for r in e["puts"]}
        both = [k for k in calls if k in puts]
        if T < 2 / 365 or not both: continue
        k = min(both, key=lambda s: abs(s - spot))
        ivs = [v for v in (calls[k], puts[k]) if v and v > 0]
        if ivs: pts.append((T, sum(ivs) / len(ivs)))
    return interpolate_iv30(pts)
