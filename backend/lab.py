"""랩 탭(통계 분석 도구)의 서버 쪽: 과거 자료를 불러와 같은 모양으로 내보낸다. market.py가 이 라우터를 끼워 넣어 /api/mkt/lab/... 이 된다.

자료 하나의 이름은 "소스:코드"다. 예) yahoo:^KS11, fred:GS10, dbn:BIS/WS_CBPOL/M.KR, wb:KR/NY.GDP.MKTP.KD.ZG
새 소스를 추가하려면 src_○○(code) 함수를 만들어 SOURCES에 넣는다. 함수는 series(...)가 만든 dict를 돌려주면 된다.
자주 쓰는 자료의 목록은 lab_catalog.json에 있고 요청마다 다시 읽으므로, 목록에 항목을 더하는 것은 서버를 다시 켜지 않아도 된다."""
from ui.static import asset_response
import re

import requests
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from series_lab.request import BROWSER
from series_lab.providers import SOURCES
from series_lab.catalog import catalog
from series_lab.cache import load_series

router = APIRouter(prefix="/lab")

@router.get("/series")
def get_series(key: str):
    data = load_series(key.strip())
    names = {i["key"]: i for g in catalog().get("groups", []) for i in g.get("items", [])}
    hit = names.get(data["key"])
    return {**data, "name": hit["name"], "unit": hit.get("unit") or data["unit"]} if hit else data  # 목록에 있는 자료는 목록의 한글 이름으로


@router.get("/catalog")
def get_catalog():
    return {**catalog(), "sources": list(SOURCES)}


@router.get("/search")
def search(q: str = ""):
    """이름으로 자료 찾기: Yahoo(종목·지수·환율·선물)와 DBnomics(자료집). FRED는 열쇠 없이 검색할 수 없어 코드를 직접 넣는다."""
    q = q.strip()[:60]
    if len(q) < 2: return {"rows": []}
    rows = []
    try:
        res = requests.get("https://query2.finance.yahoo.com/v1/finance/search", params={"q": q, "quotesCount": 12, "newsCount": 0}, headers=BROWSER, timeout=10)
        for item in res.json().get("quotes") or []:
            if item.get("symbol"): rows.append({"key": f"yahoo:{item['symbol']}", "name": item.get("longname") or item.get("shortname") or item["symbol"],
                                                "note": " · ".join(x for x in (item.get("quoteType"), item.get("exchDisp")) if x)})
    except Exception: pass
    try:
        res = requests.get("https://api.db.nomics.world/v22/search", params={"q": q, "limit": 8}, timeout=10)
        for doc in (res.json().get("results") or {}).get("docs") or []:
            rows.append({"dataset": f"{doc.get('provider_code')}/{doc.get('code')}", "name": doc.get("name") or "", "note": f"DBnomics 자료집 · 계열 {doc.get('nb_series')}개"})
    except Exception: pass
    return {"rows": rows}


@router.get("/dataset")
def dataset(code: str, q: str = ""):
    """DBnomics 자료집 안의 계열 목록 (검색에서 자료집을 고른 뒤 계열을 고를 때)."""
    if not re.match(r"^[\w.@-]+/[\w.@-]+$", code): raise HTTPException(status_code=400, detail="자료집 코드는 제공처/자료집 꼴입니다")
    res = requests.get(f"https://api.db.nomics.world/v22/series/{code}", params={"q": q.strip()[:60], "limit": 40, "observations": 0}, timeout=30)
    docs = ((res.json().get("series") or {}).get("docs") or []) if res.status_code == 200 else []
    return {"rows": [{"key": f"dbn:{code}/{d.get('series_code')}", "name": d.get("series_name") or d.get("series_code"), "note": d.get("@frequency") or ""} for d in docs]}


@router.get("/file/{name}")
def lab_file(name: str):
    """랩 화면의 스크립트·스타일 파일. 요청마다 읽으므로 저장하면 바로 반영된다."""
    return asset_response(name)
