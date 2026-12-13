"""옵션 체인 조합."""
from options.expirations import active_expirations
from options.interest_only import with_interest_fallback
from options.interest import fetch_interest
from options.selection import choose_chain
from options.symbols import contract_roots
import time
from datetime import datetime, timezone

from options.catalog import OPT_FIELDS, OPT_NAMES
from options.enrichment import _opt_fill, _opt_iv30
from options.providers.spot import _opt_spot
from options.quota import OPT_SRC

def load_stock_options(sym):
    """옵션 체인 전체 (출처 넷을 차례대로 · 빈 칸은 서로 채움 — 맨 위 설명). 지표 계산은 화면이 한다"""
    code, roots = contract_roots(sym)
    tried, base, used = choose_chain(sym, code, roots)
    occ = fetch_interest(sym, code, roots, base, tried)
    base, used, partial = with_interest_fallback(base, used, occ, tried)
    spot = base["spot"] or _opt_spot(sym, code)
    if not spot: raise RuntimeError("기초자산 값을 받지 못함 (" + OPT_NAMES[used] + ")")
    when = base["when"] or time.time()
    fill = _opt_fill(base["chain"], occ, spot, when) if used != "occ" else {"oi": 0, "iv": 0, "greeks": 0}
    exps = active_expirations(base["chain"], used)
    OPT_SRC[used].update(ok=time.time(), last=sym + " " + str(len(base["chain"])) + "계약")
    if OPT_SRC[used]["pause"] <= time.time(): OPT_SRC[used]["error"] = ""  # 크레딧 과다로 쉬기로 한 글은 남긴다
    session = base["session"].isoformat() if base["session"] else ""
    return {"sym": sym, "spot": spot, "asof": datetime.fromtimestamp(when, timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), "iv30": None if partial else _opt_iv30(exps, spot, when), "iv30Change": None,
            "fields": OPT_FIELDS, "expiries": exps, "source": OPT_NAMES[used], "session": session, "live": bool(base["live"]), "next": round(base["next"]),
            "note": base["note"], "fill": fill, "partial": partial, "tried": tried}
