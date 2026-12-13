"""MarketData 옵션 배열 해석."""
from options.contracts import _opt_parse_occ_symbol
from options.values import _f, _i

def _md_parse(body, roots):
    """MarketData.app 체인(칸마다 배열) → {계약 열쇠: 11칸(빈 값은 None)} · 기초자산 값 · 자료 시각"""
    syms = body.get("optionSymbol") or []

    def at(k, i):
        v = body.get(k)
        return v[i] if isinstance(v, list) and i < len(v) else None
    chain, spot, when = {}, None, None
    for i, osym in enumerate(syms):
        key = _opt_parse_occ_symbol(osym)
        if not key or key[0] not in roots: continue
        chain[key] = [key[3], _f(at("bid", i)) or 0.0, _f(at("ask", i)) or 0.0, _f(at("last", i)) or 0.0, _i(at("volume", i)), _i(at("openInterest", i)),
                      _f(at("iv", i)), _f(at("delta", i)), _f(at("gamma", i)), _f(at("theta", i)), _f(at("vega", i))]
        spot = spot or _f(at("underlyingPrice", i))
        u = _f(at("updated", i))
        if u and (when is None or u > when): when = u
    return {"chain": chain, "spot": spot, "when": when}
