"""정부 구성원의 표시 대상과 위치."""


def append_terms(rows, land, best, since, role, shift):
    for iso, b in best.items():
        c = land.get(iso)
        if not c or not (b.get("ko") or b.get("en")) or b["start"][:10] < (since.get(iso) or "9999")[:10]: continue
        rows.append([round(c[4] + shift, 3), c[5], b.get("ko") or b["en"], role, c[2], iso, b.get("en") or "", b.get("img") or "", b["p"].rsplit("/", 1)[1]])
