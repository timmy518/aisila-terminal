"""랩 탭(통계 분석 도구)의 서버 쪽: 과거 자료를 불러와 같은 모양으로 내보낸다. market.py가 이 라우터를 끼워 넣어 /api/mkt/lab/... 이 된다.

자료 하나의 이름은 "소스:코드"다. 예) yahoo:^KS11, fred:GS10, dbn:BIS/WS_CBPOL/M.KR, wb:KR/NY.GDP.MKTP.KD.ZG
새 소스를 추가하려면 src_○○(code) 함수를 만들어 SOURCES에 넣는다. 함수는 series(...)가 만든 dict를 돌려주면 된다.
자주 쓰는 자료의 목록은 lab_catalog.json에 있고 요청마다 다시 읽으므로, 목록에 항목을 더하는 것은 서버를 다시 켜지 않아도 된다."""
import csv
import io
import json
import os
import re
import threading
import time
from datetime import date

import requests
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

router = APIRouter(prefix="/lab")
BASE = os.path.dirname(os.path.abspath(__file__))
BROWSER = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"}
EPOCH = date(1970, 1, 1)
RE_KEY = re.compile(r"^([a-z]{2,8}):([A-Za-z0-9^=.\-_/@&,% ]{1,120})$")
RE_FILE = re.compile(r"^lab[\w.-]*\.(js|css)$")


def day_of(text):
    """기간 표기를 1970-01-01부터의 날짜 수로. 2024-05-17, 2024-05, 2024-Q2, 2024-S1, 2024-W07, 2024 를 받는다 (기간의 첫날)."""
    text = str(text).strip()
    m = re.match(r"^(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?$", text)
    if m: return (date(int(m.group(1)), int(m.group(2) or 1), int(m.group(3) or 1)) - EPOCH).days
    m = re.match(r"^(\d{4})-?Q([1-4])$", text)
    if m: return (date(int(m.group(1)), int(m.group(2)) * 3 - 2, 1) - EPOCH).days
    m = re.match(r"^(\d{4})-?[SH]([12])$", text)
    if m: return (date(int(m.group(1)), int(m.group(2)) * 6 - 5, 1) - EPOCH).days
    m = re.match(r"^(\d{4})-?W(\d{2})$", text)
    if m: return (date.fromisocalendar(int(m.group(1)), min(int(m.group(2)), 52), 1) - EPOCH).days
    raise ValueError(f"날짜를 읽지 못함: {text}")


