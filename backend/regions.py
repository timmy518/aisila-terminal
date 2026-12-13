"""매크로 탭의 지역별 화면: 한국·일본·중국·유럽·크립토. (미국 화면은 market.py의 /macro 그대로다)

화면(terminal.html의 regionPanel)은 여기서 주는 '칸' 목록을 그대로 그린다. 칸의 종류(kind)와 자료:
  cards  지표 카드        items: [{name, value, note, dir, spark, tip}]
  rows   이름·값·변화 줄   rows: [{name, value, chg, cls, note, spark}]
  perf   수익률 표        cols + rows: [{name, sym, vals}]
  bars   막대 줄          cols + rows: [{name, vals}], unit ('%'면 등락률)
  curve  금리 곡선        points: [{name, now, month}], asof
  gauge  공포·탐욕        groups: [{name, source, score, rating, prev, week, month, parts, why}]
칸마다 출처가 달라 따로 받고, 한 칸이 실패해도 나머지는 나온다 (실패한 칸은 kind가 error, 이유는 error에).

전부 무료 출처다. 열쇠가 필요한 것은 한국은행 ECOS 하나뿐 (data/settings.json의 ecos_key).
어디에도 무료 자료가 없어 넣지 못한 것: 미국 밖의 금리 전망(회의별 확률), 공식 공포·탐욕 지수(미국 주식·크립토뿐),
한국·유럽·홍콩의 변동성 지수(VKOSPI는 KRX가 로그인을 요구, VSTOXX·VHSI는 Yahoo에 없음), 닛케이 VI(닛케이가 자료의 재배포를 금한다고 적어 둠).
변동성 지수가 없는 곳은 지수의 최근 20일 실현 변동성을 대신 보여 준다.
"""
import csv
import io
import json
import math
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup
from fastapi import APIRouter, HTTPException

import secret_vault

