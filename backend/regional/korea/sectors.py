"""국내 업종 상하위 비교."""
from regional.korea.naver import naver

def kr_sectors(ctx):
    groups = naver("stocks/industry?page=1&pageSize=100").get("groups") or []
    rows = sorted(({"name": g["name"], "vals": [float(g["changeRate"])], "tip": f"오름 {g.get('riseCount')} · 내림 {g.get('fallCount')} · 종목 {g.get('totalCount')}"} for g in groups if g.get("changeRate") not in (None, "")), key=lambda r: -r["vals"][0])
    if not rows: raise RuntimeError("네이버에서 받지 못함")
    return {"kind": "bars", "sub": f"네이버 업종 {len(rows)}개 중 위·아래 8개씩", "unit": "%", "cols": ["1일"], "rows": rows[:8] + rows[-8:] if len(rows) > 16 else rows}
