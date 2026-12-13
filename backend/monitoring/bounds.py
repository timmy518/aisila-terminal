"""지도 화면 범위 읽기."""

def bbox(q):
    try: return [float(q[k]) for k in ("w", "s", "e", "n")]
    except (KeyError, ValueError): return None
