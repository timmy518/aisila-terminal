"""Tradytics 계약 행 구성."""
from options.providers.tradytics_contracts import contract_key
from options.values import _f, _i


def assemble_chain(code, roots, rows, pct):
    chain, spot, last = {}, None, ""
    for r in rows:
        key = contract_key(code, r)
        if not key or key[0] not in roots: continue
        iv = _f(r.get("iv"))
        chain[key] = [key[3], _f(r.get("bid")) or 0.0, _f(r.get("ask")) or 0.0, _f(r.get("last")) or 0.0, _i(r.get("volume")), _i(r.get("open_interest")),
                      iv / 100 if iv is not None and pct else iv, _f(r.get("delta")), _f(r.get("gamma")), _f(r.get("theta")), _f(r.get("vega"))]
        spot = spot or _f(r.get("underlying_price"))
        last = max(last, str(r.get("updated_at") or "")[:10])
    return chain, spot, last
