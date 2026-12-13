"""랩 DBnomics 시계열."""
import requests

from series_lab.observations import series
from series_lab.period import day_of

def src_dbn(code):
    """DBnomics: BIS·OECD·IMF·ECB·각국 통계청 자료 모음. 코드는 제공처/자료집/계열 (예: BIS/WS_CBPOL/M.KR)."""
    res = requests.get(f"https://api.db.nomics.world/v22/series/{code}", params={"observations": 1}, timeout=60)
    docs = ((res.json().get("series") or {}).get("docs") or []) if res.status_code == 200 else []
    if not docs: raise LookupError("DBnomics에 없는 코드")
    doc, days, values = docs[0], [], []
    for period, value in zip(doc.get("period") or [], doc.get("value") or []):
        if isinstance(value, (int, float)):
            days.append(day_of(period)); values.append(float(value))
    if not days: raise LookupError("DBnomics에 값이 없음")
    return series(f"dbn:{code}", doc.get("series_name") or code, days, values, str(doc.get("unit") or (doc.get("dimensions") or {}).get("UNIT_MEASURE") or ""))
