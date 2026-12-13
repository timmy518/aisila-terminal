"""알파카 호가와 거래일 결합."""
from options.contracts import _opt_parse_occ_symbol
from options.values import _f, _i


def assemble_chain(snaps, roots, oi, session):
    chain, days, day = {}, set(), session.isoformat()
    for osym, snap in snaps.items():
        key = _opt_parse_occ_symbol(osym)
        if not key or key[0] not in roots or not isinstance(snap, dict): continue
        q, t, bar, g = (snap.get(k) or {} for k in ("latestQuote", "latestTrade", "dailyBar", "greeks"))
        o = oi.get(osym)
        if o and o[1]: days.add(o[1])
        chain[key] = [key[3], _f(q.get("bp")) or 0.0, _f(q.get("ap")) or 0.0, _f(t.get("p")) or 0.0, (_i(bar.get("v")) or 0) if str(bar.get("t") or "")[:10] == day else 0,
                      o[0] if o else None, _f(snap.get("impliedVolatility")), _f(g.get("delta")), _f(g.get("gamma")), _f(g.get("theta")), _f(g.get("vega"))]
    return chain, days
