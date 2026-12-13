"""랩 자료집 검색."""
import requests


def dataset_rows(q):
    rows = []
    try:
        res = requests.get("https://api.db.nomics.world/v22/search", params={"q": q, "limit": 8}, timeout=10)
        for doc in (res.json().get("results") or {}).get("docs") or []:
            rows.append({"dataset": f"{doc.get('provider_code')}/{doc.get('code')}", "name": doc.get("name") or "", "note": f"DBnomics 자료집 · 계열 {doc.get('nb_series')}개"})
    except Exception: pass
    return rows
