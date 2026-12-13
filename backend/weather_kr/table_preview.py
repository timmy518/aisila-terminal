"""기상청 자료실 표 미리보기."""
import re

def guess_table(text, limit=3000):
    """글 응답을 표로 짐작해 본다: 자료 줄은 쉼표(있으면)나 빈칸으로 나누고, 열 이름은 자료 바로 위의 '#' 줄 가운데 영문 이름이 가장 많은 줄"""
    lines = text.splitlines()
    data = [l for l in lines if l.strip() and not l.lstrip().startswith("#")]
    if not data: return None
    comma = sum(1 for l in data[:50] if l.count(",") >= 2) > len(data[:50]) / 2
    def cut(l):
        cells = [c.strip() for c in l.split(",")] if comma else l.split()
        while cells and cells[-1] in ("", "="): cells.pop()
        return cells
    rows = [cut(l) for l in data[:limit]]
    width = max(len(r) for r in rows)
    if width < 2: return None
    heads = []
    for l in lines:
        if l.lstrip().startswith("#"): heads.append(l)
        elif l.strip(): break
    best, score = [], 0
    for h in heads[-6:]:
        raw = h.lstrip().lstrip("#")
        cells = [c.strip(" -") for c in (raw.split(",") if raw.count(",") >= 2 else raw.split())]
        cells = [c for c in cells if c]
        s = sum(1 for c in cells if re.match(r"^[A-Za-z][\w.()\-/]*$", c))
        if s > score and s >= 2: best, score = cells, s
    return {"head": best, "rows": rows, "more": len(data) > limit, "lines": len(data)}