def series(key, name, days, values, unit="", extra=None):
    """소스 함수들이 돌려주는 공통 모양. t: 날짜 수(오름차순), v: 값(봉 자료면 종가). extra에 o·h·l·vol을 넣으면 봉으로 그릴 수 있다."""
    rows = sorted((d, i) for i, d in enumerate(days))
    order = [i for _, i in rows]
    t = [d for d, _ in rows]
    gaps = sorted(b - a for a, b in zip(t, t[1:]))
    gap = gaps[len(gaps) // 2] if gaps else 1
    out = {"key": key, "name": name or key, "unit": unit or "", "freq": "D" if gap <= 4 else "W" if gap <= 9 else "M" if gap <= 35 else "Q" if gap <= 100 else "A",
           "t": t, "v": [values[i] for i in order]}
    for field, column in (extra or {}).items(): out[field] = [column[i] for i in order]
    return out


def src_yahoo(code):
    """Yahoo 차트: 지수·종목·환율·원자재·크립토의 일봉 전체 기간 (시가·고가·저가·종가·거래량)."""
    res = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{requests.utils.quote(code, safe='^=.-')}",
                       params={"period1": -2208988800, "period2": int(time.time()), "interval": "1d"}, headers=BROWSER, timeout=40)
    body = res.json().get("chart") or {}
    if not body.get("result"): raise LookupError((body.get("error") or {}).get("description") or "Yahoo에 없는 코드")
    out = body["result"][0]
    meta, quote = out["meta"], out["indicators"]["quote"][0]
    rows = [(ts // 86400, o, h, l, c, vol) for ts, o, h, l, c, vol in zip(out.get("timestamp") or [], quote["open"], quote["high"], quote["low"], quote["close"], quote["volume"]) if c is not None]
    if not rows: raise LookupError("Yahoo에 값이 없음")
    rows = list({r[0]: r for r in rows}.values())  # 같은 날짜가 두 번 오면 뒤의 것
    return series(f"yahoo:{code}", meta.get("longName") or meta.get("shortName") or code, [r[0] for r in rows], [r[4] for r in rows], meta.get("currency") or "",
                  {"o": [r[1] if r[1] is not None else r[4] for r in rows], "h": [r[2] if r[2] is not None else r[4] for r in rows],
                   "l": [r[3] if r[3] is not None else r[4] for r in rows], "vol": [r[5] or 0 for r in rows]})


def src_fred(code):
    """FRED(미국 세인트루이스 연준): 미국과 각국의 금리·물가·환율·지수. 꾸미지 않은 User-Agent로 불러야 바로 응답한다."""
    res = requests.get("https://fred.stlouisfed.org/graph/fredgraph.csv", params={"id": code}, timeout=40)
    rows = list(csv.reader(io.StringIO(res.text)))
    if res.status_code != 200 or len(rows) < 2 or len(rows[0]) < 2 or not re.match(r"^\d{4}-\d{2}-\d{2}$", rows[1][0]): raise LookupError("FRED에 없는 코드")
    days, values = [], []
    for row in rows[1:]:
        try: days.append(day_of(row[0])); values.append(float(row[1]))
        except (ValueError, IndexError):
            if len(days) > len(values): days.pop()  # 값이 비어 있는 날('.')
    if not days: raise LookupError("FRED에 값이 없음")
    return series(f"fred:{code}", code, days, values)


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


def src_wb(code):
    """World Bank: 국가별 연간 지표. 코드는 국가/지표 (예: KR/NY.GDP.MKTP.KD.ZG)."""
    country, _, indicator = code.partition("/")
    res = requests.get(f"https://api.worldbank.org/v2/country/{country}/indicator/{indicator}", params={"format": "json", "per_page": 20000}, timeout=60)
    body = res.json() if res.status_code == 200 else []
    rows = [r for r in (body[1] if isinstance(body, list) and len(body) > 1 and body[1] else []) if r.get("value") is not None]
    if not rows: raise LookupError("World Bank에 없는 코드")
    return series(f"wb:{code}", f"{rows[0]['country']['value']} · {rows[0]['indicator']['value']}", [day_of(r["date"]) for r in rows], [float(r["value"]) for r in rows])


FIN_KO = {"TotalRevenue": "매출", "GrossProfit": "매출총이익", "OperatingIncome": "영업이익", "NetIncome": "순이익", "DilutedEPS": "희석 주당순이익", "EBITDA": "EBITDA", "OperatingCashFlow": "영업현금흐름",
          "FreeCashFlow": "잉여현금흐름", "CapitalExpenditure": "설비투자", "TotalAssets": "총자산", "TotalLiabilitiesNetMinorityInterest": "총부채", "StockholdersEquity": "자기자본",
          "CashAndCashEquivalents": "현금성자산", "LongTermDebt": "장기부채", "ResearchAndDevelopment": "연구개발비"}


def src_fin(code):
    """기업 재무 (Yahoo 재무 시계열): 코드는 종목/항목 (예: AAPL/quarterlyTotalRevenue, 005930.KS/annualNetIncome). 분기는 최근 5개, 연은 4개까지만 준다 (Yahoo의 한계, 2026-10-11)."""
    sym, _, item = code.partition("/")
    if not sym or not item: raise LookupError("기업 재무 코드는 종목/항목 꼴입니다 (예: AAPL/quarterlyTotalRevenue)")
    res = requests.get(f"https://query2.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/{requests.utils.quote(sym, safe='.-')}",
                       params={"type": item, "period1": 493590046, "period2": int(time.time()) + 86400}, headers=BROWSER, timeout=30)
    body = (res.json().get("timeseries") or {}) if res.status_code == 200 else {}
    rows = [r for r in (body.get("result") or []) if isinstance(r.get(item), list)]
    points = [(p["asOfDate"], p["reportedValue"]["raw"]) for r in rows for p in r[item] if isinstance(p, dict) and p.get("asOfDate") and isinstance((p.get("reportedValue") or {}).get("raw"), (int, float))]
    if not points: raise LookupError("Yahoo에 그 종목의 재무 항목이 없음")
    per = "분기" if item.startswith("quarterly") else "연" if item.startswith("annual") else ""
    base = item.replace("quarterly", "", 1).replace("annual", "", 1) if per else item
    return series(f"fin:{code}", f"{sym} {FIN_KO.get(base, base)}" + (f" ({per})" if per else ""), [day_of(d) for d, _ in points], [float(v) for _, v in points],
                  str(((rows[0].get("meta") or {}).get("currency")) or "") if rows else "")


# 소스 이름 -> (불러오는 함수, 다시 받기까지의 시간(초)). 여기에 한 줄을 더하면 소스가 늘어난다
SOURCES = {"yahoo": (src_yahoo, 1800), "fred": (src_fred, 6 * 3600), "dbn": (src_dbn, 12 * 3600), "wb": (src_wb, 24 * 3600), "fin": (src_fin, 6 * 3600)}
CACHE, LOCKS, GUARD = {}, {}, threading.Lock()  # key -> (받은 시각, 자료)


def load_series(key):
    m = RE_KEY.match(key or "")
    if not m or m.group(1) not in SOURCES: raise HTTPException(status_code=400, detail=f"자료 이름은 '소스:코드' 꼴이어야 합니다 (소스: {', '.join(SOURCES)})")
    loader, ttl = SOURCES[m.group(1)]
    with GUARD: lock = LOCKS.setdefault(key, threading.Lock())
    with lock:  # 같은 자료를 동시에 두 번 받지 않는다
        hit = CACHE.get(key)
        if hit and time.time() - hit[0] < ttl: return hit[1]
        try: data = loader(m.group(2))
        except LookupError as e: raise HTTPException(status_code=404, detail=str(e))
        except Exception as e:
            if hit: return hit[1]  # 새로 받지 못하면 전에 받아 둔 것이라도
            raise HTTPException(status_code=502, detail=f"자료를 받지 못했습니다 ({type(e).__name__})")
        CACHE[key] = (time.time(), data)
        for old in sorted(CACHE, key=lambda k: CACHE[k][0])[:-120]: del CACHE[old]  # 많이 쌓이면 오래된 것부터 버린다
        return data


def catalog():
    with open(os.path.join(BASE, "lab_catalog.json"), "r", encoding="utf-8") as f: return json.load(f)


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
    if not RE_FILE.match(name): raise HTTPException(status_code=404)
    path = os.path.join(BASE, name)
    if not os.path.exists(path): raise HTTPException(status_code=404)
    with open(path, "rb") as f: body = f.read()
    return Response(body, media_type="text/css; charset=utf-8" if name.endswith(".css") else "application/javascript; charset=utf-8", headers={"Cache-Control": "no-cache"})
