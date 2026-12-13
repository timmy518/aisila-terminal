"""번역 복합 수 합산."""

def merge(items, plain_tail=None):
    """이어 쓴 큰 단위(2조 5천억 · 3兆2000億)를 하나로. plain_tail: 큰 단위 뒤에 단위 없이 이어 쓴 수도 더한다 — 값은 사이에 허용하는 글자 수
    (한국어 '9만 4,600' · '88만 4751' 은 1, 중·일 '2万5000' 은 0: '3億 2025年' 을 더하지 않게)"""
    out, prev = [], None
    for v, scaled, a, b in items:
        if prev and prev[1] and 0 <= a - prev[3] <= 1 and v < prev[4] and (scaled or (plain_tail is not None and v < prev[5] and a - prev[3] <= plain_tail)):
            prev = (prev[0] + v, True, prev[2], b, v, prev[5])
            out[-1] = prev; continue
        prev = (v, scaled, a, b, v, _unit_of(v) if scaled else 0)
        out.append(prev)
    return [(p[0], p[1]) for p in out]


def _unit_of(v):
    """큰 단위 값의 단위 (9만 → 1e4 · 2조 → 1e12 · 5천억 → 1e8): 뒤에 이어 쓴 단위 없는 수는 이보다 작아야 더한다"""
    for u in (1e12, 1e8, 1e4, 1e3):
        if v >= u: return u
    return 0
