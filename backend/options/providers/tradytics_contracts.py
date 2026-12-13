"""Tradytics 계약 식별."""
from options.contracts import _opt_key, _opt_parse_occ_symbol
from options.values import _f


def contract_key(code, r):
    key = _opt_parse_occ_symbol(r.get("contract"))
    if not key:  # 계약 코드가 없거나 다른 꼴이면 만기·종류·행사가로
        try:
            y, mo, d = str(r.get("expiry") or "")[:10].split("-")
            side, strike = str(r.get("type") or "")[:1].upper(), _f(r.get("strike"))
            if side in ("C", "P") and strike and len(y) == 4: key = _opt_key(code, y[2:], mo.zfill(2), d.zfill(2), side, strike)
        except ValueError: key = None
    return key
