"""토스 호출 한도 보고."""
from broker.limits import DOC_LIMIT, SAFETY
from broker.quota import GROUPS, limit_of


def report_groups(now):
    groups = {}
    for name in sorted(set(DOC_LIMIT) | set(GROUPS)):
        g = GROUPS.get(name)
        if not g and name not in ("MARKET_DATA", "MARKET_DATA_CHART", "MARKET_INFO", "STOCK", "MARKET_INDICATOR", "AUTH"): continue
        groups[name] = {"doc": DOC_LIMIT.get(name), "seen": (g or {}).get("seen") or None, "use_per_sec": round(limit_of(name) * SAFETY, 2),
                        "calls": (g or {}).get("calls", 0), "hits429": (g or {}).get("hits429", 0),
                        "paused_sec": round(max(0.0, (g or {}).get("pause", 0) - now), 1), "last": (g or {}).get("last", "")}
    return groups