router = APIRouter(prefix="/region")
HTTP = requests.Session()
HTTP.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36", "Accept": "application/json, text/csv, text/plain, */*"})
KST = timezone(timedelta(hours=9))


def M():
    """market.py의 것(Cache, yahoo_spark, fred_series, settings, FEARGREED)을 쓴다. market.py가 이 파일을 끝에서 불러오므로 여기서는 쓸 때 가져온다"""
    import market
    return market


def get(url, timeout=12, **kw):
    res = HTTP.get(url, timeout=timeout, **kw)
    res.raise_for_status()
    return res


MEMO = {}  # 이름 -> (받은 때, 값). 화면은 5분마다 다시 받지만, 하루에 한 번 바뀌는 자료나 요청 한도가 빡빡한 출처는 여기서 더 오래 붙잡아 둔다


def memo(key, ttl, fn):
    hit = MEMO.get(key)
    if hit and time.time() - hit[0] < ttl: return hit[1]
    try: value = fn()
    except Exception:
        if hit: return hit[1]  # 새로 받지 못하면 전에 받은 것을 쓴다
        raise
    MEMO[key] = (time.time(), value)
    return value


# ---------------------------------------------------------------- 공통: 숫자 글, Yahoo 일별 종가로 만드는 줄들

sign = lambda v, digits=2, unit="": ("+" if v > 0 else "") + f"{v:,.{digits}f}{unit}"
cls = lambda v: "up" if v > 0 else "down" if v < 0 else "flat"
usd = lambda v: f"{v / 1e12:,.2f}조 달러" if abs(v) >= 1e12 else f"{v / 1e8:,.0f}억 달러"


def period(text):
    """자료의 기준 시점을 짧게: 202608·2026-08 → 26년 8월, 2026Q2·2026-Q2 → 26년 2분기, 20261008·2026-10-08 → 10/8, 2026-W40 → 40주"""
    day = re.fullmatch(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", str(text or ""))
    if day: return f"{int(day[2])}/{int(day[3])}"
    t = str(text or "").replace("-", "").replace("/", "")
    if re.fullmatch(r"\d{4}Q\d", t): return f"{t[2:4]}년 {t[5]}분기"
    if re.fullmatch(r"\d{4}W\d{1,2}", t): return f"{t[2:4]}년 {int(t[5:])}주"
    if re.fullmatch(r"\d{8}", t): return f"{int(t[4:6])}/{int(t[6:8])}"
    if re.fullmatch(r"\d{6}", t): return f"{t[2:4]}년 {int(t[4:6])}월"
    return str(text or "")


thin = lambda points, step: points[::-step][::-1]  # 촘촘한 자료를 성기게 (마지막 값은 남긴다)


def card(name, points, fmt, tip="", spark=True, prev=True):
    """지표 카드 하나. points: [(시점, 값)…] 오래된 것부터. fmt: 값을 글로 바꾸는 함수. prev=False면 '이전 값'을 적지 않는다 (날마다 나오는 자료)"""
    if not points: return None
    (when, value), prev = points[-1], points[-2][1] if prev and len(points) > 1 else None
    note = period(when) + (f" · 이전 {fmt(prev)}" if prev is not None else "")
    return {"name": name, "value": fmt(value), "note": note, "dir": 0 if prev is None else (value > prev) - (value < prev), "tip": tip,
            "spark": [round(v, 4) for _, v in points[-36:]] if spark and len(points) > 2 else None}


def closes(symbols, rng="1y"):
    """Yahoo 일별 종가: {종목: [(시각, 종가)…]}"""
    from markets.spark import yahoo_spark
    raw = yahoo_spark(list(dict.fromkeys(symbols)), rng, "1d")
    return {s: [(t, c) for t, c in zip((raw.get(s) or {}).get("timestamp") or [], (raw.get(s) or {}).get("close") or []) if c is not None] for s in symbols}


def realized_vol(series, days=20):
    """최근 days일 일간 수익률의 표준편차를 연율로 (%). 변동성 지수가 없는 시장에서 대신 쓴다"""
    c = [x for _, x in series][-(days + 1):]
    if len(c) < days + 1: return None
    r = [math.log(c[i] / c[i - 1]) for i in range(1, len(c))]
    mean = sum(r) / len(r)
    return (sum((x - mean) ** 2 for x in r) / (len(r) - 1)) ** 0.5 * 252 ** 0.5 * 100


def market_panel(px, pairs, vol_of=None, sub="Yahoo · 전일 종가 기준"):
    """지수·환율 줄: 현재 값, 전일 대비, 60일 흐름. vol_of: (종목, 이름)을 주면 그 지수의 실현 변동성 줄을 더한다"""
    rows = []
    for sym, name, digits in pairs:
        c = [x for _, x in px.get(sym, [])]
        if not c: continue
        if len(c) < 2:  # Yahoo가 지난 값 없이 마지막 값만 주는 종목 (일부 지수)
            rows.append({"name": name, "value": f"{c[-1]:,.{digits}f}", "chg": "", "cls": "flat", "note": sym + " · 지난 값이 없어 변화는 표시하지 못한다", "spark": None})
            continue
        d1 = (c[-1] / c[-2] - 1) * 100
        rows.append({"name": name, "value": f"{c[-1]:,.{digits}f}", "chg": sign(d1, 2, "%"), "cls": cls(d1), "note": sym, "spark": [round(x, 4) for x in c[-60:]]})
    if vol_of:
        s = px.get(vol_of[0], [])
        vols = [v for v in (realized_vol(s[:len(s) - back]) for back in range(59, -1, -1)) if v is not None]
        if vols: rows.append({"name": f"{vol_of[1]} 실현 변동성(20일)", "value": f"{vols[-1]:.1f}%", "chg": sign(vols[-1] - vols[-2], 1, "%p") if len(vols) > 1 else "", "cls": "flat",
                              "note": "최근 20거래일 일간 수익률의 표준편차를 연율로 바꾼 값. 이 시장은 무료로 받을 수 있는 변동성 지수가 없어 대신 보여 준다", "spark": [round(v, 2) for v in vols]})
    if not rows: raise RuntimeError("시세를 받지 못함")
    return {"kind": "rows", "sub": sub, "rows": rows}


def perf_panel(px, pairs):
    """수익률 표: 1일·1주·1달·연초 이후"""
    this_year, rows = datetime.now(timezone.utc).year, []
    for sym, name in pairs:
        s = px.get(sym, [])
        if len(s) < 25: continue
        c = [x for _, x in s]
        chg = lambda base: round((c[-1] / base - 1) * 100, 2)
        before = [x for t, x in s if datetime.fromtimestamp(t, timezone.utc).year < this_year]  # 작년 마지막 종가가 연초 이후의 기준
        rows.append({"name": name, "sym": sym, "vals": [chg(c[-2]), chg(c[-6]), chg(c[-22]), chg(before[-1]) if before else None]})
    if not rows: raise RuntimeError("시세를 받지 못함")
    return {"kind": "perf", "sub": "Yahoo", "cols": ["1일", "1주", "1달", "연초 이후"], "rows": rows}


def sector_panel(px, pairs, sub):
    """업종 ETF의 등락률: 1일·5일·20일. 막대는 1일"""
    rows = []
    for sym, name in pairs:
        c = [x for _, x in px.get(sym, [])]
        if len(c) < 22: continue
        rows.append({"name": name, "sym": sym, "vals": [round((c[-1] / c[-n] - 1) * 100, 2) for n in (2, 6, 21)]})
    if not rows: raise RuntimeError("시세를 받지 못함")
    return {"kind": "bars", "sub": sub, "unit": "%", "cols": ["1일", "5일", "20일"], "rows": sorted(rows, key=lambda r: -r["vals"][0])}


def rate_row(name, series, note="변화는 한 달 전(22거래일 전) 대비"):
    """금리 줄: 현재 값, 한 달 전 대비 변화(%p), 흐름. series: [(날짜, 값)…]"""
    v = [x for _, x in series]
    if not v: return None
    back = v[-23] if len(v) > 22 else v[0]
    return {"name": name, "value": f"{v[-1]:.2f}%", "chg": sign(v[-1] - back, 2, "%p"), "cls": "flat", "note": note, "spark": [round(x, 3) for x in v[-120:]]}


def spread_row(name, a, b, note):
    """금리차 줄: 같은 날짜끼리 뺀 값의 흐름"""
    other = dict(b)
    diff = [(d, v - other[d]) for d, v in a if d in other]
    if not diff: return None
    v = [x for _, x in diff]
    back = v[-23] if len(v) > 22 else v[0]
    return {"name": name, "value": sign(v[-1], 2, "%p"), "chg": sign(v[-1] - back, 2, "%p"), "cls": "flat", "note": note + " · 변화는 한 달 전 대비", "spark": [round(x, 3) for x in v[-120:]]}


def curve_panel(points, asof, sub):
    """금리 곡선: points는 [(만기 이름, 그 만기의 일별 값들)…]. 현재와 한 달 전(22거래일 전)"""
    out = [{"name": name, "now": s[-1][1], "month": (s[-23] if len(s) > 22 else s[0])[1]} for name, s in points if s]
    if len(out) < 3: raise RuntimeError("금리 자료 부족")
    return {"kind": "curve", "sub": sub, "asof": asof, "points": out}


# ---------------------------------------------------------------- 한국: 한국은행 ECOS(열쇠) + 네이버 + Yahoo

def ecos(service, rest="", rows=1000):
    """한국은행 경제통계 Open API. 주소에 열쇠가 들어가므로, 실패했을 때 원래 오류 글(주소가 들어 있다)은 버리고 종류만 남긴다"""
    key = secret_vault.get_secret("ecos_key")
    if not key: raise RuntimeError("ECOS 열쇠가 없습니다 (암호화 볼트의 ecos_key)")
    try: body = HTTP.get(f"https://ecos.bok.or.kr/api/{service}/{key}/json/kr/1/{rows}" + (f"/{rest}" if rest else ""), timeout=15).json()
    except Exception as e: raise RuntimeError(f"ECOS 연결 실패 ({type(e).__name__})") from None
    first = next(iter(body.values()), None) if isinstance(body, dict) else None
    if not isinstance(first, dict) or "row" not in first: raise RuntimeError("ECOS: " + str((first or {}).get("MESSAGE") or "자료 없음")[:90])
    return first["row"]


def ecos_series(stat, cycle, item, start, end):
    out = []
    for r in ecos("StatisticSearch", f"{stat}/{cycle}/{start}/{end}/{item}"):
        try: out.append((r["TIME"], float(r["DATA_VALUE"])))
        except (TypeError, ValueError): pass
    return out


KR_RATES = [("010190000", "1년"), ("010195000", "2년"), ("010200000", "3년"), ("010200001", "5년"), ("010210000", "10년"), ("010220000", "20년"), ("010230000", "30년"),
            ("010101000", "콜"), ("010502000", "CD"), ("010300000", "AA-"), ("010320000", "BBB-")]  # ECOS 817Y002 '시장금리(일별)'의 항목 번호


def kr_rates():
    """국고채·콜·CD·회사채 금리 일별 (최근 300일쯤) + 기준금리"""
    def load():
        today = datetime.now(KST)
        start, end = (today - timedelta(days=300)).strftime("%Y%m%d"), today.strftime("%Y%m%d")
        with ThreadPoolExecutor(max_workers=4) as pool:
            series = list(pool.map(lambda c: ecos_series("817Y002", "D", c[0], start, end), KR_RATES))
        out = {name: s for (_, name), s in zip(KR_RATES, series)}
        out["기준"] = ecos_series("722Y001", "D", "0101000", start, end)
        return out
    return memo("kr_rates", 3600, load)


def kr_curve(ctx):
    r = kr_rates()
    return curve_panel([(name, r[name]) for name in ("1년", "2년", "3년", "5년", "10년", "20년", "30년")], period(r["10년"][-1][0]), "국고채 · 한국은행 ECOS")


def kr_rate_rows(ctx):
    r = kr_rates()
    rows = [rate_row("한국은행 기준금리", r["기준"]), rate_row("콜금리 (1일)", r["콜"]), rate_row("CD (91일)", r["CD"]), rate_row("국고채 3년", r["3년"]), rate_row("국고채 10년", r["10년"]),
            rate_row("회사채 3년 AA-", r["AA-"]), spread_row("장단기 금리차 (10년−3년)", r["10년"], r["3년"], "국고채 10년에서 3년을 뺀 값. 0 아래면 장단기 역전"),
            spread_row("신용 스프레드 (AA-−국고 3년)", r["AA-"], r["3년"], "회사채 AA- 3년에서 국고채 3년을 뺀 값. 벌어지면 기업 자금 사정이 나빠진다는 신호"),
            spread_row("하이일드 스프레드 (BBB-−AA-)", r["BBB-"], r["AA-"], "회사채 BBB-에서 AA-를 뺀 값")]
    return {"kind": "rows", "sub": f"한국은행 ECOS · {period(r['3년'][-1][0])} 기준", "rows": [x for x in rows if x]}


def yoy(points):
    """월별 지수·금액 → 전년 같은 달 대비 증감률(%)"""
    by = dict(points)
    out = []
    for when, v in points:
        base = by.get(str(int(when[:4]) - 1) + when[4:])
        if base: out.append((when, (v / base - 1) * 100))
    return out


def kr_cards(ctx):
    """경제지표: ECOS '100대 통계지표'(한 번에 최신 값만 준다)에서 고른 것 + 물가·수출의 전년 같은 달 대비(월별 자료로 계산)"""
    stats = memo("kr_keystats", 3600, lambda: {r["KEYSTAT_NAME"]: r for r in ecos("KeyStatisticList", rows=200)})
    start, end = (datetime.now(KST) - timedelta(days=1150)).strftime("%Y%m"), datetime.now(KST).strftime("%Y%m")
    cpi = memo("kr_cpi", 3600, lambda: yoy(ecos_series("901Y009", "M", "0", start, end)))
    exports = memo("kr_exports", 3600, lambda: yoy(ecos_series("901Y118", "M", "T002", start, end)))
    pct1, pct2 = (lambda v: f"{v:.1f}%"), (lambda v: f"{v:.2f}%")

    def stat(key, name, fmt, tip=""):
        r = stats.get(key)
        try: return {"name": name, "value": fmt(float(r["DATA_VALUE"])), "note": period(r["CYCLE"]), "dir": 0, "tip": tip or key, "spark": None}
        except (TypeError, ValueError, KeyError): return None

    items = [stat("한국은행 기준금리", "기준금리", pct2), card("소비자물가 상승률", cpi, pct1, "소비자물가지수 총지수의 전년 같은 달 대비"), stat("실업률", "실업률", pct1), stat("고용률", "고용률", pct1),
             stat("경제성장률(실질, 계절조정 전기대비)", "경제성장률", lambda v: sign(v, 1, "%"), "실질 GDP, 계절조정, 전기 대비"), card("수출 증가율", exports, lambda v: sign(v, 1, "%"), "통관 수출금액의 전년 같은 달 대비"),
             stat("경상수지", "경상수지", lambda v: f"{v / 100:,.1f}억 달러"), stat("외환보유액", "외환보유액", lambda v: f"{v / 1e5:,.0f}억 달러"), stat("M2(광의통화, 평잔)", "통화량 M2", lambda v: f"{v / 1000:,.0f}조 원"),
             stat("가계신용", "가계신용", lambda v: f"{v / 1000:,.0f}조 원"), stat("가계대출연체율", "가계대출 연체율", pct2), stat("소비자심리지수", "소비자심리지수", lambda v: f"{v:.1f}", "100보다 높으면 낙관"),
             stat("경제심리지수", "경제심리지수", lambda v: f"{v:.1f}"), stat("선행지수순환변동치", "선행지수 순환변동치", lambda v: f"{v:.1f}", "100보다 높으면 앞으로의 경기를 좋게 본다는 뜻"),
             stat("투자자예탁금", "투자자 예탁금", lambda v: f"{v:.1f}조 원", "증시 대기 자금")]
    return {"kind": "cards", "sub": "한국은행 ECOS · 최근 발표치", "items": [x for x in items if x]}


def naver(path):
    return get("https://m.stock.naver.com/api/" + path, headers={"Referer": "https://m.stock.naver.com/"}).json()


def kr_flow(ctx):
    """오른·내린 종목 수와 투자자별 순매수 (네이버)"""
    rows, day = [], ""
    for code, name in (("KOSPI", "코스피"), ("KOSDAQ", "코스닥")):
        d = naver(f"index/{code}/integration")
        ud, deal = d.get("upDownStockInfo") or {}, d.get("dealTrendInfo") or {}
        count = lambda field: int(str(ud.get(field) or 0).replace(",", ""))
        up, down = count("riseCount"), count("fallCount")
        rows.append({"name": f"{name} 오른 · 내린 종목", "value": f"{up:,} · {down:,}", "chg": f"보합 {ud.get('steadyCount', '–')}", "cls": cls(up - down),
                     "note": f"상한가 {ud.get('upperCount', '–')} · 하한가 {ud.get('lowerCount', '–')}", "spark": None})
        day = str(deal.get("bizdate") or day)
        for field, who in (("foreignValue", "외국인"), ("institutionalValue", "기관"), ("personalValue", "개인")):
            try: v = float(str(deal.get(field)).replace(",", "").replace("+", ""))
            except ValueError: continue
            rows.append({"name": f"{name} {who} 순매수", "value": sign(v, 0, "억 원"), "chg": "", "cls": cls(v), "note": f"{period(day)} 기준 (장중에는 잠정치)", "spark": None})
        prog = d.get("programTrendInfo") or {}
        try:
            amount = lambda field: float(str(prog.get(field)).replace(",", "").replace("+", ""))
            rows.append({"name": f"{name} 프로그램 순매수", "value": sign(amount("indexTotalReal"), 0, "억 원"), "chg": "", "cls": cls(amount("indexTotalReal")),
                         "note": f"차익 {sign(amount('indexDifferenceReal'), 0)}억 원 · 비차익 {sign(amount('indexBiDifferenceReal'), 0)}억 원", "spark": None})
        except (TypeError, ValueError): pass
    if not rows: raise RuntimeError("네이버에서 받지 못함")
    return {"kind": "rows", "sub": f"네이버 · {period(day)}", "rows": rows}


def kr_sectors(ctx):
    groups = naver("stocks/industry?page=1&pageSize=100").get("groups") or []
    rows = sorted(({"name": g["name"], "vals": [float(g["changeRate"])], "tip": f"오름 {g.get('riseCount')} · 내림 {g.get('fallCount')} · 종목 {g.get('totalCount')}"} for g in groups if g.get("changeRate") not in (None, "")), key=lambda r: -r["vals"][0])
    if not rows: raise RuntimeError("네이버에서 받지 못함")
    return {"kind": "bars", "sub": f"네이버 업종 {len(rows)}개 중 위·아래 8개씩", "unit": "%", "cols": ["1일"], "rows": rows[:8] + rows[-8:] if len(rows) > 16 else rows}


# ---- 한국의 실시간 값 (네이버). 지수·환율·종목은 장중에 몇 초마다 바뀐다. 금리(ECOS)는 하루에 한 번, 경제지표는 달마다라 실시간이 없다

def naver_rt(kind, codes):
    """네이버의 국내 실시간 시세 (kind: index 또는 stock): {코드: 줄}. 서버의 실시간 통로(market.py의 _naver_once)가 쓰는 것과 같은 곳"""
    d = get(f"https://polling.finance.naver.com/api/realtime/domestic/{kind}/{','.join(codes)}", timeout=6, headers={"Referer": "https://m.stock.naver.com/"}).json()
    return {r.get("itemCode"): r for r in d.get("datas") or []}


def naver_fx():
    """원/달러: 하나은행 고시 환율 (네이버). 은행 영업시간에는 수십 초마다 새 회차가 나온다"""
    r = get("https://m.stock.naver.com/front-api/marketIndex/productDetail?category=exchange&reutersCode=FX_USDKRW", timeout=6, headers={"Referer": "https://m.stock.naver.com/"}).json()["result"]
    falling = str((r.get("fluctuationsType") or {}).get("name") or "").upper() in ("FALLING", "LOWER_LIMIT")
    return {"price": float(str(r["closePrice"]).replace(",", "")), "ratio": abs(float(str(r.get("fluctuationsRatio") or 0).replace(",", ""))) * (-1 if falling else 1), "at": str(r.get("localTradedAt") or "")[11:19]}


def rt_row(name, r, digits=2, spark=None):
    price, ratio = float(r["closePriceRaw"]), float(r["fluctuationsRatioRaw"])
    note = f"시가 {r.get('openPrice')} · 고가 {r.get('highPrice')} · 저가 {r.get('lowPrice')} · 거래대금 {r.get('accumulatedTradingValue')} · {str(r.get('localTradedAt') or '')[11:19]} 기준 (네이버)"
    return {"name": name, "value": f"{price:,.{digits}f}", "chg": sign(ratio, 2, "%"), "cls": cls(ratio), "note": note, "spark": spark}


KR_RT_INDEX = [("KOSPI", "코스피", "^KS11"), ("KOSDAQ", "코스닥", "^KQ11"), ("KPI200", "코스피 200", None), ("FUT", "코스피 200 선물", None)]  # (네이버 코드, 이름, 60일 흐름을 그릴 Yahoo 종목)


def kr_market(ctx):
    """시장 줄을 네이버 실시간 값으로: 코스피·코스닥·코스피 200·코스피 200 선물·원/달러. 60일 흐름과 실현 변동성은 Yahoo 일별 종가에서. 네이버가 안 되면 Yahoo 전일 종가로 대신한다"""
    px = ctx["px"]
    try:
        idx = memo("kr_rt_index", 2, lambda: naver_rt("index", [code for code, *_ in KR_RT_INDEX]))
        if "KOSPI" not in idx: raise RuntimeError("지수 없음")
    except Exception as e:
        print(f"[regions] 한국 실시간 지수 실패: {type(e).__name__}: {str(e)[:80]}")
        return market_panel(px, KR_IDX, ("^KS11", "코스피"))
    spark = lambda sym: [round(c, 4) for _, c in px.get(sym, [])][-60:] or None
    rows = [rt_row(name, idx[code], 2, spark(sym) if sym else None) for code, name, sym in KR_RT_INDEX if code in idx]
    try:
        fx = memo("kr_fx", 15, naver_fx)
        rows.append({"name": "원/달러", "value": f"{fx['price']:,.1f}", "chg": sign(fx["ratio"], 2, "%"), "cls": cls(fx["ratio"]), "note": f"하나은행 고시 환율 · {fx['at']} 기준 (네이버)", "spark": spark("KRW=X")})
    except Exception as e: print(f"[regions] 한국 환율 실패: {type(e).__name__}: {str(e)[:80]}")
    try: rows += market_panel(px, [], ("^KS11", "코스피"))["rows"]  # 실현 변동성 줄
    except Exception: pass
    is_open = any(r.get("marketStatus") == "OPEN" for r in idx.values())
    at = max(str(r.get("localTradedAt") or "")[11:19] for r in idx.values())
    return {"kind": "rows", "sub": f"네이버 실시간 · {'장중' if is_open else '장 마감'} {at}", "rows": rows, "live": is_open}


def kr_perf(ctx):
    """자산 성적의 1일 칸을 네이버 실시간 등락률로 바꾼다 (나머지 칸은 Yahoo 일별 종가)"""
    panel = perf_panel(ctx["px"], KR_PERF)
    try:
        idx = memo("kr_rt_index", 2, lambda: naver_rt("index", [code for code, *_ in KR_RT_INDEX]))
        stocks = memo("kr_rt_stock", 2, lambda: naver_rt("stock", [sym[:6] for sym, _ in KR_PERF if re.fullmatch(r"\d{6}\.K[SQ]", sym)]))
        live = {"^KS11": idx.get("KOSPI"), "^KQ11": idx.get("KOSDAQ")}
        for row in panel["rows"]:
            r = live.get(row["sym"]) or stocks.get(row["sym"][:6])
            if r: row["vals"][0] = round(float(r["fluctuationsRatioRaw"]), 2)
            elif row["sym"] == "KRW=X": row["vals"][0] = round(memo("kr_fx", 15, naver_fx)["ratio"], 2)
        panel["sub"] = "1일은 네이버 실시간 · 나머지는 Yahoo 일별 종가"
    except Exception as e: print(f"[regions] 한국 실시간 종목 실패: {type(e).__name__}: {str(e)[:80]}")
    return panel


def kr_live(ctx):
    """한국 화면에서 실시간으로 바뀌는 칸만 다시 만든다: 시장·자산 성적(네이버 실시간, 2초 붙잡음), 수급·시장 폭과 업종 등락(15초 붙잡음)"""
    panels = {}
    for pid, fn in (("market", kr_market), ("perf", kr_perf), ("flow", lambda c: memo("kr_flow_live", 15, lambda: kr_flow(c))), ("sectors", lambda c: memo("kr_sectors_live", 15, lambda: kr_sectors(c)))):
        try: panels[pid] = fn(ctx)
        except Exception as e: print(f"[regions] 한국 실시간 {pid} 실패: {type(e).__name__}: {str(e)[:80]}")
    return {"open": bool((panels.get("market") or {}).get("live")), "ts": time.time(), "panels": panels}


# ---- 일본·중국·유럽의 장중 값. 지수·종목은 구글 파이낸스의 일괄 조회(서버가 미국 지수 실시간에 이미 쓰는 곳, market.py의 _g_quotes), 환율은 서버의 Yahoo 시세(10초 갱신).
# 구글이 시장마다 얼마나 늦게 주는지는 일정하지 않다. 그래서 값마다 그 값의 시각을 같이 받아, 장중인데 2분 넘게 묵은 값이면 이름 옆에 '지연 n분'을 붙인다
# (실시간이라고 써 놓고 늦은 값을 보여 주지 않으려고). 이스트머니의 시세 창구(push2)는 몇 번 부르면 502로 막아서 쓰지 않는다 (2026-10-10 확인)

# 게시용에서 웹 자동 수집 중지
# G_URL = "https://www.google.com/finance/_/GoogleFinanceUi/data/batchexecute?rpcids=xh8wxf&hl=en"
# 시장별 거래 시간: (현지 시각이 UTC보다 몇 시간 빠른가, [(여는 분, 닫는 분)…]). 점심 휴장이 있는 곳은 둘로 나눈다. 유럽은 서머타임이 있어 시차를 그때그때 셈한다
SESSIONS = {"jp": (9, [(540, 690), (750, 930)]), "cn": (8, [(570, 690), (780, 900)]), "hk": (8, [(570, 720), (780, 970)]), "eu": (None, [(540, 1055)]), "uk": (None, [(480, 995)])}


def eu_summer(now):
    """유럽 서머타임인가: 3월 마지막 일요일 01:00 UTC부터 10월 마지막 일요일 01:00 UTC까지"""
    def last_sunday(month):
        d = datetime(now.year, month, 31, 1, tzinfo=timezone.utc)
        return d - timedelta(days=(d.weekday() + 1) % 7)
    return last_sunday(3) <= now < last_sunday(10)


def local_time(market, at=None):
    """그 시장의 현지 시각 (at: 유닉스 초. 없으면 지금)"""
    now = datetime.fromtimestamp(at, timezone.utc) if at else datetime.now(timezone.utc)
    offset = SESSIONS[market][0]
    if offset is None: offset = (2 if eu_summer(now) else 1) - (1 if market == "uk" else 0)
    return now + timedelta(hours=offset)


def in_session(market):
    """지금 그 시장의 정규 거래 시간인가 (휴일은 모른다). fx: 외환은 월요일 아침부터 토요일 아침까지 쉬지 않는다"""
    if market == "fx":
        utc = datetime.now(timezone.utc)
        return not (utc.weekday() == 5 or (utc.weekday() == 6 and utc.hour < 21) or (utc.weekday() == 4 and utc.hour >= 21))
    t = local_time(market)
    return t.weekday() < 5 and any(a <= t.hour * 60 + t.minute < b for a, b in SESSIONS[market][1])


def g_quotes(pairs):
    # 게시용에서 웹 자동 수집 중지
    # """구글 파이낸스 일괄 조회: {(종목, 거래소): {price 현재가, pct 등락률(%), at 그 값의 시각(유닉스 초), name}}. 없는 종목은 빠진다"""
    # form = {"f.req": json.dumps([[["xh8wxf", json.dumps([[[None, list(pair)] for pair in pairs], 1]), None, "generic"]]])}
    # res = HTTP.post(G_URL, data=form, timeout=6)
    # res.raise_for_status()
    # body = json.loads(next(line for line in res.text.splitlines() if line.startswith("[[")))[0][2]
    # out = {}
    # for entry in (json.loads(body)[0] if body else []):
    #     item = entry[0] if entry and isinstance(entry[0], list) else entry
    #     if not item or len(item) < 12 or not item[1] or not item[5] or not isinstance(item[5][0], (int, float)): continue
    #     at = ((item[17] if len(item) > 17 else None) or item[11] or [0])[0]  # 17: 그 가격의 시각 (11은 마지막으로 고쳐진 때)
    #     out[tuple(item[1][:2])] = {"price": item[5][0], "pct": item[5][2] if len(item[5]) > 2 and isinstance(item[5][2], (int, float)) else None, "at": at or 0, "name": str(item[2] or "")}
    # return out
    return {}


# 지역별: rows (출처의 이름표, 이름, 소수 자리, 시장, 60일 흐름을 그릴 Yahoo 종목) · static (장중 값의 출처가 없어 Yahoo 일별 종가로 두는 줄) · vol (실현 변동성을 셈할 지수)
# · perf (자산 성적의 Yahoo 종목 → 출처의 이름표) · sectors (업종 ETF의 Yahoo 종목 → 출처의 이름표). 이름표가 (종목, 거래소)면 구글, 글이면 서버의 Yahoo 시세(환율)
G_LIVE = {
    "jp": {"rows": [(("NI225", "INDEXNIKKEI"), "닛케이 225", 2, "jp", "^N225"), (("TOPIX", "INDEXTOPIX"), "TOPIX", 2, "jp", "1306.T"), ("JPY=X", "엔/달러", 2, "fx", "JPY=X")], "static": [], "vol": ("^N225", "닛케이 225"),
           "perf": {"^N225": ("NI225", "INDEXNIKKEI"), "1306.T": ("1306", "TYO"), "JPY=X": "JPY=X", "7203.T": ("7203", "TYO"), "6758.T": ("6758", "TYO"), "8306.T": ("8306", "TYO"), "9984.T": ("9984", "TYO"), "8035.T": ("8035", "TYO")},
           "sectors": {f"{n}.T": (str(n), "TYO") for n in range(1617, 1634)}},
    "cn": {"rows": [(("000001", "SHA"), "상하이종합", 2, "cn", "000001.SS"), (("000300", "SHA"), "CSI 300", 2, "cn", "510300.SS"), (("399001", "SHE"), "선전성분", 2, "cn", "399001.SZ"), (("399006", "SHE"), "창업판 (차이넥스트)", 2, "cn", None),
                    (("HSI", "INDEXHANGSENG"), "항셍", 2, "hk", "^HSI"), ("CNH=X", "위안/달러 (역외 CNH)", 4, "fx", "CNH=X")], "static": [("3033.HK", "항셍테크 (ETF)", 3), ("^VXFXI", "변동성 지수 (VXFXI)", 2)], "vol": None,
           "perf": {"000001.SS": ("000001", "SHA"), "^HSI": ("HSI", "INDEXHANGSENG"), "3033.HK": ("3033", "HKG"), "0700.HK": ("0700", "HKG"), "9988.HK": ("9988", "HKG"), "600519.SS": ("600519", "SHA"), "300750.SZ": ("300750", "SHE")},
           "sectors": {}},
    "eu": {"rows": [(("SXXP", "INDEXSTOXX"), "STOXX 유럽 600", 2, "eu", "^STOXX"), (("SX5E", "INDEXSTOXX"), "유로스톡스 50", 2, "eu", "^STOXX50E"), (("DAX", "INDEXDB"), "독일 DAX", 2, "eu", "^GDAXI"), (("PX1", "INDEXEURO"), "프랑스 CAC 40", 2, "eu", "^FCHI"),
                    (("UKX", "INDEXFTSE"), "영국 FTSE 100", 2, "uk", "^FTSE"), ("EURUSD=X", "달러/유로", 4, "fx", "EURUSD=X")], "static": [], "vol": ("^STOXX50E", "유로스톡스 50"),
           "perf": {"^STOXX": ("SXXP", "INDEXSTOXX"), "^STOXX50E": ("SX5E", "INDEXSTOXX"), "^GDAXI": ("DAX", "INDEXDB"), "^FCHI": ("PX1", "INDEXEURO"), "^FTSE": ("UKX", "INDEXFTSE"), "EURUSD=X": "EURUSD=X",
                    "ASML.AS": ("ASML", "AMS"), "SAP.DE": ("SAP", "ETR"), "MC.PA": ("MC", "EPA"), "NOVO-B.CO": ("NOVO-B", "CPH")},
           "sectors": {}},
}


def live_now(region):
    """그 지역 화면이 쓰는 종목의 장중 값을 한 번에: {이름표: {price, pct, at}}. 구글은 한 번의 요청으로, 환율은 서버의 Yahoo 시세에서 (4초 붙잡음)"""
    spec = G_LIVE[region]
    ids = [r[0] for r in spec["rows"]] + list(spec["perf"].values()) + list(spec["sectors"].values())
    def load():
        out = g_quotes(list(dict.fromkeys(i for i in ids if isinstance(i, tuple))))
        try:
            from markets.quotes import QUOTES
            quotes, at = QUOTES.get() or {}, QUOTES.ts
            for sym in {i for i in ids if isinstance(i, str)}:
                q = quotes.get(sym)
                if q and q.get("price") and q.get("prev"): out[sym] = {"price": q["price"], "pct": (q["price"] / q["prev"] - 1) * 100, "at": at, "name": sym}
        except Exception as e: print(f"[regions] {region} 환율 실패: {type(e).__name__}: {str(e)[:80]}")
        return out
    return memo("live_now_" + region, 4, load)


def live_row(name, q, digits, market, spark=None):
    at, ratio, now = q.get("at") or 0, q.get("pct") or 0.0, time.time()
    live = in_session(market)
    same_day = market == "fx" or bool(at and local_time(market, at).date() == local_time(market).date())  # 오늘 날짜의 값이 없으면 휴일이거나 개장 전이다
    lag = f" (지연 {int((now - at) // 60)}분)" if live and at and same_day and now - at >= 120 else ""
    clock = time.strftime("%H:%M:%S", time.gmtime(at + 9 * 3600)) if at else "–"
    return {"name": name + lag, "value": f"{float(q['price']):,.{digits}f}", "chg": sign(ratio, 2, "%"), "cls": cls(ratio), "note": f"{clock} 기준(한국 시각) · {'서버의 Yahoo 시세' if market == 'fx' else '구글 파이낸스'}",
            "spark": spark, "live": bool(live and same_day), "at": at}


def live_market(region, ctx):
    """시장 줄을 장중 값으로. 60일 흐름·실현 변동성·장중 값이 없는 줄은 Yahoo 일별 종가에서. 출처가 안 되면 통째로 Yahoo 전일 종가로 대신한다"""
    spec, px = G_LIVE[region], ctx["px"]
    try:
        q = live_now(region)
        if not any(r[0] in q for r in spec["rows"]): raise RuntimeError("값 없음")
    except Exception as e:
        print(f"[regions] {region} 장중 시세 실패: {type(e).__name__}: {str(e)[:80]}")
        return market_panel(px, {"jp": JP_IDX, "cn": CN_IDX, "eu": EU_IDX}[region], spec["vol"])
    spark = lambda sym: [round(c, 4) for _, c in px.get(sym, [])][-60:] or None
    rows = [live_row(name, q[ident], digits, market, spark(sym) if sym else None) for ident, name, digits, market, sym in spec["rows"] if ident in q]
    missing = [(sym, name, digits) for ident, name, digits, market, sym in spec["rows"] if ident not in q and sym]  # 장중 값을 못 받은 줄은 Yahoo 전일 종가로
    try: rows += market_panel(px, missing)["rows"] if missing else []
    except Exception: pass
    for extra in (lambda: market_panel(px, spec["static"])["rows"] if spec["static"] else [], lambda: market_panel(px, [], spec["vol"])["rows"] if spec["vol"] else []):
        try: rows += extra()
        except Exception: pass
    is_open, late = any(r.get("live") for r in rows), any("(지연" in r["name"] for r in rows)
    newest = max((r.get("at") or 0) for r in rows if r.get("at") and "서버의 Yahoo" not in r["note"]) if any(r.get("at") and "서버의 Yahoo" not in r["note"] for r in rows) else 0
    return {"kind": "rows", "sub": f"Yahoo · {'장중' if is_open else '장 마감'} {time.strftime('%H:%M:%S', time.gmtime(newest + 9 * 3600)) if newest else ''}{' · 일부 지연' if late else ''}", "rows": rows, "live": is_open}


def live_perf(region, ctx):
    """자산 성적의 1일 칸을 장중 등락률로 바꾼다 (나머지 칸과 장중 값이 없는 종목은 Yahoo 일별 종가)"""
    panel = perf_panel(ctx["px"], {"jp": JP_PERF, "cn": CN_PERF, "eu": EU_PERF}[region])
    try:
        q, ids, hit = live_now(region), G_LIVE[region]["perf"], 0
        for row in panel["rows"]:
            x = q.get(ids.get(row["sym"]))
            if x and x.get("pct") is not None: row["vals"][0], hit = round(x["pct"], 2), hit + 1
        if hit: panel["sub"] = f"1일은 장중 값({hit}종목, Yahoo) · 나머지는 Yahoo 일별 종가"
    except Exception as e: print(f"[regions] {region} 장중 등락 실패: {type(e).__name__}: {str(e)[:80]}")
    return panel


def live_sectors(region, ctx, pairs, sub):
    """업종 ETF의 1일 칸을 장중 등락률로 바꾸고 다시 줄 세운다 (장중 값이 있는 지역만: 일본)"""
    panel = sector_panel(ctx["px"], pairs, sub)
    try:
        q, ids, hit = live_now(region), G_LIVE[region]["sectors"], 0
        for row in panel["rows"]:
            x = q.get(ids.get(row["sym"]))
            if x and x.get("pct") is not None: row["vals"][0], hit = round(x["pct"], 2), hit + 1
        if hit:
            panel["rows"].sort(key=lambda r: -r["vals"][0])
            panel["sub"] = sub.replace("막대는 1일", "1일은 장중 값(구글) · 막대는 1일")
    except Exception as e: print(f"[regions] {region} 업종 장중 값 실패: {type(e).__name__}: {str(e)[:80]}")
    return panel


def region_live(region, ctx):
    """일본·중국·유럽 화면에서 장중에 바뀌는 칸만 다시 만든다"""
    builders = [("market", lambda c: live_market(region, c)), ("perf", lambda c: live_perf(region, c))]
    if region == "jp": builders.append(("sectors", lambda c: live_sectors("jp", c, JP_SECTORS, "TOPIX-17 업종 ETF · 막대는 1일")))
    panels = {}
    for pid, fn in builders:
        try: panels[pid] = fn(ctx)
        except Exception as e: print(f"[regions] {region} 장중 {pid} 실패: {type(e).__name__}: {str(e)[:80]}")
    return {"open": bool((panels.get("market") or {}).get("live")), "ts": time.time(), "panels": panels}


# ---------------------------------------------------------------- 일본: 재무성(국채 금리) + 이스트머니(물가·실업률) + FRED(일본은행 자산) + Yahoo

MOF = "https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/"
JGB_COLS = {"1년": 1, "2년": 2, "5년": 5, "10년": 10, "20년": 12, "30년": 14, "40년": 15}  # 재무성 CSV의 칸: Date,1Y…10Y,15Y,20Y,25Y,30Y,40Y


def jgb():
    """일본 국채 금리 일별: {만기: [(날짜, 값)…]}. 지난달까지는 전체 파일(1MB, 12시간에 한 번), 이번 달은 작은 파일"""
    def rows(url):
        out = []
        for line in get(url, timeout=25).text.splitlines():
            cells = line.split(",")
            if re.fullmatch(r"\d{4}/\d{1,2}/\d{1,2}", cells[0]): out.append(cells)
        return out
    def load():
        merged = {r[0]: r for r in memo("jgb_all", 12 * 3600, lambda: rows(MOF + "historical/jgbcme_all.csv")[-400:]) + rows(MOF + "jgbcme.csv")}
        out = {name: [] for name in JGB_COLS}
        for day, cells in merged.items():
            for name, i in JGB_COLS.items():
                try: out[name].append((day, float(cells[i])))
                except (ValueError, IndexError): pass
        return out
    return memo("jgb", 3600, load)


def jp_curve(ctx):
    r = jgb()
    return curve_panel([(name, r[name]) for name in JGB_COLS], period(r["10년"][-1][0]), "일본 국채 · 재무성")


def jp_rate_rows(ctx):
    r = jgb()
    rows = [rate_row("국채 2년", r["2년"]), rate_row("국채 10년", r["10년"]), rate_row("국채 30년", r["30년"]), spread_row("장단기 금리차 (10년−2년)", r["10년"], r["2년"], "국채 10년에서 2년을 뺀 값")]
    return {"kind": "rows", "sub": f"재무성 · {period(r['10년'][-1][0])} 기준", "rows": [x for x in rows if x]}


def em(report, sort="REPORT_DATE", size=36, flt=""):
    # 게시용에서 웹 자동 수집 중지
    # """이스트머니(중국의 금융 자료 사이트)의 자료 창구. 열쇠 없이 열려 있다. 최신 것부터 size줄"""
    # url = f"https://datacenter-web.eastmoney.com/api/data/v1/get?reportName={report}&columns=ALL&pageSize={size}&pageNumber=1&sortColumns={sort}&sortTypes=-1" + (f"&filter={quote(flt)}" if flt else "")
    # d = get(url, timeout=15).json()
    # rows = (d.get("result") or {}).get("data")
    # if not rows: raise RuntimeError("이스트머니: " + str(d.get("message"))[:60])
    # return rows
    return []


def em_points(rows, field, date="REPORT_DATE"):
    out = []
    for r in reversed(rows):
        try: out.append((str(r[date])[:7], float(r[field])))
        except (TypeError, ValueError, KeyError): pass
    return out


JP_STATS = [("EMG00342252", "정책금리", "일본은행 금융정책결정회의의 결정", 2), ("EMG00005004", "소비자물가 상승률", "전국 CPI, 전년 같은 달 대비", 1), ("EMG00158099", "근원 물가 상승률", "신선식품을 뺀 CPI, 전년 같은 달 대비", 1),
            ("EMG00005047", "실업률", "계절조정", 1), ("EMG00005117", "경기선행지수", "경기동향지수 선행 종합지수", 1)]


def jp_cards(ctx):
    def load():
        pct = lambda digits: (lambda v: f"{v:.{digits}f}%")
        items = []
        # 게시용에서 웹 자동 수집 중지
        # for code, name, tip, digits in JP_STATS:
        #     try: items.append(card(name, em_points(em("RPT_ECONOMICVALUE_JPAN", flt=f'(INDICATOR_ID="{code}")'), "VALUE"), (lambda v: f"{v:.1f}") if code == "EMG00005117" else pct(digits), tip))
        #     except Exception as e: print(f"[regions] 일본 {name} 실패: {type(e).__name__}")
        try:
            assets = M().fred_series(["JPNASSETS"], (datetime.now(timezone.utc) - timedelta(days=1500)).strftime("%Y-%m-%d"))["JPNASSETS"]
            items.append(card("일본은행 자산", [(d[:7], v) for d, v in assets], lambda v: f"{v / 1e4:,.0f}조 엔", "일본은행 총자산 (FRED JPNASSETS)"))
        except Exception as e: print(f"[regions] 일본은행 자산 실패: {type(e).__name__}")
        return [x for x in items if x]
    items = memo("jp_cards", 3 * 3600, load)
    r = jgb()
    ten = card("국채 10년 금리", thin(r["10년"], 5), lambda v: f"{v:.2f}%", "재무성 고시 금리", prev=False)
    if not items and not ten: raise RuntimeError("지표를 받지 못함")
    return {"kind": "cards", "sub": "재무성 · FRED", "items": items + ([ten] if ten else [])}


# ---------------------------------------------------------------- 중국: 이스트머니(지표·국채 금리) + Yahoo

CN_STATS = [("RPT_ECONOMY_CPI", "NATIONAL_SAME", "소비자물가 상승률", "전년 같은 달 대비", "{:.1f}%"), ("RPT_ECONOMY_PPI", "BASE_SAME", "생산자물가 상승률", "전년 같은 달 대비", "{:.1f}%"),
            ("RPT_ECONOMY_PMI", "MAKE_INDEX", "제조업 PMI", "국가통계국. 50 위면 확장", "{:.1f}"), ("RPT_ECONOMY_PMI", "NMAKE_INDEX", "비제조업 PMI", "국가통계국. 50 위면 확장", "{:.1f}"),
            ("RPT_ECONOMY_GDP", "SUM_SAME", "GDP 성장률", "연초부터의 누계, 전년 같은 기간 대비", "{:.1f}%"), ("RPT_ECONOMY_INDUS_GROW", "BASE_SAME", "산업생산 증가율", "전년 같은 달 대비", "{:.1f}%"),
            ("RPT_ECONOMY_TOTAL_RETAIL", "RETAIL_TOTAL_SAME", "소매판매 증가율", "전년 같은 달 대비", "{:.1f}%"), ("RPT_ECONOMY_CUSTOMS", "EXIT_BASE_SAME", "수출 증가율", "전년 같은 달 대비", "{:.1f}%"),
            ("RPT_ECONOMY_CUSTOMS", "IMPORT_BASE_SAME", "수입 증가율", "전년 같은 달 대비", "{:.1f}%"), ("RPT_ECONOMY_CURRENCY_SUPPLY", "BASIC_CURRENCY_SAME", "통화량 M2 증가율", "전년 같은 달 대비", "{:.1f}%")]


def cn_cards(ctx):
    # 게시용에서 웹 자동 수집 중지
    # def load():
    #     items, got = [], {}
    #     for report, field, name, tip, fmt in CN_STATS:
    #         try:
    #             rows = got.get(report) or got.setdefault(report, em(report))
    #             items.append(card(name, em_points(rows, field), fmt.format, tip))
    #         except Exception as e: print(f"[regions] 중국 {name} 실패: {type(e).__name__}")
    #     try:
    #         rows = em("RPTA_WEB_RATE", sort="TRADE_DATE", size=24)
    #         for field, name in (("LPR1Y", "대출우대금리 1년"), ("LPR5Y", "대출우대금리 5년")):
    #             items.append(card(name, em_points(rows, field, "TRADE_DATE"), "{:.2f}%".format, "LPR. 인민은행이 매달 고시하는 사실상의 기준금리 (5년은 주택담보대출 기준)", spark=False))
    #     except Exception as e: print(f"[regions] 중국 LPR 실패: {type(e).__name__}")
    #     if not [x for x in items if x]: raise RuntimeError("지표를 받지 못함")
    #     return [x for x in items if x]
    # return {"kind": "cards", "sub": "이스트머니 자료 창구 (국가통계국·인민은행 발표치)", "items": memo("cn_cards", 3 * 3600, load)}
    return {"kind": "cards", "items": []}


CN_YIELDS = {"2년": "EMM00588704", "5년": "EMM00166462", "10년": "EMM00166466", "30년": "EMM00166469", "미국 10년": "EMG00001310"}


def cn_yields():
    # 게시용에서 웹 자동 수집 중지
    # def load():
    #     rows = em("RPTA_WEB_TREASURYYIELD", sort="SOLAR_DATE", size=260)
    #     out = {}
    #     for name, field in CN_YIELDS.items():
    #         out[name] = []
    #         for r in reversed(rows):
    #             try: out[name].append((str(r["SOLAR_DATE"])[:10], float(r[field])))
    #             except (TypeError, ValueError, KeyError): pass
    #     return out
    # return memo("cn_yields", 3600, load)
    return {}


def cn_curve(ctx):
    # 게시용에서 웹 자동 수집 중지
    # r = cn_yields()
    # return curve_panel([(name, r[name]) for name in ("2년", "5년", "10년", "30년")], period(r["10년"][-1][0]), "중국 국채 · 이스트머니")
    return None


def cn_rate_rows(ctx):
    # 게시용에서 웹 자동 수집 중지
    # r = cn_yields()
    # rows = [rate_row("국채 2년", r["2년"]), rate_row("국채 10년", r["10년"]), rate_row("국채 30년", r["30년"]), spread_row("장단기 금리차 (10년−2년)", r["10년"], r["2년"], "국채 10년에서 2년을 뺀 값"),
    #         spread_row("중국−미국 10년 금리차", r["10년"], r["미국 10년"], "중국 국채 10년에서 미국 국채 10년을 뺀 값. 깊은 마이너스는 위안화 약세 압력")]
    # return {"kind": "rows", "sub": f"이스트머니 · {period(r['10년'][-1][0])} 기준", "rows": [x for x in rows if x]}
    return None


# ---------------------------------------------------------------- 유럽: 유럽중앙은행(금리 곡선·정책금리·자산·스트레스) + Eurostat(실업률·성장률) + FRED(물가) + Yahoo

def ecb(key, n):
    """유럽중앙은행 자료 창구 (열쇠 없이 열려 있다): {계열 이름: [(시점, 값)…]}"""
    out = {}
    for r in csv.DictReader(io.StringIO(get(f"https://data-api.ecb.europa.eu/service/data/{key}?lastNObservations={n}&format=csvdata", timeout=20).text)):
        try: out.setdefault(r["KEY"], []).append((r["TIME_PERIOD"], float(r["OBS_VALUE"])))
        except (KeyError, ValueError): pass
    if not out: raise RuntimeError("유럽중앙은행: 자료 없음")
    return out


def eurostat(code, query):
    d = get(f"https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{code}?format=JSON&lang=EN&{query}", timeout=20).json()
    times = list(d["dimension"]["time"]["category"]["index"])
    return sorted((times[int(i)], float(v)) for i, v in (d.get("value") or {}).items())


EU_CURVE = {"1년": "SR_1Y", "2년": "SR_2Y", "5년": "SR_5Y", "10년": "SR_10Y", "20년": "SR_20Y", "30년": "SR_30Y"}


def eu_yields():
    def load():
        raw = ecb("YC/B.U2.EUR.4F.G_N_A.SV_C_YM." + "+".join(EU_CURVE.values()), 260)
        return {name: next((s for key, s in raw.items() if key.endswith("." + tail)), []) for name, tail in EU_CURVE.items()}
    return memo("eu_yields", 3 * 3600, load)


def eu_curve(ctx):
    r = eu_yields()
    return curve_panel([(name, r[name]) for name in EU_CURVE], period(r["10년"][-1][0]), "유로존 국채(AAA 등급) · 유럽중앙은행")


def eu_rate_rows(ctx):
    r = eu_yields()
    rows = [rate_row("국채 2년 (AAA)", r["2년"]), rate_row("국채 10년 (AAA)", r["10년"]), rate_row("국채 30년 (AAA)", r["30년"]), spread_row("장단기 금리차 (10년−2년)", r["10년"], r["2년"], "AAA 등급 국채 10년에서 2년을 뺀 값")]
    return {"kind": "rows", "sub": f"유럽중앙은행 · {period(r['10년'][-1][0])} 기준", "rows": [x for x in rows if x]}


def eu_cards(ctx):
    def load():
        items = []
        def add(name, fn):
            try: items.append(fn())
            except Exception as e: print(f"[regions] 유럽 {name} 실패: {type(e).__name__}")
        add("예금금리", lambda: card("예금금리 (정책금리)", thin(next(iter(ecb("FM/D.U2.EUR.4F.KR.DFR.LEV", 400).values())), 20), "{:.2f}%".format, "유럽중앙은행 예금금리(DFR)", prev=False))
        def hicp():
            idx = M().fred_series(["CP0000EZ19M086NEST"], (datetime.now(timezone.utc) - timedelta(days=1500)).strftime("%Y-%m-%d"))["CP0000EZ19M086NEST"]
            return card("소비자물가 상승률", yoy([(d[:7].replace("-", ""), v) for d, v in idx]), "{:.1f}%".format, "유로존 HICP, 전년 같은 달 대비 (FRED의 지수로 계산)")
        add("물가", hicp)
        add("실업률", lambda: card("실업률", eurostat("une_rt_m", "geo=EA21&s_adj=SA&age=TOTAL&sex=T&unit=PC_ACT&lastTimePeriod=36"), "{:.1f}%".format, "유로존, 계절조정 (Eurostat)"))
        def gdp():
            for geo in ("EA21", "EA20"):
                pts = eurostat("namq_10_gdp", f"geo={geo}&unit=CLV_PCH_PRE&s_adj=SCA&na_item=B1GQ&lastTimePeriod=12")
                if pts: return card("경제성장률", pts, lambda v: sign(v, 1, "%"), "유로존 실질 GDP, 전기 대비 (Eurostat)")
            raise RuntimeError("자료 없음")
        add("성장률", gdp)
        add("자산", lambda: card("유럽중앙은행 자산", next(iter(ecb("ILM/W.U2.C.T000000.Z5.Z01", 160).values())), lambda v: f"{v / 1e6:,.2f}조 유로", "유로시스템 총자산 (주간)"))
        add("스트레스", lambda: card("금융 스트레스 지수", thin(next(iter(ecb("CISS/D.U2.Z0Z.4F.EC.SS_CIN.IDX", 260).values())), 5), "{:.3f}".format, "CISS. 0~1, 높을수록 금융시장 불안이 크다 (유럽중앙은행)", prev=False))
        if not [x for x in items if x]: raise RuntimeError("지표를 받지 못함")
        return [x for x in items if x]
    return {"kind": "cards", "sub": "유럽중앙은행 · Eurostat · FRED", "items": memo("eu_cards", 3 * 3600, load)}


# ---------------------------------------------------------------- 크립토

COINS = [("bitcoin", "비트코인"), ("ethereum", "이더리움"), ("ripple", "리플"), ("binancecoin", "BNB"), ("solana", "솔라나"), ("dogecoin", "도지코인"), ("tron", "트론"), ("cardano", "에이다"),
         ("hyperliquid", "하이퍼리퀴드"), ("chainlink", "체인링크"), ("avalanche-2", "아발란체"), ("sui", "수이"), ("stellar", "스텔라"), ("bitcoin-cash", "비트코인캐시"), ("litecoin", "라이트코인"), ("monero", "모네로")]
SECTORS = [("layer-1", "레이어 1"), ("layer-2", "레이어 2"), ("decentralized-finance-defi", "디파이"), ("decentralized-exchange", "탈중앙 거래소"), ("liquid-staking", "리퀴드 스테이킹"), ("meme-token", "밈 코인"),
           ("artificial-intelligence", "AI"), ("real-world-assets-rwa", "실물자산(RWA)"), ("depin", "디핀"), ("gaming", "게임"), ("privacy-coins", "프라이버시"), ("oracle", "오라클"),
           ("centralized-exchange-token-cex", "거래소 토큰"), ("non-fungible-tokens-nft", "NFT"), ("payment-solutions", "결제")]
GECKO = "https://api.coingecko.com/api/v3/"


def crypto_cards(ctx):
    items = []
    def add(fn):
        try: items.extend(x for x in fn() if x)
        except Exception as e: print(f"[regions] 크립토 요약 실패: {type(e).__name__}: {str(e)[:80]}")
    def market():
        d = memo("gecko_global", 300, lambda: get(GECKO + "global").json()["data"])
        day = d.get("market_cap_change_percentage_24h_usd") or 0
        return [{"name": "전체 시가총액", "value": usd(d["total_market_cap"]["usd"]), "note": f"24시간 {sign(day, 2, '%')}", "dir": (day > 0) - (day < 0), "tip": "코인게코", "spark": None},
                {"name": "비트코인 점유율", "value": f"{d['market_cap_percentage']['btc']:.1f}%", "note": f"이더리움 {d['market_cap_percentage']['eth']:.1f}%", "dir": 0, "tip": "전체 시가총액에서 비트코인이 차지하는 몫", "spark": None},
                {"name": "24시간 거래대금", "value": usd(d["total_volume"]["usd"]), "note": "현물 전체", "dir": 0, "tip": "코인게코", "spark": None}]
    add(market)
    def flow(name, key, url, pick, tip):
        pts = memo(key, 3600, lambda: [(datetime.fromtimestamp(int(x["date"]), timezone.utc).strftime("%Y%m%d"), pick(x)) for x in get(url, timeout=20).json()][-400:])
        month = (pts[-1][1] / pts[-31][1] - 1) * 100 if len(pts) > 30 else 0
        return [{"name": name, "value": usd(pts[-1][1]), "note": f"30일 {sign(month, 1, '%')}", "dir": (month > 0) - (month < 0), "tip": tip, "spark": [round(v / 1e9, 2) for _, v in thin(pts[-180:], 3)]}]
    add(lambda: flow("스테이블코인 총량", "llama_stables", "https://stablecoins.llama.fi/stablecoincharts/all", lambda x: float(x["totalCirculatingUSD"]["peggedUSD"]), "달러에 연동된 스테이블코인의 유통량. 늘면 크립토 시장으로 들어오는 자금이 는다는 신호 (디파이라마)"))
    add(lambda: flow("디파이 예치 자산", "llama_tvl", "https://api.llama.fi/v2/historicalChainTvl", lambda x: float(x["tvl"]), "디파이에 예치된 자산(TVL) (디파이라마)"))
    if not items: raise RuntimeError("요약 자료를 받지 못함")
    return {"kind": "cards", "sub": "코인게코 · 디파이라마", "items": items}


FG_BANDS = [(25, "extreme fear"), (45, "fear"), (55, "neutral"), (75, "greed"), (101, "extreme greed")]  # CNN 지수와 같은 구간


def rank(value, history, invert=False):
    """지금 값이 지난 값들 가운데 어디쯤인가를 0~100으로. invert: 높을수록 공포인 지표 (변동성 등)"""
    h = [x for x in history if x is not None]
    if value is None or len(h) < 30: return None
    score = sum(1 for x in h if x <= value) / len(h) * 100
    return round(100 - score if invert else score)


def binance_daily(sym, limit=500):
    """바이낸스 현물 일봉: [(종가, 거래대금)…] 오래된 것부터. 아직 끝나지 않은 오늘 봉은 뺀다"""
    rows = get(f"https://api.binance.com/api/v3/klines?symbol={sym}&interval=1d&limit={limit}", timeout=15).json()
    return [(float(r[4]), float(r[7])) for r in rows[:-1]]


def crypto_sentiment():
    """크립토 공포·탐욕 지수의 세부 항목. 지수를 내는 alternative.me는 종합 점수만 공개하고 세부 점수는 주지 않는다. 그래서 그 지수가 밝힌 재료
    (변동성 25%, 시장 모멘텀·거래량 25%, 소셜 15%, 설문 15%(중단), 비트코인 점유율 10%, 검색량 10%) 가운데 무료로 받을 수 있는 것과, 선물·옵션·자금 지표를
    터미널이 직접 계산한다: 지표마다 지금 값이 지난 1년의 값들 가운데 어디쯤인지를 0~100으로 매긴다 (CNN 주식 지수가 세부 항목을 매기는 것과 같은 생각).
    공식 세부 점수가 아니라 터미널의 추정치이고, 소셜 반응과 검색량은 무료 자료가 없어 빠진다."""
    parts = []

    def add(name, note, fn):
        try: score = fn()
        except Exception as e:
            print(f"[regions] 크립토 심리 {name} 실패: {type(e).__name__}: {str(e)[:80]}")
            return
        if score is not None: parts.append({"name": name, "note": note, "score": score, "rating": next(label for top, label in FG_BANDS if score < top)})

    mean = lambda v: sum(v) / len(v)
    year = lambda series: series[-365:]
    btc = binance_daily("BTCUSDT")
    close, vol = [c for c, _ in btc], [v for _, v in btc]

    def momentum():
        m = [close[i] / mean(close[i - 124:i + 1]) - 1 for i in range(124, len(close))]
        return rank(m[-1], year(m))
    add("가격 모멘텀", "비트코인 가격이 125일 평균보다 얼마나 위에 있나 (지난 1년 가운데 지금 위치)", momentum)

    def volume():
        x = [mean(vol[i - 6:i + 1]) / mean(vol[i - 89:i + 1]) * (close[i] / close[i - 7] - 1) for i in range(89, len(close))]
        return rank(x[-1], year(x))
    add("거래량", "최근 7일 거래대금이 90일 평균의 몇 배인가에 그 7일의 등락을 곱한 것. 오르면서 거래가 터지면 탐욕, 내리면서 터지면 공포", volume)

    def volatility():
        r = [math.log(close[i] / close[i - 1]) for i in range(1, len(close))]
        sd = lambda v: (sum((x - mean(v)) ** 2 for x in v) / (len(v) - 1)) ** 0.5
        rv = [sd(r[i - 29:i + 1]) for i in range(29, len(r))]
        return rank(rv[-1], year(rv), invert=True)
    add("변동성", "비트코인의 최근 30일 실현 변동성. 지난 1년과 견줘 높을수록 공포", volatility)

    def crowding():
        alts = [[c for c, _ in binance_daily(sym)] for sym in ("ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT")]
        n = min(len(close), *(len(a) for a in alts))
        b, alts = close[-n:], [a[-n:] for a in alts]
        rel = [(b[i] / b[i - 30] - 1) - mean([a[i] / a[i - 30] - 1 for a in alts]) for i in range(30, n)]
        return rank(rel[-1], year(rel), invert=True)
    add("비트코인 쏠림", "최근 30일 비트코인 수익률에서 주요 알트(이더리움·솔라나·BNB·리플) 평균 수익률을 뺀 것. 비트코인만 강하면 알트에서 돈이 빠지는 것이라 공포 쪽 (공식 지수의 '점유율'에 해당)", crowding)

    def funding():
        f = [float(x["fundingRate"]) for x in get("https://fapi.binance.com/fapi/v1/fundingRate?symbol=BTCUSDT&limit=1000", timeout=15).json()]
        week = [mean(f[i - 20:i + 1]) for i in range(20, len(f))]  # 8시간마다 한 번이라 21번이 7일
        return rank(week[-1], week)
    add("선물 펀딩비", "비트코인 무기한 선물 펀딩비의 7일 평균. 지난 1년 가까이와 견줘 높을수록 롱 쏠림 = 탐욕", funding)

    def implied():
        now = int(time.time() * 1000)
        d = get(f"https://www.deribit.com/api/v2/public/get_volatility_index_data?currency=BTC&start_timestamp={now - 400 * 86400000}&end_timestamp={now}&resolution=1D", timeout=15).json()["result"]["data"]
        v = [x[4] for x in d]
        return rank(v[-1], year(v), invert=True)
    add("옵션 내재변동성", "데리비트 DVOL(옵션 가격에 담긴 예상 변동성). 지난 1년과 견줘 높을수록 공포", implied)

    def stable():
        pts = memo("llama_stables", 3600, lambda: [(datetime.fromtimestamp(int(x["date"]), timezone.utc).strftime("%Y%m%d"), float(x["totalCirculatingUSD"]["peggedUSD"])) for x in get("https://stablecoins.llama.fi/stablecoincharts/all", timeout=20).json()][-400:])
        v = [x for _, x in pts]
        g = [v[i] / v[i - 30] - 1 for i in range(30, len(v))]
        return rank(g[-1], year(g))
    add("스테이블코인 유입", "스테이블코인 총량의 30일 증가율. 지난 1년과 견줘 빠르게 늘수록 시장으로 돈이 들어오는 것이라 탐욕", stable)
    if not parts: raise RuntimeError("세부 항목을 계산하지 못함")
    return parts


def crypto_gauge(ctx):
    fg = (M().FEARGREED.get() or {}).get("crypto")
    if not fg: raise RuntimeError("공포·탐욕 지수를 받지 못함")
    try: parts = memo("crypto_sentiment", 1800, crypto_sentiment)
    except Exception as e:
        parts = []
        print(f"[regions] 크립토 심리 세부 항목 실패: {type(e).__name__}: {str(e)[:80]}")
    foot = ""
    if parts:
        foot = ("세부 항목은 이 지수를 내는 곳이 공개하지 않습니다. 위 항목들은 터미널이 그 지수와 같은 재료(가격·거래량·변동성·비트코인 쏠림)에 선물·옵션·자금 지표를 더해, 지금 값이 지난 1년 가운데 어디쯤인지를 0~100으로 매긴 추정치입니다"
                + f" (평균 {round(sum(p['score'] for p in parts) / len(parts))}). 소셜 반응과 검색량은 무료 자료가 없어 빠졌고, 계산 방식이 달라 공식 지수와 값이 어긋날 수 있습니다.")
    return {"kind": "gauge", "sub": "0에 가까울수록 공포 · 100에 가까울수록 탐욕", "groups": [{"name": "크립토", "source": "alternative.me (종합 점수)", **fg, "parts": parts, "foot": foot,
            "why": "세부 항목은 공개되지 않습니다 (변동성·거래량·소셜 반응·비트코인 점유율·검색량을 합쳐 만든 지수)"}]}


def crypto_perf(ctx):
    rows = memo("gecko_markets", 300, lambda: get(GECKO + "coins/markets?vs_currency=usd&ids=" + ",".join(c for c, _ in COINS) + "&per_page=50&page=1&sparkline=false&price_change_percentage=24h,7d,30d,1y", timeout=15).json())
    by = {r["id"]: r for r in rows}
    out = [{"name": name, "sym": (by[c].get("symbol") or "").upper(), "vals": [None if by[c].get(f"price_change_percentage_{k}_in_currency") is None else round(by[c][f"price_change_percentage_{k}_in_currency"], 2) for k in ("24h", "7d", "30d", "1y")]}
           for c, name in COINS if c in by]
    if not out: raise RuntimeError("코인 시세를 받지 못함")
    return {"kind": "perf", "sub": "코인게코 · 달러 기준", "cols": ["1일", "7일", "30일", "1년"], "rows": out}


def crypto_sectors(ctx):
    by = memo("gecko_cats", 900, lambda: {c["id"]: c for c in get(GECKO + "coins/categories", timeout=20).json()})
    rows = [{"name": name, "vals": [round(by[c]["market_cap_change_24h"], 2)], "tip": f"시가총액 {usd(by[c].get('market_cap') or 0)}"} for c, name in SECTORS if c in by and by[c].get("market_cap_change_24h") is not None]
    if not rows: raise RuntimeError("부문 자료를 받지 못함")
    return {"kind": "bars", "sub": "코인게코 · 부문 시가총액의 24시간 변화", "unit": "%", "cols": ["24시간"], "rows": sorted(rows, key=lambda r: -r["vals"][0])}


def crypto_deriv(ctx):
    """선물·옵션 시장: 펀딩비, 미결제약정, 롱·숏 비율(바이낸스), 내재변동성(데리비트)"""
    rows = []
    def add(fn):
        try: rows.extend(x for x in fn() if x)
        except Exception as e: print(f"[regions] 크립토 파생 실패: {type(e).__name__}: {str(e)[:80]}")
    fapi = "https://fapi.binance.com/"
    for sym, name in (("BTCUSDT", "비트코인"), ("ETHUSDT", "이더리움")):
        def funding(sym=sym, name=name):
            rate = float(get(fapi + f"fapi/v1/premiumIndex?symbol={sym}").json()["lastFundingRate"]) * 100
            return [{"name": f"{name} 펀딩비", "value": f"{rate:.4f}%", "chg": f"연 {rate * 3 * 365:.1f}%", "cls": cls(rate), "note": "8시간마다 롱이 숏에게 주는 이자. 높을수록 롱 쏠림 (바이낸스 무기한)", "spark": None}]
        def interest(sym=sym, name=name):
            d = get(fapi + f"futures/data/openInterestHist?symbol={sym}&period=1d&limit=30").json()
            v = [float(x["sumOpenInterestValue"]) for x in d]
            return [{"name": f"{name} 미결제약정", "value": usd(v[-1]), "chg": sign((v[-1] / v[-2] - 1) * 100, 1, "%"), "cls": "flat", "note": "아직 청산되지 않은 선물 계약의 크기. 변화는 전일 대비 (바이낸스)", "spark": [round(x / 1e9, 3) for x in v]}]
        def ratio(sym=sym, name=name):
            d = get(fapi + f"futures/data/globalLongShortAccountRatio?symbol={sym}&period=1d&limit=30").json()
            v = [float(x["longShortRatio"]) for x in d]
            return [{"name": f"{name} 롱·숏 비율", "value": f"{v[-1]:.2f}", "chg": f"롱 {float(d[-1]['longAccount']) * 100:.0f}%", "cls": "flat", "note": "롱 계정 수 ÷ 숏 계정 수 (바이낸스 전체 계정)", "spark": [round(x, 3) for x in v]}]
        add(funding); add(interest); add(ratio)
    now = int(time.time() * 1000)
    for cur, name in (("BTC", "비트코인"), ("ETH", "이더리움")):
        def dvol(cur=cur, name=name):
            d = memo("dvol_" + cur, 600, lambda: get(f"https://www.deribit.com/api/v2/public/get_volatility_index_data?currency={cur}&start_timestamp={now - 120 * 86400000}&end_timestamp={now}&resolution=1D").json()["result"]["data"])
            v = [x[4] for x in d]
            return [{"name": f"{name} 내재변동성 (DVOL)", "value": f"{v[-1]:.1f}", "chg": sign(v[-1] - v[-2], 1), "cls": "flat", "note": "옵션 가격에 담긴 앞으로 30일의 예상 변동성, 연율 % (데리비트). 주식의 VIX에 해당", "spark": [round(x, 2) for x in v]}]
        add(dvol)
    if not rows: raise RuntimeError("파생 자료를 받지 못함")
    return {"kind": "rows", "sub": "바이낸스 선물 · 데리비트", "rows": rows}


def crypto_premium(ctx):
    """국내·미국 거래소 가격이 해외와 얼마나 다른가, 그리고 비트코인 네트워크"""
    rows = []
    def add(fn):
        try: rows.extend(x for x in fn() if x)
        except Exception as e: print(f"[regions] 크립토 프리미엄 실패: {type(e).__name__}: {str(e)[:80]}")
    def premium():
        up = {x["market"]: float(x["trade_price"]) for x in get("https://api.upbit.com/v1/ticker?markets=KRW-BTC,KRW-USDT").json()}
        krw = [c for _, c in ctx["px"].get("KRW=X", [])]
        coinbase = float(get("https://api.exchange.coinbase.com/products/BTC-USD/ticker").json()["price"])
        try: world = float(get("https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT").json()["price"])
        except Exception: world = None
        out = []
        if krw:
            ref = world or coinbase
            kimchi = (up["KRW-BTC"] / (ref * krw[-1]) - 1) * 100
            out.append({"name": "김치 프리미엄 (비트코인)", "value": sign(kimchi, 2, "%"), "chg": "", "cls": cls(kimchi), "note": f"업비트 원화 가격이 해외 가격을 환율({krw[-1]:,.0f}원)로 바꾼 것보다 얼마나 비싼가", "spark": None})
            tether = (up["KRW-USDT"] / krw[-1] - 1) * 100
            out.append({"name": "테더 원화 프리미엄", "value": sign(tether, 2, "%"), "chg": f"{up['KRW-USDT']:,.0f}원", "cls": cls(tether), "note": "업비트의 테더(USDT) 원화 가격이 환율보다 얼마나 비싼가", "spark": None})
        if world:
            cb = (coinbase / world - 1) * 100
            out.append({"name": "코인베이스 프리미엄", "value": sign(cb, 3, "%"), "chg": "", "cls": cls(cb), "note": "코인베이스 달러 가격이 바이낸스 테더 가격보다 얼마나 비싼가. 플러스면 미국 쪽 매수가 강하다는 신호", "spark": None})
        return out
    add(premium)
    def hashrate():
        v = memo("btc_hash", 3 * 3600, lambda: [x["y"] for x in get("https://api.blockchain.info/charts/hash-rate?timespan=180days&format=json&sampled=true", timeout=20).json()["values"]])
        return [{"name": "비트코인 해시레이트", "value": f"{v[-1] / 1e6:,.0f} EH/s", "chg": sign((v[-1] / v[-31] - 1) * 100, 1, "%") if len(v) > 30 else "", "cls": "flat", "note": "채굴에 투입된 연산력. 변화는 30일 전 대비 (블록체인닷컴)", "spark": [round(x / 1e6, 1) for x in thin(v, 3)]}]
    add(hashrate)
    def fees():
        f = get("https://mempool.space/api/v1/fees/recommended").json()
        return [{"name": "비트코인 전송 수수료", "value": f"{f['fastestFee']} sat/vB", "chg": f"느리게 {f['hourFee']}", "cls": "flat", "note": "다음 블록에 들어가려면 필요한 수수료. 높을수록 네트워크가 붐빈다 (mempool.space)", "spark": None}]
    add(fees)
    if not rows: raise RuntimeError("자료를 받지 못함")
    return {"kind": "rows", "sub": "업비트 · 코인베이스 · 바이낸스 · 블록체인닷컴", "rows": rows}


def crypto_etf(ctx):
    # 게시용에서 웹 자동 수집 중지
    # """미국 비트코인 현물 ETF의 하루 순유입 (파사이드의 표: 날짜 줄의 마지막 칸이 합계, 단위 백만 달러, 괄호는 마이너스)"""
    # def load():
    #     soup = BeautifulSoup(get("https://farside.co.uk/btc/", timeout=20).content, "lxml")
    #     out = []
    #     for tr in soup.select("table.etf tr"):
    #         cells = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
    #         if len(cells) < 3 or not re.fullmatch(r"\d{1,2} \w{3} \d{4}", cells[0]): continue
    #         text = cells[-1].replace(",", "")
    #         if not re.fullmatch(r"\(?-?\d+(\.\d+)?\)?", text) or not any(re.search(r"\d", c) for c in cells[1:-1]): continue  # 아직 집계되지 않은 날: 펀드 칸이 전부 '-'
    #         value = -float(text.strip("()")) if text.startswith("(") else float(text)
    #         out.append((datetime.strptime(cells[0], "%d %b %Y").strftime("%m/%d"), value))
    #     if not out: raise RuntimeError("표를 읽지 못함")
    #     return out
    # days = memo("farside_btc", 3 * 3600, load)
    # last = days[-12:]
    # return {"kind": "bars", "sub": f"파사이드 · 최근 5일 합계 {sign(sum(v for _, v in days[-5:]), 0)} · 20일 합계 {sign(sum(v for _, v in days[-20:]), 0)} (백만 달러)", "unit": "백만$",
    #         "cols": ["순유입"], "rows": [{"name": d, "vals": [round(v, 1)]} for d, v in reversed(last)]}
    return {"kind": "bars", "rows": [], "cols": []}


# ---------------------------------------------------------------- 지역별 구성: (칸 이름표, 제목, 너비(6칸 중), 만드는 함수)

# 코스피 200 지수는 Yahoo에 지난 값이 없어, 그 지수를 따르는 ETF(KODEX 200)로 본다
KR_IDX = [("^KS11", "코스피", 2), ("^KQ11", "코스닥", 2), ("069500.KS", "코스피 200 (ETF)", 0), ("KRW=X", "원/달러", 1)]
KR_PERF = [("^KS11", "코스피"), ("^KQ11", "코스닥"), ("069500.KS", "코스피 200 (ETF)"), ("KRW=X", "원/달러"), ("005930.KS", "삼성전자"), ("000660.KS", "SK하이닉스"), ("373220.KS", "LG에너지솔루션"), ("207940.KS", "삼성바이오로직스")]
JP_IDX = [("^N225", "닛케이 225", 2), ("1306.T", "TOPIX (ETF)", 1), ("JPY=X", "엔/달러", 2)]
JP_PERF = [("^N225", "닛케이 225"), ("1306.T", "TOPIX (ETF)"), ("JPY=X", "엔/달러"), ("7203.T", "도요타"), ("6758.T", "소니"), ("8306.T", "미쓰비시UFJ"), ("9984.T", "소프트뱅크그룹"), ("8035.T", "도쿄일렉트론")]
JP_SECTORS = [("1617.T", "식품"), ("1618.T", "에너지 자원"), ("1619.T", "건설·자재"), ("1620.T", "소재·화학"), ("1621.T", "의약품"), ("1622.T", "자동차·운송기기"), ("1623.T", "철강·비철"), ("1624.T", "기계"), ("1625.T", "전기·정밀"),
              ("1626.T", "정보통신·서비스"), ("1627.T", "전력·가스"), ("1628.T", "운수·물류"), ("1629.T", "상사·도매"), ("1630.T", "소매"), ("1631.T", "은행"), ("1632.T", "금융(은행 제외)"), ("1633.T", "부동산")]
# CSI 300과 항셍테크 지수는 Yahoo에 지난 값이 없어, 그 지수를 따르는 ETF로 본다
# 위안/달러는 역외(CNH)로 통일: 시장 칸의 장중 값이 서버의 Yahoo 시세(CNH)라, 자산 성적도 같은 것을 써야 1일 등락이 어긋나지 않는다 (2026-10-11)
CN_IDX = [("000001.SS", "상하이종합", 2), ("510300.SS", "CSI 300 (ETF)", 3), ("399001.SZ", "선전성분", 2), ("^HSI", "항셍", 2), ("3033.HK", "항셍테크 (ETF)", 3), ("CNH=X", "위안/달러 (역외 CNH)", 4), ("^VXFXI", "변동성 지수 (VXFXI)", 2)]
CN_PERF = [("000001.SS", "상하이종합"), ("510300.SS", "CSI 300 (ETF)"), ("^HSI", "항셍"), ("3033.HK", "항셍테크 (ETF)"), ("CNH=X", "위안/달러 (역외 CNH)"), ("0700.HK", "텐센트"), ("9988.HK", "알리바바"), ("600519.SS", "구이저우마오타이"), ("300750.SZ", "CATL")]
CN_SECTORS = [("512880.SS", "증권"), ("512800.SS", "은행"), ("512480.SS", "반도체"), ("515030.SS", "전기차"), ("512010.SS", "제약"), ("512170.SS", "의료"), ("512690.SS", "주류"), ("512660.SS", "방산"), ("515790.SS", "태양광"),
              ("516160.SS", "신에너지"), ("512200.SS", "부동산"), ("515220.SS", "석탄"), ("512400.SS", "비철금속"), ("512980.SS", "미디어"), ("515050.SS", "5G 통신"), ("512720.SS", "컴퓨터")]
EU_IDX = [("^STOXX", "STOXX 유럽 600", 2), ("^STOXX50E", "유로스톡스 50", 2), ("^GDAXI", "독일 DAX", 2), ("^FCHI", "프랑스 CAC 40", 2), ("^FTSE", "영국 FTSE 100", 2), ("EURUSD=X", "달러/유로", 4)]
EU_PERF = [("^STOXX", "STOXX 유럽 600"), ("^STOXX50E", "유로스톡스 50"), ("^GDAXI", "독일 DAX"), ("^FCHI", "프랑스 CAC 40"), ("^FTSE", "영국 FTSE 100"), ("EURUSD=X", "달러/유로"), ("ASML.AS", "ASML"), ("SAP.DE", "SAP"), ("MC.PA", "LVMH"), ("NOVO-B.CO", "노보 노디스크")]
EU_SECTORS = [("EXV1.DE", "은행"), ("EXH5.DE", "보험"), ("EXH2.DE", "금융 서비스"), ("EXV3.DE", "기술"), ("EXV2.DE", "통신"), ("EXH6.DE", "미디어"), ("EXV4.DE", "헬스케어"), ("EXH4.DE", "산업재"), ("EXV8.DE", "건설·자재"),
              ("EXV5.DE", "자동차"), ("EXV7.DE", "화학"), ("EXV6.DE", "기초 자원"), ("EXH1.DE", "석유·가스"), ("EXH9.DE", "유틸리티"), ("EXH3.DE", "식음료"), ("EXH7.DE", "생활용품"), ("EXH8.DE", "소매"), ("EXV9.DE", "여행·레저"), ("EXI5.DE", "부동산")]

# ---------------------------------------------------------------- 이번 주 일정 (ForexFactory 주간 일정을 통화로 거른다) · 미 국채 경매 (TreasuryDirect 공개 API, 열쇠 없음) — 2026-10-11
FF_WEEK = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"  # 다음 주 파일(nextweek)은 없다 (404, 2026-10-11 확인). 몇 번 연달아 부르면 429를 주므로 30분 붙잡는다
CAL_CCY = {"kr": ("KRW",), "jp": ("JPY",), "cn": ("CNY",), "eu": ("EUR", "GBP", "CHF"), "us": ("USD",)}
WDAY = "월화수목금토일"


def ff_events():
    """이번 주의 일정 (일요일에는 지난 주 파일이 남아 있을 수 있다). 30분 붙잡음"""
    return memo("ff_events", 1800, lambda: get(FF_WEEK, timeout=10).json())


def week_panel(region):
    """그 지역 통화의 중요·보통 일정을 한국 시각으로. 지난 것은 앞에 ✓"""
    now, rows = datetime.now(KST), []
    for e in ff_events():
        if e.get("country") not in CAL_CCY[region] or e.get("impact") not in ("High", "Medium", "Holiday"): continue
        try: at = datetime.fromisoformat(e["date"]).astimezone(KST)
        except Exception: continue
        if at < now - timedelta(hours=12) or at > now + timedelta(days=8): continue
        level = {"High": "중요", "Medium": "보통", "Holiday": "휴일"}[e["impact"]]
        rows.append((at, {"name": f"{'✓ ' if at < now else ''}{WDAY[at.weekday()]} {at:%m/%d %H:%M} {e['title']}", "value": e.get("forecast") or ("휴장" if e["impact"] == "Holiday" else "–"),
                          "chg": f"이전 {e['previous']}" if e.get("previous") else "", "cls": "flat", "note": f"{level} · 한국 시각 · 예상 {e.get('forecast') or '–'} · 이전 {e.get('previous') or '–'}"}))
    rows.sort(key=lambda r: r[0])
    sub = "ForexFactory 주간 일정 · 중요·보통만 · 한국 시각" + (f" · {len(rows)}건" if rows else " · 이번 주에 잡힌 주요 일정이 없습니다")
    return {"kind": "rows", "sub": sub, "rows": [r for _, r in rows]}


TD_API = "https://www.treasurydirect.gov/TA_WS/securities/"
TYPE_KO = {"Bill": "단기 국채", "Note": "국채", "Bond": "장기 국채", "TIPS": "물가연동국채", "FRN": "변동금리채", "CMB": "현금관리채"}
term_ko = lambda term: str(term or "").replace("-Year", "년").replace("-Week", "주").replace("-Month", "개월").replace("-Day", "일")


def us_auctions(ctx):
    """위는 다가오는 경매(규모·재발행 여부), 아래는 최근 결과(낙찰 금리, 응찰률, 간접·직접·딜러 비중). 응찰률이 높을수록 수요가 좋다"""
    done = memo("td_auctioned", 1800, lambda: get(TD_API + "auctioned", timeout=15, params={"format": "json", "days": 45}).json())
    soon = memo("td_upcoming", 1800, lambda: get(TD_API + "upcoming", timeout=15, params={"format": "json"}).json())
    def bn(x):
        try: return float(x) / 1e9
        except (TypeError, ValueError): return None
    rows = []
    for a in soon[:12]:
        day, size = str(a.get("auctionDate") or "")[:10], bn(a.get("offeringAmount"))
        rows.append({"name": f"예정 {day[5:].replace('-', '/')} · {term_ko(a.get('securityTerm') or a.get('term'))} {TYPE_KO.get(a.get('securityType'), a.get('securityType') or '')}",
                     "value": f"${size:.0f}B" if size else "규모 미정", "chg": "재발행" if a.get("reopening") == "Yes" else "신규", "cls": "flat", "note": f"경매일 {day} · 발행일 {str(a.get('issueDate') or '')[:10]}"})
    seen = 0
    for a in done:
        if not a.get("bidToCoverRatio"): continue
        kind, term = a.get("securityType") or "", a.get("term") or a.get("securityTerm") or ""
        if kind == "Bill" and term not in ("4-Week", "13-Week", "26-Week", "52-Week"): continue  # 단기채는 대표 만기만
        try: rate, btc = float(a.get("highYield") or a.get("highInvestmentRate") or a.get("highDiscountRate")), float(a["bidToCoverRatio"])
        except (TypeError, ValueError): continue
        tot, ind, direct, dealer = (bn(a.get(k)) for k in ("totalAccepted", "indirectBidderAccepted", "directBidderAccepted", "primaryDealerAccepted"))
        share = lambda x: f"{x / tot * 100:.0f}%" if x is not None and tot else "–"
        day = str(a.get("auctionDate") or "")[:10]
        rows.append({"name": f"{day[5:].replace('-', '/')} · {term_ko(term)} {TYPE_KO.get(kind, kind)}", "value": f"{rate:.3f}%", "chg": f"응찰률 {btc:.2f}", "cls": "up" if btc >= 2.6 else "down" if btc < 2.3 else "flat",
                     "note": f"낙찰 금리 {rate:.3f}% · 응찰률 {btc:.2f}배 · 간접(해외 중앙은행 등) {share(ind)} · 직접 {share(direct)} · 프라이머리 딜러 {share(dealer)}" + (f" · 낙찰 ${tot:.0f}B" if tot else "")})
        seen += 1
        if seen >= 14: break
    return {"kind": "rows", "sub": "TreasuryDirect · 위는 다가오는 경매, 아래는 최근 결과 · 응찰률 2.6 이상 초록, 2.3 아래 빨강", "rows": rows}


REGIONS = {
    "us": {"name": "미국", "note": "", "symbols": [],
           "panels": [("auctions", "미 국채 경매", 2, us_auctions), ("week", "이번 주 일정", 2, lambda ctx: week_panel("us"))]},
    "kr": {"name": "한국", "note": "지수·환율·종목·수급·업종은 네이버 실시간(장중 3초마다 갱신), 금리·지표는 한국은행 ECOS(금리는 하루 한 번). 변동성 지수(VKOSPI)와 금리 전망 확률은 무료 자료가 없어 뺐습니다",
           "symbols": [s for s, *_ in KR_IDX] + [s for s, _ in KR_PERF],
           "panels": [("market", "시장", 2, kr_market), ("week", "이번 주 일정", 2, lambda ctx: week_panel("kr")), ("flow", "수급 · 시장 폭", 2, kr_flow), ("curve", "국고채 금리 곡선", 2, kr_curve),
                      ("cards", "경제지표", 6, kr_cards), ("rates", "금리", 2, kr_rate_rows), ("perf", "자산 성적", 2, kr_perf), ("sectors", "업종 등락", 2, kr_sectors)]},
    "jp": {"name": "일본", "note": "지수·종목·업종 ETF는 Yahoo 일봉, 엔/달러는 Yahoo 시세, 국채 금리와 일본은행 자산은 재무성과 FRED 자료입니다.",
           "symbols": [s for s, *_ in JP_IDX] + [s for s, _ in JP_PERF] + [s for s, _ in JP_SECTORS],
           "panels": [("market", "시장", 2, lambda ctx: live_market("jp", ctx)), ("week", "이번 주 일정", 2, lambda ctx: week_panel("jp")), ("curve", "국채 금리 곡선", 2, jp_curve), ("rates", "금리", 2, jp_rate_rows),
                      ("cards", "경제지표", 6, jp_cards), ("perf", "자산 성적", 3, lambda ctx: live_perf("jp", ctx)), ("sectors", "업종 성적", 3, lambda ctx: live_sectors("jp", ctx, JP_SECTORS, "TOPIX-17 업종 ETF · 막대는 1일"))]},
    "cn": {"name": "중국", "note": "지수·종목·업종 ETF는 Yahoo 일봉, 위안/달러는 Yahoo 역외 위안화 시세입니다. 게시본에서 이스트머니 웹 수집은 꺼져 있습니다.",
           "symbols": [s for s, *_ in CN_IDX] + [s for s, _ in CN_PERF] + [s for s, _ in CN_SECTORS],
           "panels": [("market", "시장", 2, lambda ctx: live_market("cn", ctx)), ("week", "이번 주 일정", 2, lambda ctx: week_panel("cn")), ("perf", "자산 성적", 3, lambda ctx: live_perf("cn", ctx)), ("sectors", "업종 성적", 3, lambda ctx: sector_panel(ctx["px"], CN_SECTORS, "상하이 상장 업종 ETF · 막대는 1일"))]},
    "eu": {"name": "유럽", "note": "지수·종목·업종 ETF는 Yahoo 일봉, 달러/유로는 Yahoo 시세, 금리·정책금리는 유럽중앙은행, 실업률·성장률은 Eurostat 자료입니다.",
           "symbols": [s for s, *_ in EU_IDX] + [s for s, _ in EU_PERF] + [s for s, _ in EU_SECTORS],
           "panels": [("market", "시장", 2, lambda ctx: live_market("eu", ctx)), ("week", "이번 주 일정", 2, lambda ctx: week_panel("eu")), ("curve", "국채 금리 곡선", 2, eu_curve), ("rates", "금리", 2, eu_rate_rows),
                      ("cards", "경제지표", 6, eu_cards), ("perf", "자산 성적", 3, lambda ctx: live_perf("eu", ctx)), ("sectors", "업종 성적", 3, lambda ctx: sector_panel(ctx["px"], EU_SECTORS, "STOXX 유럽 600 업종 ETF · 막대는 1일"))]},
    "crypto": {"name": "크립토", "note": "코인게코 · 디파이라마 · 바이낸스 선물 · 데리비트 · 업비트 · 코인베이스",
               "symbols": ["KRW=X"],
               # 칸 순서 (한 줄에 세 칸): 2026-10-12 사용자 요청으로 왼쪽 단(공포·탐욕 위, 선물·옵션 아래)과 오른쪽 단(부문별 등락 위, ETF 자금 흐름 아래)을 통째로 좌우 바꿨다
               "panels": [("cards", "시장 요약", 6, crypto_cards), ("sectors", "부문별 등락", 2, crypto_sectors), ("perf", "코인 성적", 2, crypto_perf), ("gauge", "공포 · 탐욕 지수", 2, crypto_gauge),
                          ("premium", "프리미엄 · 네트워크", 2, crypto_premium), ("deriv", "선물 · 옵션", 2, crypto_deriv)]},
}


LAST_CTX = {}  # 지역 -> 마지막으로 받은 Yahoo 일별 종가 (한국의 실시간 칸이 흐름 그림과 실현 변동성에 다시 쓴다)


def build(region):
    spec = REGIONS[region]
    try: px = closes(spec["symbols"], "5d" if region == "crypto" else "1y") if spec["symbols"] else {}
    except Exception as e:
        px = {}
        print(f"[regions] {region} 시세 실패: {type(e).__name__}: {str(e)[:80]}")
    ctx = LAST_CTX[region] = {"px": px}

    def run(item):
        pid, title, width, fn = item
        try: panel = fn(ctx)
        except Exception as e:
            panel = {"kind": "error", "error": f"{type(e).__name__}: {e}"[:160]}
            print(f"[regions] {region}/{pid} 실패: {panel['error']}")
        return {"id": pid, "title": title, "w": width, **panel}

    with ThreadPoolExecutor(max_workers=6) as pool: panels = list(pool.map(run, spec["panels"]))
    if all(p["kind"] == "error" for p in panels): raise RuntimeError("모든 칸을 받지 못함: " + panels[0]["error"])
    return {"region": region, "name": spec["name"], "note": spec["note"], "ts": time.time(), "panels": panels}


CACHES = {}
LIVE = {"lock": threading.Lock()}  # 지역 -> (만든 때, 장중에 바뀌는 칸들)
LIVE_FN = {"kr": kr_live, "jp": lambda ctx: region_live("jp", ctx), "cn": lambda ctx: region_live("cn", ctx), "eu": lambda ctx: region_live("eu", ctx)}


@router.get("/{name}/live")
def get_region_live(name: str):
    """그 지역 화면을 보고 있는 동안 화면이 몇 초마다 부른다. 장이 열려 있으면 한국 3초·그 밖 5초, 닫혀 있으면 30초 동안은 만들어 둔 것을 그대로 준다 (보는 사람이 여럿이어도 출처로는 한 번만 간다)"""
    if name not in LIVE_FN: raise HTTPException(status_code=404, detail="장중 값이 없는 지역입니다")
    with LIVE["lock"]:
        hit = LIVE.get(name)
        if hit and time.time() - hit[0] < ((3 if name == "kr" else 5) if hit[1]["open"] else 30): return hit[1]
        if name not in LAST_CTX: get_region(name)  # 60일 흐름·실현 변동성에 쓰는 일별 종가가 아직 없으면 한 번 만든다
        data = LIVE_FN[name](LAST_CTX.get(name) or {"px": {}})
        LIVE[name] = (time.time(), data)
        return data


@router.get("/{name}")
def get_region(name: str):
    if name not in REGIONS: raise HTTPException(status_code=404, detail="없는 지역입니다")
    cache = CACHES.get(name) or CACHES.setdefault(name, M().Cache("매크로 " + REGIONS[name]["name"], lambda: build(name), 300))
    data = cache.get()
    if not data: raise HTTPException(status_code=503, detail="자료를 받지 못했습니다" + (f" ({cache.error})" if cache.error else ""))
    return data
