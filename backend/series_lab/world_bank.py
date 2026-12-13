"""랩 세계은행 지표."""
import requests

from series_lab.observations import series
from series_lab.period import day_of

def src_wb(code):
    """World Bank: 국가별 연간 지표. 코드는 국가/지표 (예: KR/NY.GDP.MKTP.KD.ZG)."""
    country, _, indicator = code.partition("/")
    res = requests.get(f"https://api.worldbank.org/v2/country/{country}/indicator/{indicator}", params={"format": "json", "per_page": 20000}, timeout=60)
    body = res.json() if res.status_code == 200 else []
    rows = [r for r in (body[1] if isinstance(body, list) and len(body) > 1 and body[1] else []) if r.get("value") is not None]
    if not rows: raise LookupError("World Bank에 없는 코드")
    return series(f"wb:{code}", f"{rows[0]['country']['value']} · {rows[0]['indicator']['value']}", [day_of(r["date"]) for r in rows], [float(r["value"]) for r in rows])
