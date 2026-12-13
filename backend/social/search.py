"""소셜 묶음·출처·검색어 필터."""
from markets.search_terms import search_terms
from translation.cache import _tr_cache


def select_posts(items, grp, plat, q, limit):
    grps = {g for g in grp.split(",") if g}
    words = search_terms(q, 10)
    ko = _tr_cache() if words else {}

    def keep(i):
        if grps and i["grp"] not in grps: return False
        if plat and i.get("plat") != plat: return False
        return not words or any(w in (i["title"] + " " + ko.get(i["title"], "") + " " + i["src"]).lower() for w in words)

    matched = [i for i in items if keep(i)]
    picked = matched[:max(1, min(limit, 1000))]
    return matched, picked
