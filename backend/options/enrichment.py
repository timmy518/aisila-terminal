"""옵션 누락값 보완과 30일 변동성 보간."""
import math
from datetime import datetime

from options.ny_time import _ny_ts
from options.pricing import _bs_greeks, _bs_iv
from options.sessions import NY_CLOSE

OPT_YEAR = 365 * 86400


def _opt_fill(chain, occ, spot, when):
    """빈 칸만 채운다(바탕 출처 값은 그대로): 미결제약정 → OCC · IV 와 감마가 함께 빔 → 호가 중간값으로 IV, 그 IV 로 그릭스 · IV 만 있음 → 그릭스.
    MarketData 는 IV 를 못 구한 깊은 내가격·외가격에도 델타 ±1·감마 0 을 채워 보낸다 — 감마가 있으면 비운 것이 아니라 못 구한 것으로 보고 두다"""
    n, years = {"oi": 0, "iv": 0, "greeks": 0}, {}
    for key, r in chain.items():
        if r[5] is None and occ and key in occ:
            r[5] = occ[key]
            n["oi"] += 1
        if r[8] is not None or not spot: continue
        if key[1] not in years: years[key[1]] = (_ny_ts(datetime.strptime(key[1], "%Y-%m-%d").date(), NY_CLOSE) - when) / OPT_YEAR  # 만기마다 한 번
        T = years[key[1]]
        if T <= 0: continue
        if r[6] is None and r[1] > 0 and r[2] > 0:
            r[6] = _bs_iv(key[2], spot, key[3], T, (r[1] + r[2]) / 2)
            if r[6]: n["iv"] += 1
        if r[6]:
            g = _bs_greeks(key[2], spot, key[3], T, r[6])
            r[7], r[8], r[9], r[10] = (r[7] if r[7] is not None else g[0]), g[1], (r[9] if r[9] is not None else g[2]), (r[10] if r[10] is not None else g[3])
            n["greeks"] += 1
    return n


def _opt_iv30(expiries, spot, when):
    """30일 IV(%): 만기마다 현재가에 가장 가까운 행사가의 콜·풋 IV 평균을 분산(IV²×T)으로 30일에 맞춰 잇는다 (CBOE 가 주던 iv30 대신)"""
    pts = []
    for e in expiries:
        T = (_ny_ts(datetime.strptime(e["date"], "%Y-%m-%d").date(), NY_CLOSE) - when) / OPT_YEAR
        calls, puts = {r[0]: r[6] for r in e["calls"]}, {r[0]: r[6] for r in e["puts"]}
        both = [k for k in calls if k in puts]
        if T < 2 / 365 or not both: continue
        k = min(both, key=lambda s: abs(s - spot))
        ivs = [v for v in (calls[k], puts[k]) if v and v > 0]
        if ivs: pts.append((T, sum(ivs) / len(ivs)))
    if not pts: return None
    want, lower, upper = 30 / 365, [p for p in pts if p[0] <= 30 / 365], [p for p in pts if p[0] >= 30 / 365]
    if lower and upper:
        (t1, v1), (t2, v2) = max(lower), min(upper)
        if t2 <= t1: return round(v1 * 100, 2)
        w = v1 * v1 * t1 + (v2 * v2 * t2 - v1 * v1 * t1) * (want - t1) / (t2 - t1)
        return round(math.sqrt(max(w, 0) / want) * 100, 2)
    return round(min(pts, key=lambda p: abs(p[0] - want))[1] * 100, 2)
