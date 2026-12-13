"""교통정보 좌표와 영역 중심."""
import re

def _num(v):
    try: return float(v)
    except (TypeError, ValueError): return None


def lonlat(x, y):
    """좌표 두 칸 → (경도, 위도). 칸이 뒤바뀌어 오는 것(VSL)을 바로잡는다. 대한민국 밖이면 None"""
    a, b = _num(x), _num(y)
    if a is None or b is None: return None
    if 33 <= a <= 39 and 124 <= b <= 132: a, b = b, a
    return (round(a, 5), round(b, 5)) if 124 <= a <= 132 and 33 <= b <= 39 else None


RE_NUM = re.compile(r"-?\d+(?:\.\d+)?")


def where(text):
    """위치 글('X Y', 'X Y,X Y,…', 'POLYGON((X Y, …))', 'LINESTRING(…)') → 가운데 점 (경도, 위도)"""
    nums = [float(v) for v in RE_NUM.findall(str(text or ""))]
    pts = [lonlat(nums[i], nums[i + 1]) for i in range(0, len(nums) - 1, 2)]
    pts = [p for p in pts if p]
    if not pts: return None
    return round(sum(p[0] for p in pts) / len(pts), 5), round(sum(p[1] for p in pts) / len(pts), 5)
