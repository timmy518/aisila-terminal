"""시장 대시보드(P1) 데이터 API: 시세, 섹터, 공포·탐욕, 경제일정, 뉴스.

외부 호출은 모두 캐시를 거친다. 화면을 보는 사람이 없으면 외부 요청도 나가지 않는다.
"""
import calendar
import csv
import hashlib
import html
import io
import json
import math
import os
import random
import re
import threading
import time
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote, urlparse

import requests
from bs4 import BeautifulSoup
from fastapi import APIRouter, Body, HTTPException
from requests.adapters import HTTPAdapter

import secret_vault

router = APIRouter(prefix="/api/mkt")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
    "Accept": "application/json, application/rss+xml, text/xml, */*",
}
KST = timezone(timedelta(hours=9))
SESSION = requests.Session()  # 연결을 재사용해서 짧은 주기 갱신을 빠르게
SESSION.headers.update(HEADERS)
# 뉴스 매체가 많아서 호스트별 연결을 넉넉히 유지한다. 상대가 먼저 끊은 연결을 재사용하다 실패하면 한 번 다시 시도
SESSION.mount("https://", HTTPAdapter(pool_connections=256, pool_maxsize=8, max_retries=1))


class Cache:
    """TTL 캐시. 만료된 뒤 첫 요청이 직접 갱신한다. 실패하면 기존 값을 돌려주고 재시도 간격을 늘린다."""

    def __init__(self, name, loader, ttl, keep=None):
        self.name, self.loader = name, loader
        self.ttl = ttl if callable(ttl) else (lambda: ttl)
        self.data, self.ts, self.tried, self.wait, self.error = None, 0.0, 0.0, 0, None
        self.lock = threading.Lock()
        # keep = 파일 이름: 받은 값을 디스크에 남겨 두고, 재시작 뒤 출처가 막혀 있어도 그 값을 쓴다 (2026-10-22 — FRED 점검 중 재시작으로 미국 매크로 네 칸이 비었다)
        # saved = 지금 값이 디스크에서 꺼낸 묵은 값이면 그 값을 받은 시각 (새로 받으면 None)
        self.keep, self.saved = keep, None
        if keep:
            try:
                with open(os.path.join(KEEP_DIR, keep), encoding="utf-8") as f: j = json.load(f)
                self.data, self.saved = j["data"], j["ts"]  # ts는 0으로 둬 첫 요청 때 새로 받아 본다
            except (OSError, ValueError, KeyError, TypeError): pass

    def _load(self):
        try:
            self.data, self.ts, self.wait, self.error = self.loader(), time.time(), 0, None
            self.saved = None
            if self.keep:
                try:
                    os.makedirs(KEEP_DIR, exist_ok=True)
                    tmp = os.path.join(KEEP_DIR, self.keep + ".tmp")
                    with open(tmp, "w", encoding="utf-8") as f: json.dump({"ts": self.ts, "data": self.data}, f, ensure_ascii=False)
                    os.replace(tmp, os.path.join(KEEP_DIR, self.keep))
                except (OSError, TypeError, ValueError) as e: print(f"[market] {self.name} 저장 실패: {e}")
        except Exception as e:
            self.wait = min(max(self.wait * 2, 10), 300)  # 차단당하지 않게 10초에서 최대 5분까지 늘린다
            self.error = f"{type(e).__name__}: {e}"
            print(f"[market] {self.name} 갱신 실패: {self.error}")
        self.tried = time.time()

    def stale(self):
        """화면에 알릴 것: 새로 받지 못하고 있으면 {error, saved(디스크 값을 받은 시각 or None)} · 괜찮으면 None"""
        if not self.error: return None
        return {"error": self.error.split(": ", 1)[-1], "saved": self.saved if self.saved is not None else (self.ts or None)}

    def get(self):
        if time.time() - self.ts > self.ttl():
            with self.lock:  # 요청이 겹쳐도 갱신은 한 번만
                now = time.time()
                if now - self.ts > self.ttl() and now - self.tried >= self.wait: self._load()
        return self.data


# ---------------------------------------------------------------- 시세 (Yahoo)

# kind: fx4 = 소수 4자리 환율, yield = 금리(등락을 bp로 표시)
MARKETS = [
    ("주요 지수", [("^GSPC", "S&P 500", ""), ("^NDX", "나스닥 100", ""), ("^DJI", "다우", ""), ("^RUT", "러셀 2K", ""),
               ("^SOX", "SOX 반도체", ""), ("^KS11", "코스피", ""), ("^KQ11", "코스닥", "")]),
    ("인기 종목", [("AAPL", "애플", ""), ("MSFT", "마이크로소프트", ""), ("NVDA", "엔비디아", ""), ("AMZN", "아마존", ""),
               ("GOOGL", "구글", ""), ("META", "메타", ""), ("TSLA", "테슬라", "")]),
    ("주요 자산", [("GC=F", "금", ""), ("BTC-USD", "비트코인", ""), ("CL=F", "WTI 유가", ""), ("NG=F", "천연가스", "")]),
    ("달러 · 채권", [("DX-Y.NYB", "달러지수", ""), ("^TNX", "미 10년물", "yield"), ("2YY=F", "미 2년물", "yield")]),
    ("계량기", [("HYG", "하이일드", ""), ("^VIX", "VIX", "")]),
    ("환율", [("KRW=X", "달러/원", ""), ("EURUSD=X", "유로/달러", "fx4"), ("JPY=X", "달러/엔", ""),
            ("GBPUSD=X", "파운드/달러", "fx4"), ("CNH=X", "달러/역외위안", "fx4")]),
    ("암호화폐", [("ETH-USD", "이더리움", ""), ("SOL-USD", "솔라나", ""), ("XRP-USD", "XRP", "fx4"), ("BNB-USD", "BNB", "")]),
]
ALL_SYMBOLS = [sym for _, items in MARKETS for sym, _, _ in items]

# weight는 히트맵 칸 크기용 S&P 500 섹터 비중 근사치
SECTORS = [("XLK", "기술", 33), ("XLF", "금융", 13), ("XLC", "커뮤니케이션", 10), ("XLY", "경기소비재", 10),
           ("XLV", "헬스케어", 9), ("XLI", "산업재", 8), ("XLP", "필수소비재", 5), ("XLE", "에너지", 3),
           ("XLU", "유틸리티", 3), ("XLB", "소재", 2), ("XLRE", "리츠·부동산", 2)]


def yahoo_spark(symbols, rng, interval):
    def fetch(chunk):
        url = f"https://query1.finance.yahoo.com/v8/finance/spark?symbols={quote(','.join(chunk), safe=',')}&range={rng}&interval={interval}"
        res = SESSION.get(url, timeout=8)
        res.raise_for_status()
        return res.json()

    chunks = [symbols[i:i + 20] for i in range(0, len(symbols), 20)]  # 한 번에 20종목까지만 받아준다
    out = {}
    with ThreadPoolExecutor(max_workers=min(len(chunks), 6)) as pool:
        for part in pool.map(fetch, chunks): out.update(part)
    return out


def quote_ttl():
    """시세 갱신 주기(초). 주말에는 크립토 말고는 움직이지 않으므로 느리게 돈다."""
    utc = datetime.now(timezone.utc)
    weekend = utc.weekday() == 5 or (utc.weekday() == 6 and utc.hour < 21)  # 금요일 마감 ~ 일요일 선물 개장 (UTC 근사)
    return 60 if weekend else 10


def _closes(v):
    return [c for c in (v.get("close") or []) if c is not None]


def _thin(vals, n=60):
    """스파크라인용으로 점 개수를 줄인다 (마지막 값은 유지)."""
    if len(vals) <= n: return vals
    step = len(vals) / n
    return [vals[int(i * step)] for i in range(n)] + [vals[-1]]


def load_quotes():
    out = {}
    for sym, v in yahoo_spark(ALL_SYMBOLS, "1d", "5m").items():
        closes = _closes(v)
        out[sym] = {
            "price": v.get("fulldayPrice") or (closes[-1] if closes else None),
            "prev": v.get("previousClose") or v.get("chartPreviousClose"),
            "spark": _thin(closes),
        }
    return out


def load_daily():
    return {sym: _thin(_closes(v)) for sym, v in yahoo_spark(ALL_SYMBOLS, "3mo", "1d").items()}


def load_weekly():
    return {sym: _thin(_closes(v)) for sym, v in yahoo_spark(ALL_SYMBOLS, "1y", "1wk").items()}


def load_sectors():
    raw = yahoo_spark([s[0] for s in SECTORS], "3mo", "1d")
    rows = []
    for sym, name, weight in SECTORS:
        c = _closes(raw.get(sym, {}))
        if len(c) < 2: continue
        chg = lambda n: round((c[-1] / c[-1 - n] - 1) * 100, 2) if len(c) > n else None
        rows.append({"sym": sym, "name": name, "weight": weight, "d1": chg(1), "d5": chg(5), "d20": chg(20)})
    if not rows: raise RuntimeError("섹터 시세 없음")
    return rows


# ---------------------------------------------------------------- 시장 지도 (S&P 500 종목별)

SECTOR_KO = {"Information Technology": "기술", "Financials": "금융", "Communication Services": "커뮤니케이션",
             "Consumer Discretionary": "경기소비재", "Health Care": "헬스케어", "Industrials": "산업재",
             "Consumer Staples": "필수소비재", "Energy": "에너지", "Utilities": "유틸리티", "Materials": "소재",
             "Real Estate": "리츠·부동산"}
SPY_HOLDINGS = "https://www.ssga.com/us/en/intermediary/library-content/products/fund-data/etfs/us/holdings-daily-us-en-spy.xlsx"
# 게시용에서 웹 자동 수집 중지
# SP500_WIKI = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"


def _xlsx_rows(content):
    """xlsx 첫 시트를 행 목록으로 읽는다. xlsx는 XML을 묶은 zip이라 별도 패키지 없이 읽을 수 있다."""
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    book = zipfile.ZipFile(io.BytesIO(content))
    shared = ["".join(t.text or "" for t in si.iter(ns + "t")) for si in ET.fromstring(book.read("xl/sharedStrings.xml")).iter(ns + "si")]
    rows = []
    for row in ET.fromstring(book.read("xl/worksheets/sheet1.xml")).iter(ns + "row"):
        cells = {}
        for c in row.iter(ns + "c"):
            col = 0
            for ch in re.match(r"[A-Z]*", c.get("r", "")).group(): col = col * 26 + ord(ch) - 64  # "C7" -> 3번째 열
            v = c.find(ns + "v")
            if v is not None: cells[col - 1 if col else len(cells)] = shared[int(v.text)] if c.get("t") == "s" else v.text
        rows.append([cells.get(i, "") for i in range(max(cells) + 1)] if cells else [])
    return rows


def ticker_key(ticker):
    """BRK.B, BRK-B, BRK/B, BRKB를 같은 종목으로 맞춘다."""
    return re.sub(r"[^A-Z0-9]", "", ticker.upper())


def load_constituents():
    """S&P 500 구성 종목. SPY 보유 내역의 종목과 비중을 쓴다."""

    res = SESSION.get(SPY_HOLDINGS, timeout=15)
    res.raise_for_status()
    rows = _xlsx_rows(res.content)
    head = next(i for i, r in enumerate(rows) if "Ticker" in r and "Weight" in r)
    # 게시용에서 웹 자동 수집 중지
    # ti, wi = rows[head].index("Ticker"), rows[head].index("Weight")
    # weights = {}
    # for r in rows[head + 1:]:
    #     try: weights[ticker_key(r[ti])] = float(r[wi])
    #     except (IndexError, ValueError): continue

    # res = SESSION.get(SP500_WIKI, timeout=15)
    # res.raise_for_status()
    # stocks = []
    # for tr in BeautifulSoup(res.text, "lxml").find("table", id="constituents").find_all("tr")[1:]:
    #     td = [c.get_text(strip=True) for c in tr.find_all("td")]
    #     if len(td) < 4 or td[2] not in SECTOR_KO: continue
    #     weight = weights.get(ticker_key(td[0]))
    #     if weight: stocks.append({"sym": td[0].replace(".", "-"), "name": td[1], "sector": SECTOR_KO[td[2]], "ind": td[3], "w": weight})
    # 공식 SPY 보유 내역의 정보만 사용한다. 세부 업종은 추정하지 않는다.
    columns = {title.strip(): i for i, title in enumerate(rows[head])}
    stocks = []
    for row in rows[head + 1:]:
        def field(name):
            i = columns.get(name)
            return row[i].strip() if i is not None and i < len(row) else ""
        symbol = field("Ticker").replace(".", "-").replace("/", "-")
        if not re.fullmatch(r"[A-Z]{1,6}(?:-[A-Z])?", symbol): continue
        sector = field("Sector")
        if symbol in ("USD", "CASH") or "cash" in sector.lower(): continue
        try: weight = float(field("Weight"))
        except ValueError: continue
        if weight > 0:
            stocks.append({"sym": symbol, "name": field("Name") or symbol,
                           "sector": SECTOR_KO.get(sector, sector or "미분류"),
                           "ind": "세부 업종 미제공", "w": weight})
    if len(stocks) < 400: raise RuntimeError(f"구성 종목 매칭 부족: {len(stocks)}개")
    return stocks


def load_map():
    stocks = CONSTITUENTS.get()
    if not stocks: raise RuntimeError("구성 종목 없음")
    raw = yahoo_spark([s["sym"] for s in stocks], "3mo", "1d")
    rows = []
    for s in stocks:
        c = _closes(raw.get(s["sym"], {}))
        if len(c) < 2: continue
        chg = lambda n: round((c[-1] / c[-1 - n] - 1) * 100, 2) if len(c) > n else None
        rows.append({**s, "price": c[-1], "d1": chg(1), "d5": chg(5), "d20": chg(20)})
    if len(rows) < 300: raise RuntimeError(f"종목 시세 부족: {len(rows)}개")
    return rows


def map_ttl():
    """지도 갱신 주기(초). 일봉 기준이라 미국 정규장이 열린 동안에만 자주 돈다."""
    utc = datetime.now(timezone.utc)
    in_session = utc.weekday() < 5 and 13 * 60 <= utc.hour * 60 + utc.minute <= 21 * 60 + 30  # 서머타임과 무관하게 정규장을 덮는 범위
    return 120 if in_session else 1800


# ---------------------------------------------------------------- 미국주식 체결 테이프 (예비 경로)

# 화면은 Yahoo 실시간 스트림을 브라우저에서 직접 받는다. 스트림이 조용할 때만 이 경로를 몇 초 간격으로 조회한다.
# 종목 -> 구글 파이낸스 거래소 코드. terminal.html의 TAPE_STOCKS와 같은 목록이어야 한다
TAPE_STOCKS = {
    "NVDA": "NASDAQ", "AAPL": "NASDAQ", "MSFT": "NASDAQ", "AMZN": "NASDAQ", "GOOGL": "NASDAQ", "META": "NASDAQ", "AVGO": "NASDAQ",
    "TSLA": "NASDAQ", "BRK-B": "NYSE", "LLY": "NYSE", "JPM": "NYSE", "V": "NYSE", "WMT": "NASDAQ", "XOM": "NYSE", "ORCL": "NYSE",
    "NFLX": "NASDAQ", "COST": "NASDAQ", "AMD": "NASDAQ", "PLTR": "NASDAQ", "MU": "NASDAQ", "INTC": "NASDAQ", "CRM": "NYSE",
    "QCOM": "NASDAQ", "BAC": "NYSE", "KO": "NYSE", "DIS": "NYSE", "UBER": "NYSE", "COIN": "NASDAQ", "HOOD": "NASDAQ",
    "MSTR": "NASDAQ", "TSM": "NYSE", "ARM": "NASDAQ", "SMCI": "NASDAQ", "SOFI": "NASDAQ", "IONQ": "NYSE", "RKLB": "NASDAQ",
    "SPY": "NYSEARCA", "QQQ": "NASDAQ", "TQQQ": "NASDAQ", "SOXL": "NYSEARCA",
}
TAPE_STATE = {"source": "yahoo"}

# 국내 체결 테이프 (10-28 사용자 "국내 주요주식들 체결현황을 보여주게끔"): 10-28 시가총액 순 코스피 1~32위 + 코스닥 1~4위 + KODEX 4. terminal.html 의 TAPE_STOCKS_KR 과 같은 목록이어야 한다.
# 화면이 국내 테이프를 볼 때만(/trades?tape=kr — 60초) 시세 줄(_watched)에 넣어 토스 국내 체결 웹소켓(trade:kr, 호출 한도 밖)과 네이버 2초 조회가 받는다
TAPE_STOCKS_KR = {
    "069500.KS": "KODEX 200", "122630.KS": "KODEX 레버리지", "252670.KS": "KODEX 200선물인버스2X", "229200.KS": "KODEX 코스닥150",
    "005930.KS": "삼성전자", "000660.KS": "SK하이닉스", "402340.KS": "SK스퀘어", "009150.KS": "삼성전기", "042700.KS": "한미반도체",
    "373220.KS": "LG에너지솔루션", "006400.KS": "삼성SDI", "086520.KQ": "에코프로", "247540.KQ": "에코프로비엠",
    "005380.KS": "현대차", "000270.KS": "기아", "012330.KS": "현대모비스",
    "207940.KS": "삼성바이오로직스", "068270.KS": "셀트리온", "196170.KQ": "알테오젠",
    "105560.KS": "KB금융", "055550.KS": "신한지주", "086790.KS": "하나금융지주", "316140.KS": "우리금융지주", "138040.KS": "메리츠금융지주", "032830.KS": "삼성생명", "000810.KS": "삼성화재",
    "329180.KS": "HD현대중공업", "012450.KS": "한화에어로스페이스", "034020.KS": "두산에너빌리티", "010120.KS": "LS ELECTRIC",
    "035420.KS": "NAVER", "277810.KQ": "레인보우로보틱스",
    "005490.KS": "POSCO홀딩스", "010130.KS": "고려아연", "096770.KS": "SK이노베이션", "011200.KS": "HMM",
    "028260.KS": "삼성물산", "034730.KS": "SK", "066570.KS": "LG전자", "033780.KS": "KT&G",
}


def _tape_google():
    # 게시용에서 웹 자동 수집 중지
    # """구글 파이낸스 화면이 쓰는 일괄 조회로 전 종목을 한 번에 받는다 (비공식 경로)."""
    # pairs = [[None, [sym.replace("-", "."), exchange]] for sym, exchange in TAPE_STOCKS.items()]
    # form = {"f.req": json.dumps([[["xh8wxf", json.dumps([pairs, 1]), None, "generic"]]])}
    # res = SESSION.post("https://www.google.com/finance/_/GoogleFinanceUi/data/batchexecute?rpcids=xh8wxf&hl=en", data=form, timeout=6)
    # res.raise_for_status()
    # line = next(l for l in res.text.splitlines() if l.startswith("[["))
    # rows = []
    # for entry in json.loads(json.loads(line)[0][2])[0]:
    #     item = entry[0] if isinstance(entry[0], list) else entry
    #     extended = item[16][0] if len(item) > 16 and item[16] else None  # 프리마켓·애프터마켓 가격
    #     rows.append({"sym": item[1][0].replace(".", "-"), "price": item[5][0], "ext": extended, "prev": item[7]})
    # if len(rows) < len(TAPE_STOCKS) // 2: raise RuntimeError(f"구글 응답 종목 부족: {len(rows)}개")
    # return rows
    return []


def _tape_yahoo():
    rows = []
    for sym, v in yahoo_spark(list(TAPE_STOCKS), "1d", "5m").items():
        closes = _closes(v)
        price = v.get("fulldayPrice") or (closes[-1] if closes else None)
        if price: rows.append({"sym": sym, "price": price, "ext": None, "prev": v.get("previousClose") or v.get("chartPreviousClose")})
    if not rows: raise RuntimeError("Yahoo 응답 종목 없음")
    return rows


def load_tape():
    # 게시용에서 웹 자동 수집 중지
    # """구글이 되면 구글, 안 되면 Yahoo 시세 조회로 받는다. 구글이 실패하면 5분 동안은 다시 찔러보지 않는다."""
    # if time.time() >= TAPE_STATE["google_retry_at"]:
    #     try:
    #         rows = _tape_google()
    #         TAPE_STATE["source"] = "google"
    #         return {"source": "google", "rows": rows}
    #     except Exception as e:
    #         TAPE_STATE["google_retry_at"] = time.time() + 300
    #         print(f"[market] 구글 파이낸스 조회 실패, Yahoo로 전환: {e}")
    TAPE_STATE["source"] = "yahoo"
    return {"source": "yahoo", "rows": _tape_yahoo()}


def load_tape_kr():
    """국내 체결 테이프의 기준값 (토스는 부르지 않는다 — 네이버 실시간 시세 한 번에 40종목): 지금 가격 · 전일 종가(= 현재가 − 전일 대비, 부호 있음) ·
    오늘 국내 장이 열렸나(마지막 체결이 서울 날짜로 오늘인 종목이 있나 — 휴장일이면 화면이 국내 대신 크립토를 띄운다)"""
    codes = {sym[:6]: sym for sym in TAPE_STOCKS_KR}
    res = SESSION.get("https://polling.finance.naver.com/api/realtime/domestic/stock/" + ",".join(codes), headers={"Referer": "https://m.stock.naver.com/"}, timeout=8)
    res.raise_for_status()
    today, rows, opened = (datetime.now(timezone.utc) + timedelta(hours=9)).strftime("%Y-%m-%d"), [], False
    for d in res.json().get("datas") or []:
        sym = codes.get(d.get("itemCode"))
        try: price, change = float(d.get("closePriceRaw") or 0), float(d.get("compareToPreviousClosePriceRaw") or 0)
        except (TypeError, ValueError): continue
        if not sym or not price: continue
        rows.append({"sym": sym, "price": price, "prev": price - change})
        if str(d.get("localTradedAt") or "").startswith(today): opened = True
    if not rows: raise RuntimeError("네이버 국내 시세 응답 종목 없음")
    return {"source": "naver", "rows": rows, "open_today": opened, "ts": time.time()}  # ts: 이 값(open_today 포함)을 셈한 시각 — 받기에 실패하면 캐시가 옛 값을 그대로 주므로 언제 것인지 알 수 있게


# ---------------------------------------------------------------- 매크로 (P3): 경제지표, 금리 전망, 계량기

PLAIN_UA = {"User-Agent": "python-requests"}  # FRED와 연준은 브라우저인 척하는 요청을 붙잡아 두므로 꾸미지 않은 UA로 보낸다

# 묶음마다 (FRED 시리즈, 이름, 변환, 단위, 소수 자리, 나눌 값).
# 변환 — level: 값 그대로 / yoy: 전년 동월비 % / mom: 전월비 % / diff: 전월 대비 증감
INDICATOR_GROUPS = [
    ("main", "주요", [
        ("UNRATE", "실업률", "level", "%", 1, 1),
        ("PAYEMS", "비농업 고용", "diff", "K", 0, 1),
        ("CPIAUCSL", "소비자물가 CPI", "yoy", "%", 1, 1),
        ("CPILFESL", "근원 CPI", "yoy", "%", 1, 1),
        ("PCEPILFE", "근원 PCE", "yoy", "%", 1, 1),
        ("PPIFIS", "생산자물가 PPI", "yoy", "%", 1, 1),
        ("RSAFS", "소매판매", "mom", "%", 1, 1),
        ("INDPRO", "산업생산", "mom", "%", 1, 1),
        ("A191RL1Q225SBEA", "실질 GDP (연율)", "level", "%", 1, 1),
        ("UMCSENT", "미시간 소비심리", "level", "", 1, 1),
    ]),
    ("jobs", "고용", [
        ("PAYEMS", "비농업 고용", "diff", "K", 0, 1),
        ("UNRATE", "실업률", "level", "%", 1, 1),
        ("U6RATE", "광의 실업률 (U-6)", "level", "%", 1, 1),
        ("CIVPART", "경제활동참가율", "level", "%", 1, 1),
        ("CES0500000003", "시간당 임금", "yoy", "%", 1, 1),
        ("AWHAETP", "주당 근로시간", "level", "시간", 1, 1),
        ("JTSJOL", "구인 건수", "level", "M", 2, 1000),
        ("JTSQUR", "자발적 퇴사율", "level", "%", 1, 1),
        ("ICSA", "신규 실업수당 청구", "level", "K", 0, 1000),
        ("CCSA", "계속 실업수당 청구", "level", "K", 0, 1000),
    ]),
    ("prices", "물가", [
        ("CPIAUCSL", "소비자물가 CPI", "yoy", "%", 1, 1),
        ("CPILFESL", "근원 CPI", "yoy", "%", 1, 1),
        ("CUSR0000SAH1", "주거비", "yoy", "%", 1, 1),
        ("CPIENGSL", "에너지", "yoy", "%", 1, 1),
        ("CPIUFDSL", "식품", "yoy", "%", 1, 1),
        ("CUSR0000SACL1E", "근원 상품", "yoy", "%", 1, 1),
        ("CUSR0000SASLE", "근원 서비스", "yoy", "%", 1, 1),
        ("PCEPILFE", "근원 PCE", "yoy", "%", 1, 1),
        ("PPIFIS", "생산자물가 PPI", "yoy", "%", 1, 1),
        ("MICH", "기대인플레이션 (1년)", "level", "%", 1, 1),
    ]),
]
FRED_EXTRA =["DFEDTARL", "DFEDTARU", "DFF", "BAMLH0A0HYM2"]  # 기준금리 목표 범위 하단·상단, 실효 연방기금금리, 하이일드 스프레드


class FredDown(RuntimeError): pass  # FRED가 점검 안내 등 웹페이지를 돌려줌 — '자료 부족'과 구분해 화면에 알린다


def fred_series(ids, start=None):
    """FRED 시리즈 여러 개를 키 없이 CSV로 받는다. start(YYYY-MM-DD)를 주면 그 뒤만 받는다. 반환: {시리즈: [(날짜, 값), ...]}"""
    def fetch(chunk):
        url = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + ",".join(chunk)
        if start: url += "&cosd=" + ",".join([start] * len(chunk))  # 시작일은 시리즈마다 따로 줘야 먹는다
        res = requests.get(url, headers=PLAIN_UA, timeout=25)
        res.raise_for_status()
        if res.content[:2] != b"PK" and (res.text.lstrip()[:1] == "<" or "html" in (res.headers.get("content-type") or "")):  # 자료 대신 웹페이지 (10-22: 200으로 'Site Maintenance' 안내를 돌려줬다)
            raise FredDown("FRED 점검 중" if re.search(r"maintenance", res.text, re.I) else "FRED가 자료 대신 웹페이지를 돌려줌")
        if res.content[:2] != b"PK": return [res.text]
        book = zipfile.ZipFile(io.BytesIO(res.content))  # 주기(월·분기·일)가 섞이면 주기별 CSV를 묶은 zip으로 온다
        return [book.read(name).decode("utf-8") for name in book.namelist() if name.endswith(".csv")]

    out = {sid: [] for sid in ids}
    chunks = [ids[i:i + 10] for i in range(0, len(ids), 10)]  # 한 번에 12개까지만 담아준다
    with ThreadPoolExecutor(max_workers=len(chunks)) as pool:
        texts = [text for part in pool.map(fetch, chunks) for text in part]
    for text in texts:
        lines = text.splitlines()
        columns = lines[0].split(",")[1:]
        for line in lines[1:]:
            cells = line.split(",")
            for sid, cell in zip(columns, cells[1:]):
                try: out[sid].append((cells[0], float(cell)))
                except (ValueError, KeyError): continue  # 값이 없는 칸은 비어 있거나 "."
    return out


def _transform(obs, mode):
    if mode == "yoy":  # 발표가 빠진 달이 있어도 어긋나지 않게 날짜로 1년 전 값을 찾는다
        by_date = dict(obs)
        year_ago = lambda d: by_date.get(f"{int(d[:4]) - 1}{d[4:]}")
        return [(d, round((v / year_ago(d) - 1) * 100, 1)) for d, v in obs if year_ago(d)]
    if mode == "mom": return [(d, round((v / obs[i][1] - 1) * 100, 1)) for i, (d, v) in enumerate(obs[1:])]
    if mode == "diff": return [(d, round(v - obs[i][1])) for i, (d, v) in enumerate(obs[1:])]
    return obs


def load_indicators():
    start = (datetime.now(timezone.utc) - timedelta(days=1300)).strftime("%Y-%m-%d")  # 전년비 2년 치를 그리려면 3년 넘게 필요
    ids = list(dict.fromkeys([item[0] for _, _, items in INDICATOR_GROUPS for item in items] + FRED_EXTRA))
    data = fred_series(ids, start)

    groups = []
    for key, title, items in INDICATOR_GROUPS:
        cards = []
        for sid, name, mode, unit, digits, scale in items:
            vals = [(d, round(v / scale, digits)) for d, v in _transform(data[sid], mode)][-24:]
            if len(vals) < 2: continue
            gap = (datetime.fromisoformat(vals[-1][0]) - datetime.fromisoformat(vals[-2][0])).days
            cards.append({"id": sid, "name": name, "unit": unit, "digits": digits, "signed": mode == "diff",
                          "freq": "q" if gap > 80 else "w" if gap < 10 else "m",  # 분기·주간·월간 (기준 시점 표기에 쓴다)
                          "date": vals[-1][0], "value": vals[-1][1], "prev": vals[-2][1], "spark": [v for _, v in vals]})
        groups.append({"key": key, "name": title, "cards": cards})
    if not groups[0]["cards"]: raise RuntimeError("경제지표를 받지 못함")
    last = lambda sid, back=1: data[sid][-back][1] if len(data[sid]) >= back else None
    return {"groups": groups, "target": [last("DFEDTARL"), last("DFEDTARU")], "effr": last("DFF"),
            "hy_spread": last("BAMLH0A0HYM2"), "hy_spread_prev": last("BAMLH0A0HYM2", 21)}


# 연준 2026-11-12 수정 잠정 일정에서 금리 결정 예정일만 기록했다.
# https://www.federalreserve.gov/newsevents/pressreleases/monetary20261112a.htm
# 2027년 10월은 전략 회의. 2028년은 1월까지만 발표됐다. 일정이 바뀌면 수동 갱신한다.
FOMC_FALLBACK = [
    "2026-10-28", "2026-12-09", "2027-01-27", "2027-03-17", "2027-04-28",
    "2027-06-09", "2027-07-28", "2027-09-15", "2027-11-17", "2028-01-26",
]
MONTH_NUM = {m: i + 1 for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])}
MONTH_CODE = "FGHJKMNQUVXZ"  # 선물 월물 코드 (1월~12월)


def load_fomc_dates():
    # 게시용에서 웹 자동 수집 중지
    # """FOMC 결정일(회의 마지막 날) 목록. 연준 홈페이지 일정표에서 읽는다."""
    # res = requests.get("https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm", headers=PLAIN_UA, timeout=15)
    # res.raise_for_status()
    # dates = set()
    # for panel in BeautifulSoup(res.text, "lxml").select("div.panel.panel-default"):
    #     head = panel.select_one(".panel-heading")
    #     year = re.search(r"20\d\d", head.get_text()) if head else None
    #     if not year: continue
    #     for meeting in panel.select(".fomc-meeting"):
    #         month, day = meeting.select_one(".fomc-meeting__month"), meeting.select_one(".fomc-meeting__date")
    #         if not month or not day: continue
    #         names, days = re.findall(r"[A-Za-z]+", month.get_text()), re.findall(r"\d+", day.get_text())
    #         if names and days and names[-1][:3] in MONTH_NUM:  # "Apr/May 30-1"처럼 달을 넘기면 뒤쪽 달·날짜가 결정일
    #             dates.add(f"{year.group()}-{MONTH_NUM[names[-1][:3]]:02d}-{int(days[-1]):02d}")
    # if len(dates) < 8: raise RuntimeError(f"FOMC 일정 파싱 실패: {len(dates)}건")
    # return sorted(dates)
    return list(FOMC_FALLBACK)


def _next_month(y, m):
    return (y + 1, 1) if m == 12 else (y, m + 1)


def _odds(move):
    """회의 전후 금리 차이를 25bp 단위 확률로 바꾼다. 예: +0.05 -> 동결 80%, 25bp 인상 20%"""
    steps = move / 0.25
    low = math.floor(steps)
    label = lambda k: "동결" if k == 0 else f"{abs(k) * 25}bp {'인상' if k > 0 else '인하'}"
    pairs = [(label(low), 1 - (steps - low)), (label(low + 1), steps - low)]
    return [{"label": name, "pct": round(p * 100)} for name, p in sorted(pairs, key=lambda x: -x[1]) if p >= 0.005]


def _range_odds(path, base):
    """회의마다의 인상·인하 확률을 차례로 이어 붙여 목표금리 구간별 확률을 만든다 (CME FedWatch, 인베스팅 금리 모니터와 같은 방식).
    base: 지금 목표금리 구간의 하단."""
    spread = {0: 1.0}  # 지금 구간에서 25bp 몇 칸 움직였는지 -> 확률
    for p in path:
        steps = (p["after"] - p["before"]) / 0.25
        whole = math.floor(steps)
        more = steps - whole  # 한 칸 더 움직일 확률. 예: +0.055%p -> 0칸 78%, 1칸 22%
        moved = {}
        for k, prob in spread.items():
            moved[k + whole] = moved.get(k + whole, 0.0) + prob * (1 - more)
            moved[k + whole + 1] = moved.get(k + whole + 1, 0.0) + prob * more
        spread = moved
        p["ranges"] = [{"lo": round(base + k * 0.25, 2), "hi": round(base + (k + 1) * 0.25, 2), "pct": round(prob * 100, 1)}
                       for k, prob in sorted(spread.items()) if prob >= 0.0005]


def load_fomc():
    """연방기금 선물 가격에서 회의별 예상 금리를 계산한다 (CME FedWatch와 같은 원리의 근사치)."""
    today = datetime.now(timezone.utc).date().isoformat()
    meetings = [d for d in (FOMC_DATES.get() or FOMC_FALLBACK) if d >= today][:8]
    if not meetings: return None  # 게시본에 미래 회의일이 없으면 금리 전망과 해당 진단 항목을 생략

    months, ym = [], (int(today[:4]), int(today[5:7]))
    end = _next_month(int(meetings[-1][:4]), int(meetings[-1][5:7]))
    while ym <= end:
        months.append(ym)
        ym = _next_month(*ym)
    symbol = lambda y, m: f"ZQ{MONTH_CODE[m - 1]}{y % 100:02d}.CBT"
    raw = yahoo_spark([symbol(y, m) for y, m in months], "5d", "1d")
    implied = {}  # (연, 월) -> 그 달 평균 금리 예상치 = 100 - 선물 가격
    for y, m in months:
        closes = _closes(raw.get(symbol(y, m), {}))
        if closes: implied[(y, m)] = 100 - closes[-1]

    meeting_months = {(int(d[:4]), int(d[5:7])) for d in meetings}
    path, rate = [], None  # rate: 직전 회의 뒤 금리
    for d in meetings:
        y, m, day = int(d[:4]), int(d[5:7]), int(d[8:10])
        days_in_month, own, following = calendar.monthrange(y, m)[1], implied.get((y, m)), _next_month(y, m)
        if own is None: break
        if following not in meeting_months and following in implied:
            after = implied[following]  # 다음 달에 회의가 없으면 그 달 선물이 곧 회의 뒤 금리
            before = rate if rate is not None else (own * days_in_month - after * (days_in_month - day)) / day
        else:
            if rate is None:  # 첫 회의인데 다음 달에도 회의가 있을 때 (12월 → 1월): 회의 전 금리를 따로 구한다
                prev = (y - 1, 12) if m == 1 else (y, m - 1)
                if prev in implied: rate = implied[prev]  # 직전 달에는 남은 회의가 없으므로 그 달 선물이 곧 회의 전 금리
                else: rate = (INDICATOR.get() or {}).get("effr")  # 직전 달 선물이 이미 만기면 실제 기준금리(FRED)
            if rate is None or days_in_month <= day: break
            before = rate  # 이번 달 선물(월 평균)에서 회의 뒤 금리를 푼다
            after = (own * days_in_month - before * day) / (days_in_month - day)
        path.append({"date": d, "before": before, "after": after})
        rate = after
    if not path: raise RuntimeError("선물 가격으로 금리 경로를 계산하지 못함")
    base = math.floor(path[0]["before"] / 0.25 + 1e-6) * 0.25  # 실효금리는 목표 구간 안에 있으므로 내림하면 구간 하단
    _range_odds(path, base)
    for p in path:  # 회의마다: 지금 금리에서 그 회의 뒤까지 누적으로 얼마나 움직일지를 가까운 두 칸으로 나눈 것
        p["odds"] = _odds(p["after"] - path[0]["before"])
        p["before"], p["after"] = round(p["before"], 3), round(p["after"], 3)
    return {"path": path, "base": [round(base, 2), round(base + 0.25, 2)]}


GAUGE_SYMBOLS = ["SPY", "QQQ", "SPXT", "EFA", "EEM", "XLY", "XLP", "HYG", "IEF"]


def load_gauges():
    raw = yahoo_spark(GAUGE_SYMBOLS, "6mo", "1d")
    closes = {s: _closes(raw.get(s, {})) for s in GAUGE_SYMBOLS}
    if any(len(c) < 61 for c in closes.values()): raise RuntimeError("계량기용 시세 부족")
    ret = lambda s, n: round((closes[s][-1] / closes[s][-1 - n] - 1) * 100, 2)
    ratio = lambda a, b: [round(x / y, 4) for x, y in zip(closes[a][-60:], closes[b][-60:])]
    stamps = raw["SPY"].get("timestamp") or []
    asof = datetime.fromtimestamp(stamps[-1], timezone.utc).date().isoformat() if stamps else None  # 마지막 거래일
    return {"asof": asof, "ret": {s: {"d1": ret(s, 1), "d20": ret(s, 20)} for s in GAUGE_SYMBOLS},
            "spark": {"tech": ratio("QQQ", "SPXT"), "consumer": ratio("XLY", "XLP"), "credit": ratio("HYG", "IEF"), "global": ratio("SPY", "EFA")}}


# 자산군 성적표: (종목, 이름)
ASSET_CLASSES = [("SPY", "S&P 500"), ("QQQ", "나스닥 100"), ("IWM", "미국 소형주"), ("EFA", "선진국 주식"), ("EEM", "신흥국 주식"),
                 ("^KS11", "코스피"), ("TLT", "미 장기 국채"), ("HYG", "하이일드 채권"), ("GLD", "금"), ("CL=F", "WTI 유가"),
                 ("DX-Y.NYB", "달러지수"), ("BTC-USD", "비트코인")]
# 변동성 지표: (종목, 이름, 설명)
VOL_GAUGES = [("^VIX9D", "VIX 9일", "앞으로 9일의 예상 변동성"), ("^VIX", "VIX", "앞으로 30일의 예상 변동성"),
              ("^VIX3M", "VIX 3개월", "앞으로 3개월의 예상 변동성"), ("^VVIX", "VVIX", "VIX 자체의 변동성"),
              ("^MOVE", "MOVE", "미 국채 시장의 예상 변동성"), ("^SKEW", "SKEW", "급락에 대비하는 옵션 수요. 높을수록 꼬리 위험을 크게 본다")]


def load_assets():
    """자산군별 수익률(1일·1주·1달·연초 이후)과 변동성 지표."""
    raw = yahoo_spark([s for s, _ in ASSET_CLASSES] + [s for s, _, _ in VOL_GAUGES], "1y", "1d")
    this_year = datetime.now(timezone.utc).year

    def series(sym):
        v = raw.get(sym, {})
        return [(t, c) for t, c in zip(v.get("timestamp") or [], v.get("close") or []) if c is not None]

    assets = []
    for sym, name in ASSET_CLASSES:
        s = series(sym)
        if len(s) < 25: continue
        closes = [c for _, c in s]
        chg = lambda base: round((closes[-1] / base - 1) * 100, 2)
        before_year = [c for t, c in s if datetime.fromtimestamp(t, timezone.utc).year < this_year]  # 작년 마지막 종가가 연초 이후의 기준
        assets.append({"sym": sym, "name": name, "d1": chg(closes[-2]), "w1": chg(closes[-6]), "m1": chg(closes[-22]),
                       "ytd": chg(before_year[-1]) if before_year else None})
    vol = []
    for sym, name, note in VOL_GAUGES:
        closes = [c for _, c in series(sym)]
        if len(closes) < 2: continue
        vol.append({"sym": sym, "name": name, "note": note, "value": round(closes[-1], 2), "chg": round(closes[-1] - closes[-2], 2),
                    "spark": [round(c, 2) for c in closes[-60:]]})
    if not assets: raise RuntimeError("자산군 시세를 받지 못함")
    return {"assets": assets, "vol": vol}


CURVE_POINTS = [("DGS1MO", "1개월"), ("DGS3MO", "3개월"), ("DGS6MO", "6개월"), ("DGS1", "1년"), ("DGS2", "2년"),
                ("DGS5", "5년"), ("DGS10", "10년"), ("DGS30", "30년")]


def load_curve():
    """미 국채 수익률 곡선(현재와 약 한 달 전)과 장단기 금리차 추이."""
    start = (datetime.now(timezone.utc) - timedelta(days=400)).strftime("%Y-%m-%d")
    data = fred_series([sid for sid, _ in CURVE_POINTS] + ["T10Y2Y", "T10Y3M"], start)
    if any(len(data[sid]) < 23 for sid, _ in CURVE_POINTS): raise RuntimeError("국채 금리 자료 부족")
    last = lambda sid, back=1: data[sid][-back][1]
    return {"asof": data["DGS10"][-1][0],
            "points": [{"name": name, "now": last(sid), "month": last(sid, 22)} for sid, name in CURVE_POINTS],  # 22거래일 전 ≈ 한 달 전
            "spread2y": {"value": last("T10Y2Y"), "spark": [v for _, v in data["T10Y2Y"]]},
            "spread3m": {"value": last("T10Y3M")}}


def load_liquidity():
    """순유동성 = 연준 총자산 - 재무부 일반계정 - 역레포 (조 달러). 늘면 시중에 돈이 풀리는 방향으로 읽는다."""
    start = (datetime.now(timezone.utc) - timedelta(days=750)).strftime("%Y-%m-%d")
    data = fred_series(["WALCL", "WTREGEN", "RRPONTSYD", "WRESBAL"], start)  # 앞의 둘과 마지막은 백만 달러(수요일 기준 주간), 역레포는 십억 달러(일간)
    tga, reserves, repo = dict(data["WTREGEN"]), dict(data["WRESBAL"]), data["RRPONTSYD"]
    rows = []
    for date, assets in data["WALCL"]:
        if date not in tga: continue
        rrp = next((v for d, v in reversed(repo) if d <= date), 0.0)  # 그 주 수요일까지 나온 마지막 값
        rows.append({"date": date, "assets": assets / 1e6, "tga": tga[date] / 1e6, "rrp": rrp / 1e3, "reserves": reserves.get(date, 0) / 1e6})
    if len(rows) < 14: raise RuntimeError("유동성 자료 부족")
    net = [round(r["assets"] - r["tga"] - r["rrp"], 3) for r in rows]
    part = lambda key, name: {"name": name, "value": round(rows[-1][key], 4), "chg13": round(rows[-1][key] - rows[-14][key], 4)}
    return {"asof": rows[-1]["date"], "net": net[-1], "chg4": round(net[-1] - net[-5], 3), "chg13": round(net[-1] - net[-14], 3), "spark": net,
            "parts": [part("assets", "연준 총자산"), part("tga", "재무부 일반계정"), part("rrp", "역레포"), part("reserves", "은행 지급준비금")]}


# (FRED 시리즈, 이름, 설명, 단위, 주의 기준, 경고 기준, 나쁜 방향). 기준값은 흔히 쓰는 경험칙이며 정답이 있는 값은 아니다
RECESSION_SIGNS = [
    ("SAHMREALTIME", "삼의 법칙", "실업률 3개월 평균이 최근 1년 저점보다 오른 폭. 0.5 이상이면 침체 진입 신호로 본다", "%p", 0.3, 0.5, "up"),
    ("RECPROUSM156N", "침체 확률 모형", "동행지표 4개로 추정한 침체 확률 (Chauvet-Piger)", "%", 10, 50, "up"),
    ("T10Y3M", "10년−3개월 금리차", "마이너스(역전)가 이어지면 침체가 뒤따른 경우가 많았다", "%p", 0.5, 0, "down"),
    ("NFCI", "금융여건지수", "시카고 연준. 0보다 크면 평균보다 돈줄이 조여 있다는 뜻", "", -0.3, 0, "up"),
    ("BAMLH0A0HYM2", "하이일드 스프레드", "투기등급 회사채와 국채의 금리 차이. 벌어질수록 신용 불안", "%p", 4.5, 6, "up"),
    ("IC4WSA", "신규 실업수당 (4주 평균)", "최근 26주 저점 대비 증가율로 판정한다", "건", 10, 20, "claims"),
    ("GDPNOW", "GDP 실시간 추정", "애틀랜타 연준이 추정한 이번 분기 성장률 (연율)", "%", 1, 0, "down"),
]


def load_recession():
    start = (datetime.now(timezone.utc) - timedelta(days=1100)).strftime("%Y-%m-%d")
    data = fred_series([sign[0] for sign in RECESSION_SIGNS], start)
    rows = []
    for sid, name, note, unit, warn, alert, bad in RECESSION_SIGNS:
        obs = data[sid]
        if not obs: continue
        value, extra = obs[-1][1], ""
        if bad == "claims":  # 수준이 아니라 저점 대비 얼마나 늘었는지로 본다
            rise = (value / min(v for _, v in obs[-26:]) - 1) * 100
            state, extra = "alert" if rise >= alert else "warn" if rise >= warn else "ok", f"저점 대비 {rise:+.0f}%"
        elif bad == "up":
            state = "alert" if value >= alert else "warn" if value >= warn else "ok"
        else:
            state = "alert" if value <= alert else "warn" if value <= warn else "ok"
        rows.append({"id": sid, "name": name, "note": note, "unit": unit, "value": value, "extra": extra, "date": obs[-1][0],
                     "state": state, "spark": _thin([v for _, v in obs[-260:]], 60)})
    if not rows: raise RuntimeError("침체 지표를 받지 못함")
    return rows


def _grade(value, cuts):
    """오름차순 기준값 4개로 1~5점을 매긴다."""
    return 1 + sum(value >= c for c in cuts)


def _diagnose(fomc, gauges, breadth, indicators, period):
    """시장 상태를 6개 항목 1~5점으로 요약한다. period는 d1(최근 거래일) 또는 d20(최근 20거래일).
    직접 정한 단순 규칙이며 예측이 아니다."""
    k = 1 if period == "d20" else 1 / 3  # 하루 움직임은 20일 움직임보다 작으므로 기준값도 줄인다
    cuts = lambda *values: [v * k for v in values]
    parts = []
    if fomc:
        path = fomc["path"][:4]
        change = path[-1]["after"] - path[0]["before"]
        direction = "거의 그대로일" if abs(change) < 0.125 else f"{abs(change) * 100:.0f}bp {'오를' if change > 0 else '내릴'}"
        parts.append(("rate", "금리 전망", _grade(-change, [-0.375, -0.125, 0.125, 0.375]),
                      f"선물 시장은 앞으로 회의 {len(path)}번 동안 기준금리가 {direction} 것으로 보고 있습니다."))
    if gauges:
        r = {s: v[period] for s, v in gauges["ret"].items()}
        gap = r["QQQ"] - r["SPXT"]
        note = "상승이 기술주에 쏠려 있습니다." if gap > 3 * k else "비기술주가 더 강합니다." if gap < -3 * k else "쏠림은 크지 않습니다."
        parts.append(("tech", "기술 쏠림", _grade(r["SPXT"], cuts(-3, -1, 1, 3)),
                      f"기술주(QQQ) {r['QQQ']:+.1f}%, 비기술주(SPXT) {r['SPXT']:+.1f}%. {note}"))
        gap = r["XLY"] - r["XLP"]
        note = "위험을 감수하는 쪽으로 기울어 있습니다." if gap > k else "방어적인 쪽으로 기울어 있습니다." if gap < -k else "뚜렷한 쏠림이 없습니다."
        parts.append(("consumer", "소비 방향", _grade(gap, cuts(-3, -1, 1, 3)),
                      f"경기소비재(XLY)가 필수소비재(XLP)보다 {gap:+.1f}%p. {note}"))
    if breadth:
        share = breadth["above20"] if period == "d20" else breadth["adv"] / max(breadth["total"], 1) * 100
        basis = "20거래일 전보다 높습니다" if period == "d20" else "최근 거래일에 올랐습니다"
        parts.append(("breadth", "시장 폭", _grade(share, [30, 45, 55, 70]),
                      f"S&P 500 종목의 {share:.0f}%가 {basis}. 최근 거래일은 상승 {breadth['adv']} · 하락 {breadth['dec']}."))
    if gauges:
        gap = r["HYG"] - r["IEF"]
        spread = f" 스프레드는 {indicators['hy_spread']:.2f}%p." if indicators and indicators.get("hy_spread") is not None else ""
        note = "신용 위험을 꺼리지 않는 분위기입니다." if gap > 0.5 * k else "신용 위험을 피하는 움직임이 있습니다." if gap < -0.5 * k else "신용 시장은 잠잠합니다."
        parts.append(("credit", "하이일드", _grade(gap, cuts(-1.5, -0.5, 0.5, 1.5)),
                      f"하이일드 채권(HYG)이 국채(IEF)보다 {gap:+.1f}%p.{spread} {note}"))
        world = (r["EFA"] + r["EEM"]) / 2
        note = "미국이 해외보다 강합니다." if r["SPY"] - world > k else "해외가 미국보다 강합니다." if r["SPY"] - world < -k else "미국과 해외가 비슷하게 움직입니다."
        parts.append(("global", "글로벌", _grade(world, cuts(-3, -1, 1, 3)),
                      f"미국(SPY) {r['SPY']:+.1f}%, 선진국(EFA) {r['EFA']:+.1f}%, 신흥국(EEM) {r['EEM']:+.1f}%. {note}"))
    if not parts: return None
    total = sum(p[2] for p in parts) / len(parts)
    return {"total": round(total, 2), "label": "강세" if total >= 3.5 else "약세" if total <= 2.5 else "중립",
            "parts": [{"key": k, "name": n, "score": s, "text": t} for k, n, s, t in parts]}


# ---------------------------------------------------------------- 공포·탐욕

# CNN 지수를 이루는 7개 항목: (응답의 키, 이름, 설명)
FG_PARTS = [
    ("market_momentum_sp500", "시장 모멘텀", "S&P 500이 125일 이동평균보다 얼마나 위에 있나"),
    ("stock_price_strength", "주가 강도", "52주 신고가 종목 수와 신저가 종목 수의 차이"),
    ("stock_price_breadth", "주가 폭", "오르는 종목과 내리는 종목의 거래량 차이"),
    ("put_call_options", "풋·콜 옵션", "하락에 거는 옵션과 상승에 거는 옵션의 비율"),
    ("market_volatility_vix", "변동성", "VIX가 50일 평균보다 얼마나 높은가"),
    ("junk_bond_demand", "정크본드 수요", "투기등급 회사채와 우량 회사채의 금리 차이"),
    ("safe_haven_demand", "안전자산 수요", "최근 20일 주식 수익률과 국채 수익률의 차이"),
]


def load_feargreed():
    out = {"stock": None, "crypto": None, "parts": []}
    # 게시용에서 웹 자동 수집 중지
    # try:
    #     res = requests.get("https://production.dataviz.cnn.io/index/fearandgreed/graphdata", headers=HEADERS, timeout=8)
    #     body = res.json()
    #     fg = body["fear_and_greed"]
    #     out["stock"] = {"score": round(fg["score"]), "rating": fg["rating"], "prev": round(fg["previous_close"]),
    #                     "week": round(fg["previous_1_week"]), "month": round(fg["previous_1_month"])}
    #     out["parts"] = [{"name": name, "note": note, "score": round(body[key]["score"]), "rating": body[key]["rating"]}
    #                     for key, name, note in FG_PARTS if key in body]
    # except Exception as e:
    #     print(f"[market] CNN 공포·탐욕 실패: {e}")
    try:
        res = requests.get("https://api.alternative.me/fng/?limit=31", headers=HEADERS, timeout=8)  # 하루에 한 값, 오늘부터 거꾸로
        days = res.json()["data"]
        fg, past = days[0], lambda n: int(days[n]["value"]) if len(days) > n else None
        out["crypto"] = {"score": int(fg["value"]), "rating": fg["value_classification"].lower(), "prev": past(1), "week": past(7), "month": past(30)}
    except Exception as e:
        print(f"[market] 크립토 공포·탐욕 실패: {e}")
    if not out["stock"] and not out["crypto"]: raise RuntimeError("공포·탐욕 소스 모두 실패")
    return out


# ---------------------------------------------------------------- 경제일정 (이번 주, 미국)

CAL_KO = {
    "Non-Farm Employment Change": "비농업 고용", "Unemployment Rate": "실업률", "Unemployment Claims": "신규 실업수당 청구",
    "Average Hourly Earnings": "평균 시간당 임금", "ADP Non-Farm Employment Change": "ADP 민간고용",
    "JOLTS Job Openings": "JOLTS 구인건수", "CPI": "소비자물가(CPI)", "Core CPI": "근원 CPI", "PPI": "생산자물가(PPI)",
    "Core PPI": "근원 PPI", "Core PCE Price Index": "근원 PCE 물가", "Retail Sales": "소매판매",
    "Core Retail Sales": "근원 소매판매", "ISM Manufacturing PMI": "ISM 제조업 PMI", "ISM Services PMI": "ISM 서비스업 PMI",
    "Advance GDP": "GDP 속보치", "Prelim GDP": "GDP 잠정치", "Final GDP": "GDP 확정치",
    "Federal Funds Rate": "기준금리 결정", "FOMC Statement": "FOMC 성명", "FOMC Meeting Minutes": "FOMC 의사록",
    "FOMC Press Conference": "FOMC 기자회견", "FOMC Economic Projections": "FOMC 경제전망",
    "CB Consumer Confidence": "CB 소비자신뢰지수", "Prelim UoM Consumer Sentiment": "미시간대 소비심리(잠정)",
    "Bank Holiday": "휴장",
}
CAL_SUFFIX = {"m/m": "전월비", "y/y": "전년비", "q/q": "전분기비"}


def _cal_title(title):
    base, _, suffix = title.rpartition(" ")
    if suffix in CAL_SUFFIX and base in CAL_KO: return f"{CAL_KO[base]} {CAL_SUFFIX[suffix]}"
    return CAL_KO.get(title, title)


def load_calendar():
    res = requests.get("https://nfs.faireconomy.media/ff_calendar_thisweek.json", headers=HEADERS, timeout=8)
    res.raise_for_status()
    events = []
    for e in res.json():
        if e.get("country") != "USD" or e.get("impact") not in ("High", "Medium", "Holiday"): continue
        events.append({"ts": int(datetime.fromisoformat(e["date"]).timestamp()), "title": _cal_title(e["title"]),
                       "impact": e["impact"], "forecast": e.get("forecast", ""), "previous": e.get("previous", "")})
    return sorted(events, key=lambda e: e["ts"])


# ---------------------------------------------------------------- 달력: 경제일정·실적 발표·배당락·액면분할 (나스닥 일정표 · 배당락·분할은 Massive 로 보탬)

# 미국 일정 중 주요 지표: 이벤트 이름 -> (표시 이름, 중요도 3=상 2=중). 여기 없는 일정은 중요도 1(전체 보기에서만 보임)
CAL_EVENTS = {
    "Nonfarm Payrolls": ("비농업 고용", 3), "Unemployment Rate": ("실업률", 3), "Average Hourly Earnings": ("평균 시간당 임금", 2),
    "CPI": ("소비자물가 CPI", 3), "Core CPI": ("근원 CPI", 3), "PPI": ("생산자물가 PPI", 2), "Core PPI": ("근원 PPI", 2),
    "Core PCE Price Index": ("근원 PCE 물가", 3), "PCE Price index": ("PCE 물가", 2), "Personal Spending": ("개인소비지출", 2),
    "Fed Interest Rate Decision": ("FOMC 금리 결정", 3), "FOMC Press Conference": ("FOMC 기자회견", 3), "FOMC Meeting Minutes": ("FOMC 의사록", 2),
    "GDP": ("GDP 성장률", 3), "Retail Sales": ("소매판매", 3), "Core Retail Sales": ("근원 소매판매", 2),
    "ISM Manufacturing PMI": ("ISM 제조업 PMI", 3), "ISM Non-Manufacturing PMI": ("ISM 서비스업 PMI", 3),
    "Initial Jobless Claims": ("신규 실업수당 청구", 2), "JOLTS Job Openings": ("JOLTS 구인건수", 2), "ADP Nonfarm Employment Change": ("ADP 민간고용", 2),
    "CB Consumer Confidence": ("CB 소비자신뢰지수", 2), "Michigan Consumer Sentiment": ("미시간대 소비심리", 2),
    "Durable Goods Orders": ("내구재 주문", 2), "Industrial Production": ("산업생산", 2),
    "Existing Home Sales": ("기존주택 판매", 2), "New Home Sales": ("신규주택 판매", 2), "Housing Starts": ("주택 착공", 2),
}
CAL_COUNTRIES = {"United States": "미국", "Euro Zone": "유로존", "Germany": "독일", "France": "프랑스", "Italy": "이탈리아", "Spain": "스페인",
                 "United Kingdom": "영국", "Japan": "일본", "China": "중국", "South Korea": "한국", "Canada": "캐나다", "Australia": "호주",
                 "Switzerland": "스위스", "India": "인도"}
EARNINGS_MIN_CAP = 100e9  # 지도 페이지 목록에는 시가총액 1천억 달러 이상만
CALENDAR_MIN_CAP = 10e9   # 달력에는 100억 달러 이상
EARNINGS_TIME = {"time-pre-market": "장전", "time-after-hours": "장후"}
# 배당락·분할을 챙길 ETF. 개별 종목은 S&P 500 구성 종목만 본다
WATCH_ETFS = {"SCHD", "JEPI", "JEPQ", "VYM", "VIG", "DGRO", "DVY", "HDV", "SPYD", "NOBL", "SPY", "VOO", "IVV", "VTI", "QQQ", "QQQM",
              "DIA", "IWM", "TLT", "IEF", "BND", "AGG", "LQD", "HYG", "SOXX", "SMH", "XLK", "XLF", "XLE", "XLV"}

# 날짜별로 받아 쌓는 저장소. 지난 날짜는 한 번만 받고 앞으로의 날짜만 주기적으로 다시 받는다.
# 처음 채울 때 요청이 100번 넘게 나가므로 뒤에서 받고, 화면에는 그때까지 받은 것을 먼저 준다
CAL = {"econ": {}, "earn": {}, "div": {}, "splits": [], "ts": 0.0, "busy": False}
# 배당락·분할 보탬: 나스닥 일정표는 나스닥 상장 종목만 준다 — 뉴욕증권거래소 종목(XOM·JNJ·KO 등)과 NYSE Arca ETF(SPY·SCHD 등)가 빠진다.
# 그래서 Massive(옛 Polygon.io) 배당·분할 API 로 같은 기간을 통째로 받아 보탠다(받기 _refresh_extra · 화면에 낼 때 _with_extra 로 합침).
# 열쇠는 .env 의 POLYGON_API_KEY(main.py 현금흐름 계산과 같은 열쇠) — 없거나 못 받으면 지금처럼 나스닥 것만 나간다.
MASSIVE_API = "https://api.massive.com"
CAL_EXTRA = {"div": [], "splits": [], "ts": 0.0, "tried": 0.0, "error": None, "calls": 0}  # calls: 서버가 뜬 뒤 Massive 를 부른 횟수


def _nasdaq(path):
    res = SESSION.get("https://api.nasdaq.com/api/calendar/" + path, timeout=15)
    res.raise_for_status()
    return res.json().get("data") or {}


def _econ_day(day):
    """하루치 경제일정. 나스닥 일정표는 날짜가 하루씩 밀려 있어서 다음 날짜로 조회해야 하고, 시각은 미 동부 기준이다."""
    merged = {}
    for row in _nasdaq(f"economicevents?date={(day + timedelta(days=1)).isoformat()}").get("rows") or []:
        country, name = CAL_COUNTRIES.get(row.get("country")), row.get("eventName", "")
        if not country or not name: continue
        rule = (CAL_EVENTS.get(name) or (("연준 의장 발언", 3) if name.startswith("Fed Chair") else None)) if country == "미국" else None
        title, level = rule or (name, 1)
        # 같은 이름이 전월비·전년비로 두 번 오면 한 줄로 합친다
        event = merged.setdefault((row.get("gmt", ""), country, name), {"date": day.isoformat(), "time": row.get("gmt", ""), "country": country,
                                                                        "title": title, "level": level, "actual": [], "forecast": [], "previous": []})
        for key, field in (("actual", "actual"), ("forecast", "consensus"), ("previous", "previous")):
            value = (row.get(field) or "").replace("&nbsp;", "").strip()
            if value and value not in event[key]: event[key].append(value)
    return [{**e, "actual": " / ".join(e["actual"]), "forecast": " / ".join(e["forecast"]), "previous": " / ".join(e["previous"])}
            for e in merged.values()]


def _earn_day(day):
    rows = []
    for it in _nasdaq(f"earnings?date={day.isoformat()}").get("rows") or []:
        try: cap = float(re.sub(r"[^0-9.]", "", it.get("marketCap") or "") or 0)
        except ValueError: continue
        if cap < CALENDAR_MIN_CAP: continue
        rows.append({"date": day.isoformat(), "sym": it.get("symbol", ""), "name": it.get("name", ""), "cap": cap,
                     "time": EARNINGS_TIME.get(it.get("time"), ""), "eps": it.get("epsForecast") or ""})
    return sorted(rows, key=lambda r: -r["cap"])


def _div_watched():
    """배당락·분할을 챙길 종목: S&P 500 구성 종목과 주요 ETF. 반환: {맞춤 키: 표시 이름}
    (10-28 이름 바꿈: 예전엔 _watched 였는데 아래 시세 쪽 _watched(목록)가 같은 이름으로 덮어써서, 배당·분할 일정이 목록을 사전처럼 쓰다 비거나 오류가 났다)"""
    names = {ticker_key(s["sym"]): s["name"] for s in (CONSTITUENTS.get() or [])}
    names.update({etf: "" for etf in WATCH_ETFS if etf not in names})
    return names


def _cal_us_date(text):
    """'10/23/2026' -> '2026-10-23'. 날짜가 아니면 ValueError — 달력의 배당은 지급일을 빈칸으로, 분할은 그 줄을 버린다.
    (종목 상세 쪽 _us_date 는 못 읽으면 '' 를 준다. 둘이 같은 이름이던 때는 뒤의 것이 이것을 덮어, 날짜가 빈 분할 줄이 버려지지 않았다)"""
    return datetime.strptime((text or "").strip(), "%m/%d/%Y").date().isoformat()


def _div_day(day):
    watched, rows = _div_watched(), []
    for it in (_nasdaq(f"dividends?date={day.isoformat()}").get("calendar") or {}).get("rows") or []:
        key = ticker_key(it.get("symbol", ""))
        if key not in watched: continue
        try: pay = _cal_us_date(it.get("payment_Date") or "")
        except ValueError: pay = ""
        rows.append({"date": day.isoformat(), "sym": it["symbol"], "name": watched[key] or it.get("companyName", ""),
                     "rate": it.get("dividend_Rate"), "pay": pay})
    return rows


def _splits(today):
    watched, rows = _div_watched(), []
    for it in _nasdaq(f"splits?date={today.isoformat()}").get("rows") or []:
        key = ticker_key(it.get("symbol", ""))
        if key not in watched: continue
        try: rows.append({"date": _cal_us_date(it.get("executionDate") or ""), "sym": it["symbol"], "name": watched[key] or it.get("name", ""), "ratio": it.get("ratio", "")})
        except ValueError: continue
    return rows


_iso_day = lambda v: v if isinstance(v, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) else ""  # Massive 날짜 칸 확인 (꼴이 다르면 빈칸)


def _massive(path, params):
    """Massive 조회 → results 목록. 열쇠는 주소가 아니라 머리글로 보낸다(오류 글·기록에 열쇠가 남지 않게).
    다음 쪽(next_url)은 https 의 Massive 주소일 때만 15초 띄워(무료 한도 분당 5번) 4쪽까지 따라가고, 더 있으면 실패로 본다
    — 이 기간 배당락은 미국 전체 약 3,300줄이라 한 쪽(최대 5,000줄)에 든다."""
    head = {"Authorization": "Bearer " + secret_vault.get_secret("POLYGON_API_KEY"), "Accept": "application/json"}
    url, rows = MASSIVE_API + path, []
    for page in range(4):
        if page: time.sleep(15)
        CAL_EXTRA["calls"] += 1
        res = SESSION.get(url, params=None if page else params, headers=head, timeout=30)
        res.raise_for_status()
        data = res.json()
        rows += data.get("results") or []
        url = data.get("next_url") or ""
        if not url: return rows
        if urlparse(url).scheme != "https" or urlparse(url).hostname not in ("api.massive.com", "api.polygon.io"): raise RuntimeError("다음 쪽 주소가 Massive 가 아님")
    raise RuntimeError(f"{path}: 4쪽이 넘음")


def _massive_divs(first, last, watched):
    """기간 안 배당락 → 달력 줄 [{date, sym, name, rate, pay}] (나스닥 _div_day 와 같은 꼴). 챙기는 종목·달러만.
    같은 날·같은 종목이 둘이면(정기+특별처럼) 한 줄로 — 금액은 더하고 지급일은 앞의 것.
    응답이 통째로 비면 실패로 본다 — 이 기간 미국 전체 배당락은 수천 줄이라 0줄은 출처 쪽 이상이고, 성공으로 두면 전에 받은 줄이 12시간 동안 지워진다."""
    rows, raw = {}, _massive("/stocks/v1/dividends", {"ex_dividend_date.gte": first.isoformat(), "ex_dividend_date.lte": last.isoformat(), "limit": 5000})
    if not raw: raise RuntimeError("빈 응답 (이 기간 미국 전체 배당락 0줄)")
    for it in raw:
        key, day = ticker_key(it.get("ticker") or ""), _iso_day(it.get("ex_dividend_date"))
        if key not in watched or not day or (it.get("currency") or "USD") != "USD": continue
        try: cash = float(it["cash_amount"])
        except (KeyError, TypeError, ValueError): continue
        pay, row = _iso_day(it.get("pay_date")), rows.get((day, key))
        if row: row.update(rate=round(row["rate"] + cash, 6), pay=row["pay"] or pay)
        else: rows[(day, key)] = {"date": day, "sym": it["ticker"], "name": watched[key], "rate": cash, "pay": pay}
    return sorted(rows.values(), key=lambda r: (r["date"], r["sym"]))


def _massive_splits(first, last, watched):
    """기간 안 액면분할·병합 → 달력 줄 [{date, sym, name, ratio}] (나스닥 _splits 와 같은 꼴, ratio 는 '새 주식:옛 주식' 예 8:1). 주식 배당은 뺀다."""
    rows = {}
    for it in _massive("/stocks/v1/splits", {"execution_date.gte": first.isoformat(), "execution_date.lte": last.isoformat(), "limit": 5000}):
        key, day = ticker_key(it.get("ticker") or ""), _iso_day(it.get("execution_date"))
        if key not in watched or not day or it.get("adjustment_type") not in ("forward_split", "reverse_split"): continue
        try: ratio = f"{float(it['split_to']):g}:{float(it['split_from']):g}"
        except (KeyError, TypeError, ValueError): continue
        rows.setdefault((day, key), {"date": day, "sym": it["ticker"], "name": watched[key], "ratio": ratio})
    return sorted(rows.values(), key=lambda r: (r["date"], r["sym"]))


def _refresh_extra(first, last):
    """Massive 배당·분할을 CAL_EXTRA 에 받아 둔다. 달력이 돌 때(6시간마다) 불리지만 실제로 받는 것은 12시간에 한 번(실패하면 1시간 뒤부터).
    무료(Stocks Basic) 한도가 분당 5번이고 main.py 현금흐름 계산이 같은 열쇠를 쓰므로 배당 1번·분할 1번을 15초 띄워 부른다. 못 받은 쪽은 전에 받은 것을 그대로 둔다."""
    now = time.time()
    if not secret_vault.has_secret("POLYGON_API_KEY"):
        CAL_EXTRA["error"] = "열쇠 없음 (암호화 볼트 POLYGON_API_KEY) — 나스닥 일정표만 씀"
        return
    if now - CAL_EXTRA["ts"] < 12 * 3600 or now - CAL_EXTRA["tried"] < 3600: return
    watched = _div_watched()
    if len(watched) <= len(WATCH_ETFS):  # S&P 500 목록을 못 받았으면 ETF 만 남는다 — 그대로 받으면 12시간 동안 개별 종목이 빠지므로 다음 번에
        CAL_EXTRA["error"] = "S&P 500 구성 종목 목록이 아직 없음 — 다음 번에 받음"
        return
    CAL_EXTRA["tried"], errors = now, []
    try: CAL_EXTRA["div"] = _massive_divs(first, last, watched)
    except Exception as e: errors.append(f"배당 {type(e).__name__}: {e}")
    time.sleep(15)
    try: CAL_EXTRA["splits"] = _massive_splits(first, last, watched)
    except Exception as e: errors.append(f"분할 {type(e).__name__}: {e}")
    CAL_EXTRA["error"] = " · ".join(errors) or None
    if errors: print(f"[market] 달력 보탬(Massive) 실패: {CAL_EXTRA['error']}")
    else: CAL_EXTRA["ts"] = time.time()


def _with_extra(rows, extra):
    """나스닥 줄에 Massive 줄을 보탠다 — 같은 날·같은 종목이 나스닥에 있으면 나스닥 줄을 그대로 두고 Massive 줄은 버린다. 날짜 순(같은 날은 나스닥 줄 먼저)."""
    have = {(r["date"], ticker_key(r["sym"])) for r in rows}
    return sorted(rows + [r for r in extra if (r["date"], ticker_key(r["sym"])) not in have], key=lambda r: r["date"])


def _extra_status(now):
    """/status 달력 칸에 붙는 Massive 보탬 상태 (열쇠는 있음/없음만)"""
    return {"key_set": secret_vault.has_secret("POLYGON_API_KEY"), "age_sec": round(now - CAL_EXTRA["ts"]) if CAL_EXTRA["ts"] else None,
            "div": len(CAL_EXTRA["div"]), "splits": len(CAL_EXTRA["splits"]), "calls": CAL_EXTRA["calls"], "error": CAL_EXTRA["error"]}


def _refresh_calendar():
    """이번 달 1일부터 5주 뒤까지 채운다. 오늘에 가까운 날짜부터 받는다."""
    try:
        today = datetime.now(timezone.utc).date()
        first, last = today.replace(day=1), today + timedelta(days=35)
        days = [d for d in (first + timedelta(days=i) for i in range((last - first).days + 1)) if d.weekday() < 5]
        fetchers = {"econ": _econ_day, "earn": _earn_day, "div": _div_day}
        jobs = [(kind, d) for d in sorted(days, key=lambda d: abs((d - today).days)) for kind in fetchers
                if d not in CAL[kind] or d >= today - timedelta(days=1)]  # 지난 날짜는 결과가 굳었으니 다시 안 받는다

        def run(job):
            kind, day = job
            try: CAL[kind][day] = fetchers[kind](day)
            except Exception as e: print(f"[market] 달력 {kind} {day} 실패: {e}")

        with ThreadPoolExecutor(max_workers=5) as pool:
            list(pool.map(run, jobs))
        try: CAL["splits"] = _splits(today)
        except Exception as e: print(f"[market] 분할 일정 실패: {e}")
        CAL["ts"] = time.time() if any(CAL[kind] for kind in fetchers) else time.time() - 6 * 3600 + 300  # 하나도 못 받았으면 5분 뒤 다시
        try: _refresh_extra(first, last)  # 배당락·분할 보탬(Massive) — 실제로 부르는 것은 12시간에 한 번
        except Exception as e: print(f"[market] 달력 보탬(Massive) 실패: {type(e).__name__}: {e}")
    finally:
        CAL["busy"] = False


def calendar_data():
    if time.time() - CAL["ts"] > 6 * 3600 and not CAL["busy"]:
        CAL["busy"] = True
        threading.Thread(target=_refresh_calendar, daemon=True).start()
    flat = lambda kind: [e for day in sorted(CAL[kind]) for e in CAL[kind][day]]
    return {"events": flat("econ"), "earnings": with_korean(flat("earn")), "dividends": with_korean(_with_extra(flat("div"), CAL_EXTRA["div"])),
            "splits": with_korean(_with_extra(CAL["splits"], CAL_EXTRA["splits"])), "loading": CAL["busy"]}


# ---------------------------------------------------------------- 한국어 종목명 (네이버 해외주식 목록)

def load_names():
    """미국 상장 종목의 한국어 이름. 거래소별로 시가총액이 큰 순서대로 1,000개씩 받는다 (한 번에 100개까지만 준다)."""
    def fetch(job):
        exchange, page = job
        try:
            res = SESSION.get(f"https://api.stock.naver.com/stock/exchange/{exchange}/marketValue?page={page}&pageSize=100", timeout=15)
            res.raise_for_status()
            return res.json().get("stocks") or []
        except Exception as e:
            print(f"[market] 한국어 종목명 {exchange} {page}쪽 실패: {e}")
            return []

    jobs = [(exchange, page) for exchange in ("NASDAQ", "NYSE") for page in range(1, 11)] + [("AMEX", page) for page in range(1, 4)]
    names = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for stocks in pool.map(fetch, jobs):
            for s in stocks:
                if s.get("symbolCode") and s.get("stockName"): names[ticker_key(s["symbolCode"])] = s["stockName"]
    if len(names) < 500: raise RuntimeError(f"한국어 종목명이 너무 적음: {len(names)}개")
    return names


def with_korean(rows):
    """sym이 있는 행들에 한국어 이름(ko)을 붙인다. 화면에서 한국어·영어를 골라 볼 수 있게 원래 이름은 그대로 둔다."""
    names = NAMES.get() or {}
    return [{**r, "ko": names.get(ticker_key(r["sym"]), "")} for r in rows]


# ---------------------------------------------------------------- 진단 점수 기록 (NAS에 CSV로 쌓는다)

# 저장 위치. .env에 TERMINAL_DATA_DIR를 주면 그 경로(컨테이너 안에서 보이는 경로)를 쓰고, 없으면 backend/data 폴더
DATA_DIR = os.getenv("TERMINAL_DATA_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
SCORE_FILE = os.path.join(DATA_DIR, "score_history.csv")
KEEP_DIR = os.path.join(DATA_DIR, "keep")  # Cache(keep=…)가 마지막으로 받은 값을 두는 곳
SCORE_LOCK = threading.Lock()


def _read_scores():
    if not os.path.exists(SCORE_FILE): return []
    with open(SCORE_FILE, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def record_score(score, gauges, breadth, fomc, indicators):
    """거래일마다 한 줄. 같은 날짜가 이미 있으면 덮어쓴다 (장중에는 값이 계속 바뀌고 마감 뒤 값이 남는다)."""
    if not gauges or not gauges.get("asof") or any(not score[p] or len(score[p]["parts"]) < 6 for p in ("d1", "d20")): return
    row = {"date": gauges["asof"], "saved_at": datetime.now(KST).strftime("%Y-%m-%d %H:%M")}
    for period, tag in (("d1", "1d"), ("d20", "20d")):
        row[f"score_{tag}"], row[f"label_{tag}"] = score[period]["total"], score[period]["label"]
        for part in score[period]["parts"]: row[f"{part['key']}_{tag}"] = part["score"]
    for sym, r in gauges["ret"].items():  # 나중에 다시 계산해 볼 수 있게 점수의 근거 수치도 같이 남긴다
        row[f"{sym.lower()}_1d"], row[f"{sym.lower()}_20d"] = r["d1"], r["d20"]
    path = fomc["path"]
    row.update(adv=breadth["adv"], dec=breadth["dec"], above20_pct=breadth["above20"], next_meeting=path[0]["date"],
               rate_now=path[0]["before"], rate_after_4_meetings=path[:4][-1]["after"],
               hy_spread=(indicators or {}).get("hy_spread"), effr=(indicators or {}).get("effr"))
    row = {k: "" if v is None else str(v) for k, v in row.items()}
    try:
        with SCORE_LOCK:
            rows = _read_scores()
            same = lambda a, b: {k: v for k, v in a.items() if k != "saved_at"} == {k: v for k, v in b.items() if k != "saved_at"}
            if any(r.get("date") == row["date"] and same(r, row) for r in rows): return  # 바뀐 게 없으면 쓰지 않는다
            rows = sorted([r for r in rows if r.get("date") != row["date"]] + [row], key=lambda r: r.get("date", ""))
            fields = list(dict.fromkeys(k for r in rows for k in r))
            os.makedirs(DATA_DIR, exist_ok=True)
            with open(SCORE_FILE + ".tmp", "w", encoding="utf-8-sig", newline="") as f:  # 엑셀에서 한글이 깨지지 않게 BOM을 붙인다
                writer = csv.DictWriter(f, fieldnames=fields)
                writer.writeheader()
                writer.writerows(rows)
            os.replace(SCORE_FILE + ".tmp", SCORE_FILE)
    except Exception as e:
        print(f"[market] 진단 점수 기록 실패 ({SCORE_FILE}): {e}")


def score_history():
    try:
        with SCORE_LOCK:
            rows = _read_scores()
        return [{"date": r["date"], "d1": float(r["score_1d"]), "d20": float(r["score_20d"])} for r in rows[-250:]]
    except Exception as e:
        print(f"[market] 진단 점수 기록 읽기 실패: {e}")
        return []


# ---------------------------------------------------------------- 뉴스 제목 번역 (서버 쪽, 선택 사항)

# 일반 설정은 data/settings.json, API 키·비밀값은 AES-256-GCM 암호화 볼트(data/secrets.enc.json)에 보관한다.
SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")
SETTINGS_TEMPLATE = {"gemini_model": "gemini-3.5-flash-lite", "translate_always": False,
                     "google_poll_sec": 2, "naver_poll_sec": 2, "news_backup": False, "news_backup_dir": "/news_backup", "news_backup_raw": False}
# sec_contact: SEC 공시 직접 조회 때 밝히는 연락 이메일. tipranks_api_key: mcp.tipranks.com에서 받은 열쇠 (애널리스트별 의견 목록)
# 설정한 모델이 없어졌거나 그 모델의 무료 한도가 끝났을 때 차례로 시도한다 (무료 한도는 모델마다 따로)
GEMINI_MODELS = ["gemini-3.5-flash-lite", "gemini-2.5-flash-lite", "gemini-3.1-flash-lite", "gemini-2.5-flash", "gemini-3.5-flash"]
TR_FILE = os.path.join(DATA_DIR, "translations.json")
TR = {"cache": None, "busy": False, "engine": None, "errors": {}, "skip": {}, "model": {}, "model_skip": {}}  # skip: 엔진 -> 이 시각까지 쉰다, model: 설정한 모델 -> 실제로 된 모델
try:
    import claude_tr  # 뉴스 제목 번역 — Claude 엔진 (10-27 사용자 "2번방식": 시장 탭·어려운 문자는 Sonnet, 나머지 Haiku · 임시방편, claude_tr.py)
except Exception as e:
    claude_tr = None
    print(f"[market] claude_tr 불러오기 실패: {e}")
TR_ENGINES = ((("claude", "claude_api_key"),) if claude_tr else ()) + (("gemini", "gemini_api_key"), ("apps-script", "translate_gas_url"))  # 앞의 것부터 시도 (claude_api_key 를 비우면 Claude 는 빠진다)
TR_BATCH, TR_PER_PASS = 40, 400  # 한 번 호출에 제목 40개, 한 회차에 400개까지(10-28 120→400: 상시 번역이 뉴스 하루치·소셜 전부를 본다). 나머지는 다음 회차에
TR_BATCH_CHARS = 4000  # 한 묶음 글자 수 합 상한 (뉴스 제목 40개는 약 3천 자라 그대로 40개, 긴 소셜 글은 10~20개씩)
TR_CLAUDE_PAR = 2  # Claude(Haiku) 묶음은 2개씩 같이 부른다 (빨라서 밀리지 않게 — 10-27 밤 붐빌 때 최신 3,000건 밖으로 밀려난 기사 11~20%가 번역되지 않았다)
TR_CACHE_MAX = 200000  # 번역 캐시 상한 (10-28 25,000→200,000: 뉴스 하루치 외국어 약 7만 + 소셜 48시간을 다 담아야 밀려난 것을 다시 번역하는 일이 없다. 메모리 약 60MB)
TR_LOG = TR_FILE + "l"  # translations.jsonl — 새 번역은 한 줄씩 덧붙이고, TR_COMPACT_SEC 마다 한 번 translations.json 을 통째로 다시 쓴다 (수십 MB를 매번 다시 쓰지 않게)
TR_COMPACT_SEC = 1800
# Claude 가 답은 했는데 검사·거절로 못 쓴 제목 → 이만큼 Claude 를 건너뛰고 제미나이 → Apps Script 에만 (12-03: 받아 줄 엔진이 없으면 같은 제목이 회차마다 Haiku 로 다시 가 새 제목의 약 2.7배를 보냈다).
# 48시간 = 뉴스 하루치·소셜 48시간 창에 맞춤(그보다 오래된 제목은 번역 차례에 오지 않는다). 서버가 켜져 있는 동안만 (파일에 남기지 않는다)
TR_CLAUDE_NO_SEC = 48 * 3600
TR_CLAUDE_NO_MAX = 50000  # 기억 상한 — 넘으면 오래된 것부터 버린다 (제목 평균 약 200자 → 최대 약 25MB, 번역 캐시 상한 20만 개의 4분의 1)
TR_NOWORDS = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}/\S*|@[\w.\-]+|#\w+", re.I)  # 링크·@아이디·#태그 (이것만 남는 글은 번역하지 않는다)
TR_LINK_MARK = re.compile(r"https?:|www\.|\b[\w-]+\.[a-z]{2,}/", re.I)  # 진짜 주소가 있다는 표시
TR_URL_PART = re.compile(r"https?:|www\.|://|\w\.[a-z]{2,}(?:/|$)|[/=?&%_]", re.I)  # 주소 조각 (빈칸으로 끊겨 온 조각까지)
TR_URL_SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]*)+")  # 주소 끝의 소문자-하이픈 꼬리 (rally-in-south-carolina-…)
TR_LINK_KO = "(링크)"


def _link_only(t):
    """링크만 올린 글인가 (10-28 사용자 "링크만 올라와있는건 (링크)로 거르고 번역로직으로 안넘어가게 · 내용중에 링크가있는거말고 링크만 있는 게시물들만").
    'RT: https://truthsocial.com/…' · 'https:// events.gop.com/events/midterm- rally-in-…'(주소 안에 빈칸이 끼어 온 것) · '👉️ bit.ly/…' — 낱말이 모두 주소 조각이거나 RT·via·이모지·문장부호뿐이고, 주소가 하나는 있을 때"""
    if not TR_LINK_MARK.search(t): return False
    for tok in t.split():
        if not re.search(r"[^\W\d_]", tok): continue  # 이모지·숫자·문장부호뿐인 조각
        if re.fullmatch(r"(?:rt|via):?", tok, re.I) or TR_URL_PART.search(tok) or TR_URL_SLUG.fullmatch(tok): continue
        return False  # 주소가 아닌 낱말이 하나라도 있으면 내용이 있는 글 → 번역
    return True
TR_HOLD = 20  # 초. 새 외국어 제목을 번역될 때까지 붙잡아 두는 최대 시간
TR_FIRST = {}  # 아직 번역 안 된 제목 -> 처음 본 시각 (0 = 이미 원문으로 내보냄)
# 번역 대상은 국내(ko)가 아닌 모든 기사다 (2026-10-26 사용자: "일본 중국 아랍 등등 전세계 매체를 가리지 않아도 돼").
# Apps Script(LanguageApp)는 원문 언어를 알려 줘야 해서 언어별로 묶어 보낸다. 피드의 언어 이름이 구글 번역 코드와 다른 것만 여기 적는다
GAS_LANG = {"zh": "zh-CN", "he": "iw"}  # 10-27 히브리어 추가
TR_PROMPT = (
    "You translate foreign-language news headlines into Korean for a market and news terminal. "
    "Most are English; others are Japanese, Chinese, Arabic, Russian, French, German, Spanish or other languages — translate each from its own language. "
    "Input is a JSON array of headlines; reply with a JSON array of the same length and order, Korean translations only. "
    "Write concise Korean news-headline style. Use the terms Korean financial media use: Fed=연준, Treasury yields=국채 금리, "
    "rate cut/hike=금리 인하/인상, hawkish/dovish=매파적/비둘기파적, earnings beat/miss=실적 예상 상회/하회, guidance=가이던스, "
    "price target=목표주가, rally=랠리, sell-off=매도세, bull/bear market=강세장/약세장, nonfarm payrolls=비농업 고용. "
    "Write company and person names the way Korean media do (Nvidia=엔비디아, Caterpillar=캐터필러, Target=타깃, Powell=파월). "
    "Keep tickers, numbers, currencies and percentages unchanged. "
    "Indian units: 1 lakh = 10만 and 1 crore (cr) = 1,000만, so Rs 205 crore = 20억5천만 루피, ₹3,750 crore = 375억 루피, 10,572 crore = 1,057억2천만 (not 억 per crore). "
    "Keep the original currency: rupees stay 루피, yen stay 엔, dirhams stay 디르함 - never convert an amount into 원 or into another currency."
)  # 10-28: crore·통화 줄 — 시험에서 Sonnet·제미나이 모두 crore 를 10배로(205 crore→205억)·루피와 엔을 원으로 바꿨다
# 소셜 글(블루스카이·텔레그램·트루스소셜·블로그)용 — 여러 문장이라 제목처럼 줄이지 말고 다 옮긴다 (10-28 소셜 창 확인: 제목 지시문으로는 뒤 문장의 숫자가 빠졌다)
TR_PROMPT_SOCIAL = (
    "You translate social media posts (Bluesky, Telegram, Truth Social, blogs) into Korean for a news terminal. "
    "Input is a JSON array of posts in various languages; reply with a JSON array of the same length and order, Korean translations only - one translation per post. "
    "Translate each post in full, sentence by sentence, in natural Korean. Do not summarize, shorten or merge sentences, and keep every number, name, date and unit. "
    "Keep links, @handles, #hashtags and emoji exactly as they are. A post may be cut off at the end - translate what is there and do not complete it. "
    + TR_PROMPT[TR_PROMPT.index("Use the terms Korean financial media use"):]
)


def settings():
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f: return json.load(f)
    except FileNotFoundError:
        try:  # 처음에는 빈 틀을 만들어 둔다
            os.makedirs(DATA_DIR, exist_ok=True)
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f: json.dump(SETTINGS_TEMPLATE, f, indent=2)
        except OSError: pass
    except (OSError, ValueError) as e:
        print(f"[market] settings.json을 읽지 못함: {e}")
    return {}


def _tr_cache():
    if TR["cache"] is None:
        try:
            with open(TR_FILE, "r", encoding="utf-8") as f: cache = json.load(f)
        except (OSError, ValueError): cache = {}
        try:  # 마지막 통째 저장 뒤에 덧붙인 번역
            with open(TR_LOG, "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        t, ko = json.loads(line)
                        cache[t] = ko
                    except (ValueError, TypeError): pass  # 쓰다 끊긴 마지막 줄 등
        except OSError: pass
        for t in [t for t in cache if cache[t] != TR_LINK_KO and _link_only(t)]: cache[t] = TR_LINK_KO  # 전에 번역해 둔 '링크만 있는 글'도 '(링크)'로 (10-28)
        TR["cache"], TR["saved_at"] = cache, time.time()
    return TR["cache"]


def _tr_save(new):
    """새 번역 저장: 보통은 translations.jsonl 에 한 줄씩 덧붙이고, 30분마다 translations.json 을 통째로 다시 쓴 뒤 덧붙인 파일을 비운다"""
    cache = TR["cache"]
    if len(cache) > TR_CACHE_MAX:
        for old in list(cache)[:len(cache) - TR_CACHE_MAX]: del cache[old]  # 오래 넣은 것부터 버린다
    if time.time() - TR.get("saved_at", 0) >= TR_COMPACT_SEC:
        with open(TR_FILE + ".tmp", "w", encoding="utf-8") as f: json.dump(cache, f, ensure_ascii=False)
        os.replace(TR_FILE + ".tmp", TR_FILE)
        open(TR_LOG, "w", encoding="utf-8").close()
        TR["saved_at"] = time.time()
    else:
        with open(TR_LOG, "a", encoding="utf-8") as f:
            f.write("".join(json.dumps([t, ko], ensure_ascii=False) + "\n" for t, ko in new.items()))


def _tr_prep(titles):
    """엔진에 보낼 글: 인도식 단위(crore·lakh)를 billion·million 으로 (10-28 — 모델들이 crore 를 자주 10배로 틀림). 캐시 열쇠는 원래 제목"""
    return [claude_tr.prep(t) for t in titles] if claude_tr else list(titles)


def _translate_gemini(titles, key, model, prompt=None):
    body = {"system_instruction": {"parts": [{"text": prompt or TR_PROMPT}]},
            "contents": [{"parts": [{"text": json.dumps(_tr_prep(titles), ensure_ascii=False)}]}],
            "generationConfig": {"temperature": 0.2, "response_mime_type": "application/json", "maxOutputTokens": 16384}}  # 10-28: 긴 소셜 글 묶음의 응답이 잘려 JSON 이 깨졌다
    # 키는 주소가 아니라 헤더로 보낸다 (오류 메시지에 주소가 찍혀도 키가 새지 않게)
    last = "쓸 수 있는 모델 없음"
    for name in dict.fromkeys([TR["model"].get(model, model), model] + GEMINI_MODELS):
        if TR["model_skip"].get(name, 0) > time.time(): continue
        res = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{name}:generateContent",
                            headers={"x-goog-api-key": key}, json=body, timeout=60)
        if res.status_code in (402, 404, 429):  # 결제 필요(무료 한도 소진) · 없는 모델 · 한도 초과: 이 모델은 쉬게 하고 다음 후보로
            last = f"HTTP {res.status_code}"
            TR["model_skip"][name] = time.time() + (86400 if res.status_code == 404 else 3600)
            continue
        if res.status_code != 200: raise RuntimeError(f"HTTP {res.status_code}")
        TR["model"][model] = name
        try: return json.loads(res.json()["candidates"][0]["content"]["parts"][0]["text"])
        except (ValueError, KeyError, IndexError, TypeError): raise RuntimeError("응답 깨짐")  # 잘린 응답 등 — 엔진을 쉬게 하지 않고 이 묶음만 다음 엔진으로 (아래 _translate_pending)
    raise RuntimeError(last)


def _translate_gas(titles, url, src="en"):
    """구글 Apps Script 웹앱(LanguageApp.translate)에 맡긴다. src: 원문 언어 (한 번에 한 언어만)"""
    res = requests.post(url, json={"texts": _tr_prep(titles), "from": GAS_LANG.get(src, src), "to": "ko"}, timeout=60)
    if res.status_code != 200: raise RuntimeError(f"HTTP {res.status_code}")
    return res.json()["translations"]


def _translate_gas_mixed(titles, url, lang_of):
    """언어가 섞인 묶음(제미나이용으로 만든 것)을 Apps Script가 대신 받을 때: 언어별로 나눠 보내고 원래 차례로 되돌린다"""
    out = {}
    for n, src in enumerate(dict.fromkeys(lang_of.get(t, "en") for t in titles)):
        if n: time.sleep(1)
        part = [t for t in titles if lang_of.get(t, "en") == src]
        got = _translate_gas(part, url, src)
        if not isinstance(got, list) or len(got) != len(part): raise RuntimeError("번역 개수가 원문과 다름")
        out.update(zip(part, got))
    return [out[t] for t in titles]


def _tr_has(field):
    return secret_vault.has_secret(field)


def _haiku_only(conf):
    return str(conf.get("claude_mode") or "").strip().lower() == "haiku_only"


def _tr_configured(conf):
    return [name for name, field in TR_ENGINES
            if (name == "claude" or not _haiku_only(conf)) and _tr_has(field)
            and not (name == "claude" and claude_tr.stopped())]  # 12-12 사용자 지시: data/claude_off.json 이 있으면 Claude 는 엔진 목록에서 뺀다 (claude_tr.STOP_FILE)


def _tr_ready(conf):
    """설정돼 있고 지금 쉬는 중이 아닌 엔진 이름들."""
    return [name for name in _tr_configured(conf) if TR["skip"].get(name, 0) <= time.time()]


def _tr_fail(name, e):
    # 주소나 키가 섞일 수 있어 예외 내용은 남기지 않는다. 직접 만든 RuntimeError(HTTP 코드 등)만 그대로 쓴다
    label = str(e) if type(e) is RuntimeError else type(e).__name__
    TR["errors"][name] = label
    if label in ("응답 깨짐", "번역 개수가 원문과 다름"): return  # 그 묶음만의 문제 — 엔진은 쉬지 않는다 (10-28: 이것 때문에 제미나이가 5분씩 쉬고 느린 Apps Script 가 다 맡았다)
    TR["skip"][name] = time.time() + (1800 if label in ("HTTP 429", "HTTP 402") else 300)  # 한도 초과·결제 필요면 30분, 그 밖엔 5분 쉰다
    print(f"[market] 번역 실패 ({name}): {label}")


def _tr_chunks(titles):
    """묶음 나누기: 40개, 그리고 글자 수 합 TR_BATCH_CHARS 까지 (10-28: 소셜 글은 평균 222자·최대 400자라 40개씩이면 Haiku 순서가 밀리고 제미나이 응답이 잘렸다)"""
    out, cur, n = [], [], 0
    for t in titles:
        if cur and (len(cur) >= TR_BATCH or n + len(t) > TR_BATCH_CHARS):
            out.append(cur); cur, n = [], 0
        cur.append(t); n += len(t)
    if cur: out.append(cur)
    return out


def _tr_ok(name, n):
    TR["engine"] = name
    TR["errors"].pop(name, None)
    stat = TR.setdefault("stats", {}).setdefault(name, {"calls": 0, "titles": 0, "last_ok": 0.0, "since": time.time()})  # 서버가 켜진 뒤의 호출 수 (엔진 쪽 기록과 견줄 때 본다)
    stat["calls"] += 1; stat["titles"] += n; stat["last_ok"] = time.time()


def _translate_pending(titles, limit=TR_PER_PASS):
    """번역 한 회차. 10-28 사용자 "소넷을 안쓰고 하이쿠단독에 어려운언어만 제미나이로":
    ① Claude(Haiku)가 맡을 제목(허용 언어·언어 모르는 제목)은 40개씩 2묶음을 같이 → 검사에 걸린 것은 ②로
    ② 나머지(어려운 언어·Haiku 가 못 한 것·Claude 가 쉬는 중이면 전부)는 제미나이(언어 섞어 40개씩) → 못 하면 Apps Script(언어별)
    12-03: claude_mode "haiku"(기본)에서는 ① 이 전부 받고 claude_tr 안에서 허용 밖 언어·Haiku 검사 실패를 Sonnet 이 맡는다(옛 방식은 "haiku_gemini").
    Claude 가 답은 했는데 검사·거절로 못 한 제목은 TR["claude_no"] 에 적어 48시간 ① 을 건너뛴다"""
    try:
        conf, cache, new = settings(), _tr_cache(), {}
        call = {"gemini": lambda batch, src, prompt: _translate_gemini(batch, secret_vault.get_secret("gemini_api_key"), conf.get("gemini_model") or GEMINI_MODELS[0], prompt),
                "apps-script": lambda batch, src, prompt: _translate_gas(batch, secret_vault.get_secret("translate_gas_url"), src) if src else _translate_gas_mixed(batch, secret_vault.get_secret("translate_gas_url"), lang_of)}
        now, giveup = time.time(), TR.setdefault("giveup", {})
        only = _haiku_only(conf)
        no = TR.setdefault("claude_no", {})
        for t in [t for t, at in no.items() if at <= now - TR_CLAUDE_NO_SEC]: del no[t]
        todo = [t for t in dict.fromkeys(titles) if t not in cache and giveup.get(t, 0) <= now
                and not (only and t in no)][:limit]
        for t in todo:  # 번역할 낱말이 없는 글은 엔진에 보내지 않는다 (엔진마다 검사에 걸려 돈만 쓰고 매 회차 다시 부르는 일이 없게)
            letters = re.findall(r"[^\W\d_]", TR_NOWORDS.sub(" ", t))
            if _link_only(t): new[t] = TR_LINK_KO  # 링크만 올린 글 → '(링크)' (10-28 사용자)
            elif not letters: new[t] = t  # 이모지·숫자·@·#뿐
            elif all("가" <= c <= "힣" or "ㄱ" <= c <= "ㅣ" for c in letters): new[t] = t  # 이미 한국어 ('(사진·영상)' 등)
        todo = [t for t in todo if t not in new]
        # 원문 언어 (뉴스 목록에 없는 제목 — 종목 뉴스 등 — 은 영어로 본다). 캐시를 다시 읽지 않게 이미 모아 둔 목록만 본다
        soc = globals().get("SOCIAL")  # 소셜 글(10-27)도 언어를 알아야 Apps Script가 원문 언어를 맞게 받는다
        lang_of = {i["title"]: i["lang"] for i in list(NEWS_ALL["items"] or NEWS.data or []) + list((soc.data if soc else None) or [])}
        market_titles = {i["title"] for i in (NEWS.data or []) if i.get("id") in NEWS_SCOPE["core"]}  # 시장 탭 기사 (claude_mode "mixed" 일 때만 Sonnet 으로)
        # 소셜 글은 뉴스 제목과 따로 묶고 전문 번역 지시문으로 (10-28 소셜 창 확인: 제목용 지시문이 여러 문장 글을 한 줄로 줄여 숫자가 빠지고, 같은 묶음의 멀쩡한 뉴스까지 통째로 제미나이로 갔다)
        social = {i["title"] for i in ((soc.data if soc else None) or [])}
        prompt_of = lambda chunk: TR_PROMPT_SOCIAL if chunk[0] in social else TR_PROMPT
        split = lambda ts: _tr_chunks([t for t in ts if t not in social]) + _tr_chunks([t for t in ts if t in social])
        rest = list(todo)
        # ① Claude
        if _tr_ready(conf)[:1] == ["claude"]:
            mine, rest = claude_tr.route([t for t in todo if t not in no], conf, lang_of)
            rest += [t for t in todo if t in no]  # 전에 Claude 가 못 한 제목은 처음부터 제미나이 → Apps Script
            chunks = split(mine)

            def one(chunk):
                fails = set()  # Claude 가 답은 했는데 못 쓴 자리 (호출 오류·상한·쉬는 중은 넣지 않는다 — 다음 회차에 다시 Claude 로)
                if TR["skip"].get("claude", 0) > time.time(): return chunk, None, None, fails  # 앞 묶음에서 쉬기 시작했으면 부르지 않는다
                try: return chunk, claude_tr.translate(chunk, conf, lang_of, market_titles, prompt_of(chunk), fails=fails), None, fails
                except Exception as e: return chunk, None, e, set()
            with ThreadPoolExecutor(max_workers=TR_CLAUDE_PAR) as pool:
                for chunk, out, err, fails in pool.map(one, chunks):
                    if err is not None: _tr_fail("claude", err)
                    if not isinstance(out, list) or len(out) != len(chunk):
                        rest += chunk  # 통째로 다음 엔진으로
                        continue
                    for i in fails:
                        if out[i] is None: no[chunk[i]] = time.time()
                    good = {t: str(x).strip() for t, x in zip(chunk, out) if x is not None and str(x).strip()}
                    if good: new.update(good); cache.update(good); _tr_ok("claude", len(good))  # 바로 캐시에 (화면이 회차 끝을 기다리지 않게)
                    rest += [t for t in chunk if t not in good]  # 검사에 걸린 것·허용 언어 밖은 다음 엔진으로
            if len(no) > TR_CLAUDE_NO_MAX:
                for t in sorted(no, key=no.get)[:len(no) - TR_CLAUDE_NO_MAX]: del no[t]
        # ② 제미나이 → Apps Script. 전용 모드의 미번역 제목은 원문으로 남긴다.
        if only:
            rest = []
        engines = [n for n in _tr_ready(conf) if n != "claude"]
        batches = []
        if engines[:1] == ["gemini"]:  # 제미나이는 언어를 섞어 보내도 된다: 40개씩 한 번에 (10-27 피드 언어가 40개를 넘어 언어별로 나누면 호출이 몇 배가 된다)
            batches = [(None, c) for c in split(rest)]
        for src in [] if batches else dict.fromkeys(lang_of.get(t, "en") for t in rest):
            part = [t for t in rest if lang_of.get(t, "en") == src]
            batches += [(src, c) for c in split(part)]
        for i, (src, batch) in enumerate(batches):
            if i: time.sleep(1)  # 호출 사이를 조금 띄운다 (10-28 4초→1초: 제미나이는 유료 등급 — 4초는 무료 등급의 분당 한도용이었고 소셜까지 상시 번역하니 밀렸다)
            done, pending = False, list(batch)
            for name in [n for n in _tr_ready(conf) if n != "claude"]:
                try:
                    out = call[name](pending, src, prompt_of(pending))
                    if not isinstance(out, list) or len(out) != len(pending): raise RuntimeError("번역 개수가 원문과 다름")
                    good = {t: str(x).strip() for t, x in zip(pending, out) if x is not None and str(x).strip()}
                    if name == "gemini" and claude_tr:  # 10-28: 제미나이 번역도 글자 검사(한글 없음·원문 그대로·외국 글자 남음) → 걸리면 Apps Script 로. 숫자는 세기만 (더 나은 엔진이 없어서 그대로 쓴다)
                        for t in list(good):
                            if not claude_tr.ok(t, good[t], False):
                                claude_tr.note("제미나이→Apps Script", t, good.pop(t), "글자 검사")
                            elif not claude_tr.nums_ok(t, good[t], lang_of.get(t)):
                                TR["gemini_num_off"] = TR.get("gemini_num_off", 0) + 1
                                claude_tr.note("제미나이 숫자 안 맞음(그대로 씀)", t, good[t], claude_tr.nums_why(t, good[t], lang_of.get(t)))
                    if good: new.update(good); cache.update(good); _tr_ok(name, len(good)); done = True
                    pending = [t for t in pending if t not in good]
                    if not pending: break
                except Exception as e:
                    _tr_fail(name, e)
            for t in pending: giveup[t] = time.time() + 3600  # 쓸 수 있는 엔진을 다 거쳐도 안 된 제목은 한 시간 쉰다 (매 회차 같은 제목에 돈을 쓰지 않게)
            if not done: break
        if len(giveup) > 5000:
            for t in [t for t, until in giveup.items() if until <= now]: del giveup[t]
        if new:
            cache.update(new)
            _tr_save(new)
    except Exception as e:
        TR["errors"]["저장"] = type(e).__name__
    finally:
        TR["busy"] = False


def translations_for(titles):
    """서버 번역이 설정돼 있으면 새 제목을 뒤에서 번역시키고, 지금까지 번역된 것을 돌려준다."""
    conf = settings()
    if not _tr_configured(conf): return {}
    cache = _tr_cache()
    if not TR["busy"] and _tr_ready(conf) and any(t not in cache for t in titles):
        TR["busy"] = True
        threading.Thread(target=_translate_pending, args=(titles,), daemon=True).start()
    return cache


# ---------------------------------------------------------------- 뉴스 (RSS, 제목과 링크만)

FAST, NORMAL, SLOW = 30, 120, 300  # 피드별 수집 주기(초). 통신사·속보성 매체만 FAST, 덩치 큰 피드는 SLOW

GN = "https://news.google.com/rss"
GN_TAIL = "hl=en-US&gl=US&ceid=US:en"
GN_Q_WORLD = quote('ceasefire OR sanctions OR airstrike OR missile OR tariffs OR "trade war" when:1d')
GN_Q_MARKET = quote('inflation OR "interest rates" OR "central bank" OR "stock market" OR "federal reserve" when:1d')
GN_KO = "hl=ko&gl=KR&ceid=KR:ko"
GN_Q_KO_FLASH = quote("속보 when:1d")
GN_Q_KO_MARKET = quote("증시 OR 코스피 OR 환율 OR 금리 when:1d")
GN_Q_KO_CRYPTO = quote("비트코인 OR 이더리움 OR 가상자산 OR 암호화폐 when:1d")
GN_Q_CRYPTO = quote("bitcoin OR ethereum OR crypto OR stablecoin when:1d")

# (출처, 주소, 언어, 기본 분류, 수집 주기). 기본 분류가 soft면 연예·스포츠 구역 피드다. 출처가 None이면 구글 뉴스처럼 항목마다 매체가 다른 피드. 주소가 RSS·Atom이 아니라 뉴스 사이트맵이어도 된다 (_fetch_feed가 같이 읽는다)
FEEDS = [
    # 국내
    ("연합뉴스", "https://www.yna.co.kr/rss/economy.xml", "ko", "market", FAST),
    ("연합뉴스", "https://www.yna.co.kr/rss/market.xml", "ko", "market", FAST),
    ("연합뉴스", "https://www.yna.co.kr/rss/international.xml", "ko", "general", FAST),
    ("연합뉴스", "https://www.yna.co.kr/rss/politics.xml", "ko", "politics", FAST),
    ("매일경제", "https://www.mk.co.kr/rss/50200011/", "ko", "market", FAST),
    ("매일경제", "https://www.mk.co.kr/rss/30100041/", "ko", "market", FAST),
    ("연합인포맥스", "https://news.einfomax.co.kr/rss/allArticle.xml", "ko", "market", FAST),
    ("블록미디어", "https://www.blockmedia.co.kr/feed", "ko", "crypto", NORMAL),
    ("토큰포스트", "https://www.tokenpost.kr/rss", "ko", "crypto", NORMAL),
    ("뉴시스", "https://www.newsis.com/RSS/sokbo.xml", "ko", "general", FAST),
    ("뉴시스", "https://www.newsis.com/RSS/economy.xml", "ko", "market", NORMAL),
    ("뉴시스", "https://www.newsis.com/RSS/bank.xml", "ko", "market", NORMAL),
    ("뉴시스", "https://www.newsis.com/RSS/international.xml", "ko", "general", NORMAL),
    ("머니투데이", "https://rss.mt.co.kr/mt_news.xml", "ko", "market", FAST),
    ("이데일리", "http://rss.edaily.co.kr/edaily_news.xml", "ko", "market", NORMAL),
    ("이데일리", "http://rss.edaily.co.kr/stock_news.xml", "ko", "market", NORMAL),
    ("파이낸셜뉴스", "https://www.fnnews.com/rss/r20/fn_realnews_all.xml", "ko", "market", NORMAL),
    ("파이낸셜뉴스", "https://www.fnnews.com/rss/r20/fn_realnews_stock.xml", "ko", "market", NORMAL),
    ("헤럴드경제", "https://biz.heraldcorp.com/rss/google/newsAll", "ko", "market", NORMAL),
    ("서울경제", "https://www.sedaily.com/rss/economy", "ko", "market", NORMAL),
    ("서울경제", "https://www.sedaily.com/rss/finance", "ko", "market", NORMAL),
    ("조선비즈", "https://biz.chosun.com/arc/outboundfeeds/rss/?outputType=xml", "ko", "market", NORMAL),
    ("조선일보", "https://www.chosun.com/arc/outboundfeeds/rss/category/economy/?outputType=xml", "ko", "market", NORMAL),
    ("조선일보", "https://www.chosun.com/arc/outboundfeeds/rss/category/international/?outputType=xml", "ko", "general", NORMAL),
    ("동아일보", "https://rss.donga.com/economy.xml", "ko", "market", NORMAL),
    ("동아일보", "https://rss.donga.com/international.xml", "ko", "general", NORMAL),
    ("경향신문", "https://www.khan.co.kr/rss/rssdata/economy_news.xml", "ko", "market", NORMAL),
    ("매일경제", "https://www.mk.co.kr/rss/30000001/", "ko", "general", NORMAL),
    ("SBS", "https://news.sbs.co.kr/news/SectionRssFeed.do?sectionId=02&plink=RSSREADER", "ko", "market", NORMAL),
    ("SBS", "https://news.sbs.co.kr/news/SectionRssFeed.do?sectionId=07&plink=RSSREADER", "ko", "general", NORMAL),
    ("이투데이", "https://rss.etoday.co.kr/eto/etoday_news_all.xml", "ko", "market", NORMAL),
    ("세계일보", "https://www.segye.com/Articles/RSSList/segye_economy.xml", "ko", "market", SLOW),
    ("서울신문", "https://www.seoul.co.kr/xml/rss/rss_economy.xml", "ko", "market", SLOW),
    ("뉴스토마토", "https://www.newstomato.com/rss/", "ko", "market", SLOW),
    ("뉴스핌", "http://rss.newspim.com/news/category/105", "ko", "market", SLOW),
    ("전자신문", "https://rss.etnews.com/Section901.xml", "ko", "market", SLOW),
    ("전자신문", "https://rss.etnews.com/Section902.xml", "ko", "market", SLOW),
    ("ZDNet Korea", "https://feeds.feedburner.com/zdkorea", "ko", "market", SLOW),
    ("노컷뉴스", "https://rss.nocutnews.co.kr/nocutnews.xml", "ko", "general", NORMAL),
    ("프레시안", "https://www.pressian.com/api/v3/site/rss/news", "ko", "general", SLOW),
    # 국내 (2026-10-10 추가): 그동안 구글 뉴스 중계로만 들어와 백업이 안 되던 매체들의 직접 피드. 전체기사 피드라 기본 분류를 종합으로 두어, 구역 표시나 제목 낱말로 경제·정치·분쟁 소식인 것만 시장 탭에 나간다.
    # 주기는 하루 기사 수와 피드 크기를 보고 정했다 (큰 피드는 10~30분)
    ("디지털투데이", "https://www.digitaltoday.co.kr/rss/allArticle.xml", "ko", "general", SLOW),
    ("아시아경제", "https://www.asiae.co.kr/rss/all.htm", "ko", "general", SLOW),
    ("스페셜타임스", "https://www.specialtimes.co.kr/rss/allArticle.xml", "ko", "general", SLOW),
    ("경기일보", "https://www.kyeonggi.com/rss.xml", "ko", "general", 3600),  # 피드가 1MB(압축 없음)라 한 시간에 한 번
    ("강원도민일보", "https://cdn.kado.net/rss/gn_rss_allArticle.xml", "ko", "general", SLOW),
    ("CBC뉴스", "https://www.cbci.co.kr/rss/allArticle.xml", "ko", "general", SLOW),
    ("아이뉴스24", "https://www.inews24.com/rss/news_inews.xml", "ko", "general", SLOW),
    ("오피니언뉴스", "https://www.opinionnews.co.kr/rss/allArticle.xml", "ko", "general", 600),
    ("매일신문", "https://www.imaeil.com/rss", "ko", "general", 900),
    ("한스경제", "https://www.hansbiz.co.kr/rss/allArticle.xml", "ko", "general", SLOW),
    ("대전일보", "https://www.daejonilbo.com/rss/allArticle.xml", "ko", "general", SLOW),
    ("IT조선", "https://cdn.it.chosun.com/rss/gns_allArticle.xml", "ko", "general", SLOW),
    ("VOA 한국어", "https://www.voakorea.com/api/", "ko", "general", 600),
    ("국제뉴스", "https://www.gukjenews.com/rss/allArticle.xml", "ko", "general", SLOW),
    ("연합뉴스 한민족센터", "https://cdn.koreancenter.or.kr/rss/gns_allArticle.xml", "ko", "general", SLOW),
    ("천지일보", "https://cdn.newscj.com/rss/gns_allArticle.xml", "ko", "general", SLOW),
    ("알파경제", "https://cdn.alphabiz.co.kr/rss/gn_rss_allArticle.xml", "ko", "general", 600),
    ("비즈워치", "https://news.bizwatch.co.kr/rss", "ko", "general", 1800),
    ("매일일보", "https://cdn.m-i.kr/rss/gn_rss_allArticle.xml", "ko", "general", SLOW),
    ("핀포인트뉴스", "https://www.pinpointnews.co.kr/rss/allArticle.xml", "ko", "general", SLOW),
    ("녹색경제신문", "https://www.greened.kr/rss/allArticle.xml", "ko", "general", 600),
    ("데일리비즈온", "https://cdn.dailybizon.com/rss/gn_rss_allArticle.xml", "ko", "general", 600),
    ("미디어오늘", "https://www.mediatoday.co.kr/rss/allArticle.xml", "ko", "general", 600),
    ("서울경제TV", "https://www.sentv.co.kr/rss", "ko", "general", 600),
    ("자본시장뉴스", "https://cdn.jabon.co.kr/rss/gn_rss_allArticle.xml", "ko", "general", 600),
    ("한양경제", "https://cdn.hanyangeconomy.com/rss/gn_rss_allArticle.xml", "ko", "general", 600),
    ("브릿지경제", "https://www.viva100.com/rssAll.xml", "ko", "general", 900),
    ("보안뉴스", "https://cdn.boannews.com/rss/gn_rss_allArticle.xml", "ko", "general", 600),
    ("투데이신문", "https://www.ntoday.co.kr/rss/allArticle.xml", "ko", "general", 600),
    ("신아일보", "https://cdn.shinailbo.co.kr/rss/gn_rss_allArticle.xml", "ko", "general", SLOW),
    ("양자신문", "https://cdn.quantumtimes.net/rss/gn_rss_allArticle.xml", "ko", "general", 600),
    ("인더스트리뉴스", "https://cdn.industrynews.co.kr/rss/gn_rss_allArticle.xml", "ko", "general", 600),
    ("IT타임스", "https://www.ittimes.com/rss/allArticle.xml", "ko", "general", 600),
    ("주간한국", "https://weekly.hankooki.com/rss/allArticle.xml", "ko", "general", 600),
    ("비온미디어", "https://www.bonmedia.kr/rss/allArticle.xml", "ko", "general", 600),
    ("경기신문", "https://www.kgnews.co.kr/data/rss/news.xml", "ko", "general", 600),
    ("글로벌경제신문", "https://www.getnews.co.kr/rss/allArticle.xml", "ko", "general", 600),
    ("블로터", "https://cdn.bloter.net/rss/gns_allArticle.xml", "ko", "general", 600),
    ("테크월드", "https://cdn.epnc.co.kr/rss/gn_rss_allArticle.xml", "ko", "general", 600),
    ("쿠키뉴스", "https://www.kukinews.com/rss", "ko", "general", 600),
    ("모빅경제", "https://cdn.mobickeconomy.com/rss/gn_rss_allArticle.xml", "ko", "general", 600),
    ("에너지뉴스", "https://cdn.2news.co.kr/rss/gn_rss_allArticle.xml", "ko", "general", SLOW),
    ("팍스경제TV", "https://www.paxetv.com/rss/allArticle.xml", "ko", "general", 600),
    ("뉴스탭", "https://cdn.newstap.co.kr/rss/gn_rss_allArticle.xml", "ko", "general", SLOW),
    ("마이데일리", "https://www.mydaily.co.kr/rss.xml", "ko", "soft", 1800),
    ("스틸데일리", "https://www.steeldaily.co.kr/rss/allArticle.xml", "ko", "general", 600),
    ("법률신문", "https://cdn.lawtimes.co.kr/rss/gn_rss_allArticle.xml", "ko", "general", 600),
    ("경북일보", "https://www.kyongbuk.co.kr/rss/allArticle.xml", "ko", "general", 600),
    ("교육플러스", "https://cdn.edpl.co.kr/rss/gn_rss_allArticle.xml", "ko", "general", 600),
    ("전기신문", "https://www.electimes.com/rss/allArticle.xml", "ko", "general", 600),
    ("경북도민일보", "https://cdn.hidomin.com/rss/gn_rss_allArticle.xml", "ko", "general", SLOW),
    ("한국NGO신문", "https://cdn.ngonews.kr/rss/gn_rss_allArticle.xml", "ko", "general", SLOW),
    ("의협신문", "https://www.doctorsnews.co.kr/rss/allArticle.xml", "ko", "general", 600),
    ("공감신문", "https://cdn.gokorea.kr/rss/gn_rss_allArticle.xml", "ko", "general", SLOW),
    ("굿모닝경제", "https://cdn.goodkyung.com/rss/gns_allArticle.xml", "ko", "general", 600),
    ("스페셜경제", "https://cdn.speconomy.com/rss/gn_rss_allArticle.xml", "ko", "general", 600),
    ("FETV", "https://cdn.fetv.co.kr/rss/gn_rss_allArticle.xml", "ko", "general", 600),
    ("한국방송뉴스", "https://www.ikbn.news/data/rss/news.xml", "ko", "general", 600),
    ("메디컬투데이", "https://cdn.mdtoday.co.kr/rss/gn_rss_allArticle.xml", "ko", "general", 600),
    ("BNT뉴스", "https://www.bntnews.co.kr/rss", "ko", "soft", 1800),
    ("반론보도닷컴", "https://cdn.banronbodo.com/rss/gn_rss_allArticle.xml", "ko", "general", 600),
    ("OBC 뉴스", "https://www.theonetv.kr/rss/gns_allArticle.xml", "ko", "general", 600),
    ("더게임스", "https://cdn.tgdaily.co.kr/rss/gn_rss_allArticle.xml", "ko", "general", 600),
    ("파이낸셜투데이", "https://www.ftoday.co.kr/rss/gns_allArticle.xml", "ko", "general", 600),
    ("굿모닝베트남미디어", "https://www.goodmorningvietnam.co.kr/data/rss/news.xml", "ko", "general", 600),
    ("뉴스S", "https://news-s.kr/rss.xml", "ko", "general", 600),  # 옛 수원일보 — 이름이 뉴스S 로 바뀌며 옛 RSS(suwonilbo.kr/rss/allArticle.xml)는 404, 누리집이 안내하는 RSS 로
    ("오마이뉴스", "https://rss.ohmynews.com/rss/ohmynews.xml", "ko", "general", SLOW),
    ("연합뉴스TV", "https://www.yonhapnewstv.co.kr/category/news/economy/feed/", "ko", "market", SLOW),
    ("연합뉴스TV", "https://www.yonhapnewstv.co.kr/category/news/politics/feed/", "ko", "politics", SLOW),
    ("연합뉴스TV", "https://www.yonhapnewstv.co.kr/category/news/international/feed/", "ko", "general", SLOW),
    ("국민일보", "https://www.kmib.co.kr/rss/data/kmibEcoRss.xml", "ko", "market", SLOW),
    ("국민일보", "https://www.kmib.co.kr/rss/data/kmibPolRss.xml", "ko", "politics", SLOW),
    ("국민일보", "https://www.kmib.co.kr/rss/data/kmibIntRss.xml", "ko", "general", SLOW),
    ("JTBC", "https://news-ex.jtbc.co.kr/v1/get/rss/section/economy", "ko", "market", SLOW),
    ("JTBC", "https://news-ex.jtbc.co.kr/v1/get/rss/section/politics", "ko", "politics", SLOW),
    ("JTBC", "https://news-ex.jtbc.co.kr/v1/get/rss/section/international", "ko", "general", SLOW),
    # 국내 연예·스포츠 (2026-10-10 추가): 경제·정치 구역만 받던 매체들의 연예·스포츠 구역. 기본 분류가 soft인 피드의 기사는 통째로 연예·스포츠로 치고 '뉴스' 탭에만 나간다
    ("연합뉴스", "https://www.yna.co.kr/rss/entertainment.xml", "ko", "soft", SLOW),
    ("연합뉴스", "https://www.yna.co.kr/rss/sports.xml", "ko", "soft", SLOW),
    ("매일경제", "https://www.mk.co.kr/rss/30000023/", "ko", "soft", SLOW),
    ("매일경제", "https://www.mk.co.kr/rss/71000001/", "ko", "soft", SLOW),
    ("뉴시스", "https://www.newsis.com/RSS/entertain.xml", "ko", "soft", SLOW),
    ("뉴시스", "https://www.newsis.com/RSS/sports.xml", "ko", "soft", SLOW),
    ("조선일보", "https://www.chosun.com/arc/outboundfeeds/rss/category/entertainments/?outputType=xml", "ko", "soft", 600),
    ("조선일보", "https://www.chosun.com/arc/outboundfeeds/rss/category/sports/?outputType=xml", "ko", "soft", 600),
    ("동아일보", "https://rss.donga.com/sports.xml", "ko", "soft", 600),
    ("스포츠동아", "https://rss.donga.com/sportsdonga/entertainment.xml", "ko", "soft", 600),
    ("경향신문", "https://www.khan.co.kr/rss/rssdata/kh_entertainment.xml", "ko", "soft", 600),
    ("경향신문", "https://www.khan.co.kr/rss/rssdata/kh_sports.xml", "ko", "soft", 600),
    ("SBS", "https://news.sbs.co.kr/news/SectionRssFeed.do?sectionId=14&plink=RSSREADER", "ko", "soft", 600),
    ("SBS", "https://news.sbs.co.kr/news/SectionRssFeed.do?sectionId=09&plink=RSSREADER", "ko", "soft", 600),
    ("세계일보", "https://www.segye.com/Articles/RSSList/segye_entertainment.xml", "ko", "soft", 600),
    ("세계일보", "https://www.segye.com/Articles/RSSList/segye_sports.xml", "ko", "soft", 600),
    ("서울신문", "https://www.seoul.co.kr/xml/rss/rss_entertainment.xml", "ko", "soft", 600),
    ("서울신문", "https://www.seoul.co.kr/xml/rss/rss_sports.xml", "ko", "soft", 600),
    ("서울경제", "https://www.sedaily.com/rss/entertainment", "ko", "soft", 600),
    ("서울경제", "https://www.sedaily.com/rss/sports", "ko", "soft", 600),
    ("뉴스핌", "http://rss.newspim.com/news/category/110", "ko", "soft", 600),
    ("뉴스핌", "http://rss.newspim.com/news/category/111", "ko", "soft", 600),
    ("연합뉴스TV", "https://www.yonhapnewstv.co.kr/category/news/culture/feed/", "ko", "soft", SLOW),
    ("연합뉴스TV", "https://www.yonhapnewstv.co.kr/category/news/sports/feed/", "ko", "soft", SLOW),
    ("국민일보", "https://www.kmib.co.kr/rss/data/kmibEntRss.xml", "ko", "soft", 600),
    ("국민일보", "https://www.kmib.co.kr/rss/data/kmibSpoRss.xml", "ko", "soft", 600),
    ("JTBC", "https://news-ex.jtbc.co.kr/v1/get/rss/section/entertainment", "ko", "soft", SLOW),
    ("JTBC", "https://news-ex.jtbc.co.kr/v1/get/rss/section/sports", "ko", "soft", 600),
    # 국내, RSS가 없는 매체: 검색 엔진용으로 내는 최신 기사 목록(뉴스 사이트맵)을 읽는다. 구역 구분 없이 전 분야가 들어온다
    ("KBS", "https://news.kbs.co.kr/sitemap/recentNewsList.xml", "ko", "general", SLOW),
    ("YTN", "https://www.ytn.co.kr/sitemap/sitemap0.xml", "ko", "general", 600),
    ("뉴스1", "https://www.news1.kr/api/feeds/news-sitemap/section/latest/", "ko", "general", SLOW),
    ("중앙일보", "https://www.joongang.co.kr/sitemap/latest-articles", "ko", "general", SLOW),
    ("문화일보", "https://www.munhwa.com/sitemap/latest-articles", "ko", "general", 600),
    ("한국일보", "https://www.hankookilbo.com/sitemap/latest-articles", "ko", "general", 600),
    ("아주경제", "https://www.ajunews.com/sitemap.php", "ko", "general", SLOW),
    ("뉴데일리", "https://www.newdaily.co.kr/sitemap.xml", "ko", "general", 600),
    ("채널A", "https://ichannela.com/sitemap/news-sitemap.do", "ko", "general", 600),
    ("글로벌이코노믹", "https://www.g-enews.com/news-sitemap-category-xml.php?section=lastestnews", "ko", "general", 1800),
    ("한겨레", "https://www.hani.co.kr/sitemap/latest-articles", "ko", "general", SLOW),
    ("KBC광주방송", "http://ikbc.co.kr/sitemap", "ko", "general", 600),
    ("디지털타임스", "https://www.dt.co.kr/sitemap/latest-articles", "ko", "general", 600),
    ("이코노미스트", "https://economist.co.kr/sitemap/google", "ko", "general", 600),
    ("아시아투데이", "https://www.asiatoday.co.kr/news_sitemap.xml", "ko", "general", 600),
    ("데일리안", "https://center.dailian.co.kr/sitemap/newssitemap.xml", "ko", "general", 900),
    # 국내 구글 뉴스: 위에 없는 매체들이 섞여 나온다
    (None, f"{GN}?{GN_KO}", "ko", "general", SLOW),
    (None, f"{GN}/headlines/section/topic/BUSINESS?{GN_KO}", "ko", "market", SLOW),
    (None, f"{GN}/headlines/section/topic/WORLD?{GN_KO}", "ko", "general", SLOW),
    (None, f"{GN}/search?q={GN_Q_KO_FLASH}&{GN_KO}", "ko", "general", NORMAL),
    (None, f"{GN}/search?q={GN_Q_KO_MARKET}&{GN_KO}", "ko", "market", SLOW),
    # 국내 크립토 전문
    ("코인리더스", "https://www.coinreaders.com/rss/rss_news.php", "ko", "crypto", NORMAL),
    ("블루밍비트", "https://bloomingbit.io/rss.xml", "ko", "crypto", NORMAL),
    ("디지털애셋", "https://www.digitalasset.works/rss/allArticle.xml", "ko", "crypto", SLOW),
    ("블록체인투데이", "https://www.blockchaintoday.co.kr/rss/allArticle.xml", "ko", "crypto", SLOW),
    ("비인크립토", "https://kr.beincrypto.com/feed/", "ko", "crypto", SLOW),
    (None, f"{GN}/search?q={GN_Q_KO_CRYPTO}&{GN_KO}", "ko", "crypto", SLOW),
    # 해외 금융·시장
    ("Bloomberg", "https://feeds.bloomberg.com/markets/news.rss", "en", "market", NORMAL),
    ("Bloomberg", "https://feeds.bloomberg.com/economics/news.rss", "en", "market", NORMAL),
    ("Bloomberg", "https://feeds.bloomberg.com/politics/news.rss", "en", "politics", NORMAL),
    ("Bloomberg", "https://feeds.bloomberg.com/technology/news.rss", "en", "general", NORMAL),
    ("WSJ", "https://feeds.content.dowjones.io/public/rss/RSSMarketsMain", "en", "market", NORMAL),
    ("WSJ", "https://feeds.content.dowjones.io/public/rss/WSJcomUSBusiness", "en", "market", NORMAL),
    ("WSJ", "https://feeds.content.dowjones.io/public/rss/RSSWorldNews", "en", "general", NORMAL),
    ("FT", "https://www.ft.com/rss/home", "en", "market", NORMAL),
    ("CNBC", "https://www.cnbc.com/id/100003114/device/rss/rss.html", "en", "market", FAST),
    ("CNBC", "https://www.cnbc.com/id/20910258/device/rss/rss.html", "en", "market", NORMAL),
    ("CNBC", "https://www.cnbc.com/id/10000664/device/rss/rss.html", "en", "market", NORMAL),
    ("CNBC", "https://www.cnbc.com/id/15839135/device/rss/rss.html", "en", "market", NORMAL),
    ("CNBC", "https://www.cnbc.com/id/100727362/device/rss/rss.html", "en", "general", NORMAL),
    ("CNBC", "https://www.cnbc.com/id/10000113/device/rss/rss.html", "en", "politics", NORMAL),
    ("MarketWatch", "https://feeds.content.dowjones.io/public/rss/mw_topstories", "en", "market", NORMAL),
    ("MarketWatch", "https://feeds.content.dowjones.io/public/rss/mw_bulletins", "en", "market", NORMAL),
    ("Investing.com", "https://www.investing.com/rss/news.rss", "en", "market", FAST),
    ("Investing.com", "https://www.investing.com/rss/news_25.rss", "en", "market", NORMAL),
    ("Investing.com", "https://www.investing.com/rss/news_14.rss", "en", "market", NORMAL),
    ("Seeking Alpha", "https://seekingalpha.com/market_currents.xml", "en", "market", NORMAL),
    ("ZeroHedge", "https://feeds.feedburner.com/zerohedge/feed", "en", "market", NORMAL),
    ("Fortune", "https://fortune.com/feed/", "en", "market", NORMAL),
    ("Business Insider", "https://feeds.businessinsider.com/custom/all", "en", "market", NORMAL),
    ("Fox Business", "https://moxie.foxbusiness.com/google-publisher/latest.xml", "en", "market", NORMAL),
    ("Business Times", "https://www.businesstimes.com.sg/rss/top-stories", "en", "market", NORMAL),
    ("OilPrice", "https://oilprice.com/rss/main", "en", "market", NORMAL),
    ("BBC", "https://feeds.bbci.co.uk/news/business/rss.xml", "en", "market", NORMAL),
    ("The Guardian", "https://www.theguardian.com/business/rss", "en", "market", NORMAL),
    ("NYT", "https://rss.nytimes.com/services/xml/rss/nyt/Business.xml", "en", "market", NORMAL),
    ("Sky News", "https://feeds.skynews.com/feeds/rss/business.xml", "en", "market", NORMAL),
    ("SCMP", "https://www.scmp.com/rss/92/feed", "en", "market", NORMAL),
    ("Straits Times", "https://www.straitstimes.com/news/business/rss.xml", "en", "market", NORMAL),
    ("CNA", "https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml&category=6511", "en", "market", NORMAL),
    ("SMH", "https://www.smh.com.au/rss/business.xml", "en", "market", NORMAL),
    ("CBC", "https://www.cbc.ca/webfeed/rss/rss-business", "en", "market", NORMAL),
    ("Globe and Mail", "https://www.theglobeandmail.com/arc/outboundfeeds/rss/category/business/", "en", "market", NORMAL),
    # 해외 종합·정치·분쟁
    ("BBC", "https://feeds.bbci.co.uk/news/world/rss.xml", "en", "general", NORMAL),
    ("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml", "en", "general", NORMAL),
    ("The Guardian", "https://www.theguardian.com/world/rss", "en", "general", NORMAL),
    ("The Guardian", "https://www.theguardian.com/us-news/rss", "en", "general", NORMAL),
    ("NYT", "https://rss.nytimes.com/services/xml/rss/nyt/World.xml", "en", "general", NORMAL),
    ("NYT", "https://rss.nytimes.com/services/xml/rss/nyt/Politics.xml", "en", "politics", NORMAL),
    ("NPR", "https://feeds.npr.org/1004/rss.xml", "en", "general", NORMAL),
    ("Fox News", "https://moxie.foxnews.com/google-publisher/world.xml", "en", "general", NORMAL),
    ("Fox News", "https://moxie.foxnews.com/google-publisher/politics.xml", "en", "politics", NORMAL),
    ("ABC News", "https://abcnews.go.com/abcnews/internationalheadlines", "en", "general", NORMAL),
    ("CBS News", "https://www.cbsnews.com/latest/rss/world", "en", "general", NORMAL),
    ("NBC News", "https://feeds.nbcnews.com/nbcnews/public/world", "en", "general", NORMAL),
    ("Politico", "https://rss.politico.com/politics-news.xml", "en", "politics", NORMAL),
    ("The Hill", "https://thehill.com/feed/", "en", "politics", NORMAL),
    ("Axios", "https://api.axios.com/feed/", "en", "politics", NORMAL),
    ("DW", "https://rss.dw.com/rdf/rss-en-all", "en", "general", NORMAL),
    ("France 24", "https://www.france24.com/en/rss", "en", "general", NORMAL),
    ("Euronews", "https://www.euronews.com/rss?format=mrss&level=theme&name=news", "en", "general", NORMAL),
    ("Sky News", "https://feeds.skynews.com/feeds/rss/world.xml", "en", "general", NORMAL),
    ("The Independent", "https://www.independent.co.uk/news/world/rss", "en", "general", NORMAL),
    ("Japan Times", "https://www.japantimes.co.jp/feed/", "en", "general", NORMAL),
    ("SCMP", "https://www.scmp.com/rss/91/feed", "en", "general", NORMAL),
    ("Straits Times", "https://www.straitstimes.com/news/world/rss.xml", "en", "general", NORMAL),
    ("CNA", "https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml", "en", "general", NORMAL),
    ("SMH", "https://www.smh.com.au/rss/world.xml", "en", "general", NORMAL),
    ("CBC", "https://www.cbc.ca/webfeed/rss/rss-world", "en", "general", NORMAL),
    ("Times of India", "https://timesofindia.indiatimes.com/rssfeeds/296589292.cms", "en", "general", NORMAL),
    ("The Hindu", "https://www.thehindu.com/news/international/feeder/default.rss", "en", "general", NORMAL),
    ("Asharq Al-Awsat", "https://english.aawsat.com/feed", "en", "general", NORMAL),
    ("Kyiv Independent", "https://kyivindependent.com/news-archive/rss/", "en", "war", NORMAL),
    ("Kyiv Post", "https://www.kyivpost.com/feed", "en", "war", NORMAL),
    ("Meduza", "https://meduza.io/rss/en/all", "en", "general", NORMAL),
    ("Moscow Times", "https://www.themoscowtimes.com/rss/news", "en", "general", NORMAL),
    ("RT", "https://www.rt.com/rss/news/", "en", "general", SLOW),
    ("TASS", "https://tass.com/rss/v2.xml", "en", "general", NORMAL),
    ("El País", "https://feeds.elpais.com/mrss-s/pages/ep/site/english.elpais.com/portada", "en", "general", NORMAL),
    ("Le Monde", "https://www.lemonde.fr/en/rss/une.xml", "en", "general", NORMAL),
    ("Anadolu", "https://www.aa.com.tr/en/rss/default?cat=guncel", "en", "general", NORMAL),
    ("UPI", "https://rss.upi.com/news/top_news.rss", "en", "general", NORMAL),
    ("Defense News", "https://www.defensenews.com/arc/outboundfeeds/rss/?outputType=xml", "en", "war", NORMAL),
    ("Time", "https://time.com/feed/", "en", "general", NORMAL),
    ("Semafor", "https://www.semafor.com/rss.xml", "en", "general", NORMAL),
    ("TechCrunch", "https://techcrunch.com/feed/", "en", "general", NORMAL),
    # 해외 크립토
    ("CoinDesk", "https://www.coindesk.com/arc/outboundfeeds/rss/", "en", "crypto", NORMAL),
    ("Cointelegraph", "https://cointelegraph.com/rss", "en", "crypto", NORMAL),
    ("FinancialJuice", "https://www.financialjuice.com/feed.ashx?xy=rss", "en", "market", 90),  # 실시간 시장 속보 한 줄 요약. 30초마다 부르다 429로 막힌 적이 있어 90초로 둔다
    ("Decrypt", "https://decrypt.co/feed", "en", "crypto", NORMAL),
    ("The Block", "https://www.theblock.co/rss.xml", "en", "crypto", NORMAL),
    ("Bitcoin Magazine", "https://bitcoinmagazine.com/feed", "en", "crypto", NORMAL),
    ("CryptoSlate", "https://cryptoslate.com/feed/", "en", "crypto", NORMAL),
    ("U.Today", "https://u.today/rss", "en", "crypto", NORMAL),
    ("Crypto Briefing", "https://cryptobriefing.com/feed/", "en", "crypto", NORMAL),
    ("crypto.news", "https://crypto.news/feed/", "en", "crypto", NORMAL),
    ("CryptoPotato", "https://cryptopotato.com/feed/", "en", "crypto", NORMAL),
    ("Bitcoin.com", "https://news.bitcoin.com/feed/", "en", "crypto", NORMAL),
    ("BeInCrypto", "https://beincrypto.com/feed/", "en", "crypto", NORMAL),
    ("AMBCrypto", "https://ambcrypto.com/feed/", "en", "crypto", NORMAL),
    ("The Daily Hodl", "https://dailyhodl.com/feed/", "en", "crypto", SLOW),
    ("Cryptonews", "https://cryptonews.com/news/feed/", "en", "crypto", SLOW),
    ("CoinGape", "https://coingape.com/feed/", "en", "crypto", SLOW),
    ("The Defiant", "https://thedefiant.io/feed", "en", "crypto", SLOW),
    ("Protos", "https://protos.com/feed/", "en", "crypto", SLOW),
    ("Unchained", "https://unchainedcrypto.com/feed/", "en", "crypto", SLOW),
    ("Bitcoinist", "https://bitcoinist.com/feed/", "en", "crypto", SLOW),
    ("NewsBTC", "https://www.newsbtc.com/feed/", "en", "crypto", SLOW),
    (None, f"{GN}/search?q={GN_Q_CRYPTO}&{GN_TAIL}", "en", "crypto", SLOW),
    # 구글 뉴스: 지역지까지 수십 개 매체가 섞여 나온다. 링크는 구글을 거쳐 원문으로 넘어간다
    (None, f"{GN}/headlines/section/topic/WORLD?{GN_TAIL}", "en", "general", SLOW),
    (None, f"{GN}/headlines/section/topic/BUSINESS?{GN_TAIL}", "en", "market", SLOW),
    (None, f"{GN}/search?q={GN_Q_WORLD}&{GN_TAIL}", "en", "general", SLOW),
    (None, f"{GN}/search?q={GN_Q_MARKET}&{GN_TAIL}", "en", "market", SLOW),
    # ---- 2026-10-11 추가 (조사: scratchpad/probe_feeds.py). 사용자: "국내·해외 가리지 말고 출처를 최대한 늘려라, 번역 호출은 얼마나 늘든 상관없다"
    # 국내 연예·스포츠 전문지 (통째로 연예·스포츠)
    ("TV리포트", "https://www.tvreport.co.kr/feed", "ko", "soft", 600),
    ("스포츠한국", "https://sports.hankooki.com/rss/allArticle.xml", "ko", "soft", SLOW),
    ("헤럴드POP", "https://pop.heraldcorp.com/rss/google/newsAll", "ko", "soft", 600),
    ("스포츠동아", "https://rss.donga.com/sportsdonga/sports.xml", "ko", "soft", 600),
    ("동아일보", "https://rss.donga.com/entertainment.xml", "ko", "soft", 600),
    ("싱글리스트", "https://www.slist.kr/rss/allArticle.xml", "ko", "soft", 600),
    ("파이낸셜뉴스", "https://www.fnnews.com/rss/r20/fn_realnews_sports.xml", "ko", "soft", 600),
    ("뉴스1", "https://www.news1.kr/api/feeds/news-sitemap/section/entertain/", "ko", "soft", 900),  # 사이트맵이 700KB쯤이라 15분
    ("뉴스1", "https://www.news1.kr/api/feeds/news-sitemap/section/sports/", "ko", "soft", 900),
    # 이미 받는 매체의 정치·사회·문화·산업 구역
    ("연합뉴스", "https://www.yna.co.kr/rss/society.xml", "ko", "general", NORMAL),
    ("연합뉴스", "https://www.yna.co.kr/rss/culture.xml", "ko", "general", SLOW),
    ("연합뉴스", "https://www.yna.co.kr/rss/local.xml", "ko", "general", NORMAL),
    ("연합뉴스", "https://www.yna.co.kr/rss/industry.xml", "ko", "market", NORMAL),
    ("뉴시스", "https://www.newsis.com/RSS/politics.xml", "ko", "politics", NORMAL),
    ("뉴시스", "https://www.newsis.com/RSS/society.xml", "ko", "general", SLOW),
    ("뉴시스", "https://www.newsis.com/RSS/industry.xml", "ko", "market", SLOW),
    ("뉴시스", "https://www.newsis.com/RSS/culture.xml", "ko", "general", SLOW),
    ("매일경제", "https://www.mk.co.kr/rss/30200030/", "ko", "politics", SLOW),
    ("매일경제", "https://www.mk.co.kr/rss/50400012/", "ko", "general", SLOW),
    ("매일경제", "https://www.mk.co.kr/rss/30300018/", "ko", "general", SLOW),
    ("동아일보", "https://rss.donga.com/politics.xml", "ko", "politics", SLOW),
    ("동아일보", "https://rss.donga.com/national.xml", "ko", "general", SLOW),
    ("동아일보", "https://rss.donga.com/culture.xml", "ko", "general", SLOW),
    ("조선일보", "https://www.chosun.com/arc/outboundfeeds/rss/category/politics/?outputType=xml", "ko", "politics", SLOW),
    ("조선일보", "https://www.chosun.com/arc/outboundfeeds/rss/category/national/?outputType=xml", "ko", "general", SLOW),
    ("조선일보", "https://www.chosun.com/arc/outboundfeeds/rss/category/culture-life/?outputType=xml", "ko", "general", 600),
    ("경향신문", "https://www.khan.co.kr/rss/rssdata/politic_news.xml", "ko", "politics", SLOW),
    ("경향신문", "https://www.khan.co.kr/rss/rssdata/society_news.xml", "ko", "general", SLOW),
    ("경향신문", "https://www.khan.co.kr/rss/rssdata/kh_world.xml", "ko", "general", SLOW),
    ("SBS", "https://news.sbs.co.kr/news/SectionRssFeed.do?sectionId=01&plink=RSSREADER", "ko", "politics", SLOW),
    ("SBS", "https://news.sbs.co.kr/news/SectionRssFeed.do?sectionId=03&plink=RSSREADER", "ko", "general", SLOW),
    ("SBS", "https://news.sbs.co.kr/news/SectionRssFeed.do?sectionId=08&plink=RSSREADER", "ko", "general", 600),
    ("세계일보", "https://www.segye.com/Articles/RSSList/segye_society.xml", "ko", "general", SLOW),
    ("세계일보", "https://www.segye.com/Articles/RSSList/segye_international.xml", "ko", "general", SLOW),
    ("서울신문", "https://www.seoul.co.kr/xml/rss/rss_politics.xml", "ko", "politics", SLOW),
    ("서울신문", "https://www.seoul.co.kr/xml/rss/rss_society.xml", "ko", "general", SLOW),
    ("서울신문", "https://www.seoul.co.kr/xml/rss/rss_international.xml", "ko", "general", SLOW),
    ("국민일보", "https://www.kmib.co.kr/rss/data/kmibSocRss.xml", "ko", "general", SLOW),
    ("국민일보", "https://www.kmib.co.kr/rss/data/kmibLifeRss.xml", "ko", "general", 600),  # 라이프(문화 구역이 여기에 듦) — 문화 피드(kmibCulRss)는 빈 문서만 주고 국민일보 RSS 안내(kmib.co.kr/rss)에서도 빠짐
    ("서울경제", "https://www.sedaily.com/rss/politics", "ko", "politics", SLOW),
    ("서울경제", "https://www.sedaily.com/rss/society", "ko", "general", SLOW),
    ("서울경제", "https://www.sedaily.com/rss/international", "ko", "general", SLOW),
    ("뉴스핌", "http://rss.newspim.com/news/category/101", "ko", "politics", SLOW),
    ("뉴스핌", "http://rss.newspim.com/news/category/102", "ko", "market", SLOW),
    ("뉴스핌", "http://rss.newspim.com/news/category/103", "ko", "general", 600),
    ("뉴스핌", "http://rss.newspim.com/news/category/104", "ko", "general", 600),
    ("뉴스핌", "http://rss.newspim.com/news/category/106", "ko", "market", SLOW),
    ("뉴스핌", "http://rss.newspim.com/news/category/107", "ko", "market", SLOW),
    ("JTBC", "https://news-ex.jtbc.co.kr/v1/get/rss/section/society", "ko", "general", SLOW),
    ("연합뉴스TV", "https://www.yonhapnewstv.co.kr/category/news/society/feed/", "ko", "general", SLOW),
    ("전자신문", "https://rss.etnews.com/Section903.xml", "ko", "market", SLOW),
    ("전자신문", "https://rss.etnews.com/Section904.xml", "ko", "market", SLOW),
    # 국내 새 매체 (전체기사 피드는 기본 분류를 종합으로)
    ("시사저널", "https://www.sisajournal.com/rss/allArticle.xml", "ko", "general", 600),
    ("시사저널e", "https://www.sisajournal-e.com/rss/allArticle.xml", "ko", "market", 600),
    ("테크M", "https://www.techm.kr/rss/allArticle.xml", "ko", "general", 600),
    ("아이티데일리", "https://www.itdaily.kr/rss/allArticle.xml", "ko", "general", 600),
    ("벤처스퀘어", "https://www.venturesquare.net/feed", "ko", "general", 1800),
    ("이코노믹리뷰", "https://www.econovill.com/rss/allArticle.xml", "ko", "market", 600),
    ("소비자가 만드는 신문", "https://www.consumernews.co.kr/rss/allArticle.xml", "ko", "general", 600),
    ("이뉴스투데이", "https://www.enewstoday.co.kr/rss/allArticle.xml", "ko", "general", 600),
    ("더스쿠프", "https://www.thescoop.co.kr/rss/allArticle.xml", "ko", "market", 600),
    ("인포스탁데일리", "https://www.infostockdaily.co.kr/rss/allArticle.xml", "ko", "market", 600),
    ("바이라인네트워크", "https://byline.network/feed/", "ko", "general", 600),
    ("플래텀", "https://platum.kr/feed", "ko", "general", 600),
    ("데이터넷", "https://www.datanet.co.kr/rss/allArticle.xml", "ko", "general", 600),
    ("충청투데이", "https://www.cctoday.co.kr/rss/allArticle.xml", "ko", "general", 600),
    ("제주일보", "https://www.jejunews.com/rss/allArticle.xml", "ko", "general", 600),
    ("경남도민일보", "https://www.idomin.com/rss/allArticle.xml", "ko", "general", 600),
    ("인천일보", "https://www.incheonilbo.com/rss/allArticle.xml", "ko", "general", 600),
    ("중부일보", "https://www.joongboo.com/rss/allArticle.xml", "ko", "general", 600),
    ("대구일보", "https://www.idaegu.co.kr/rss/allArticle.xml", "ko", "general", 600),
    ("전북도민일보", "https://www.domin.co.kr/rss/allArticle.xml", "ko", "general", 600),
    ("제민일보", "https://www.jemin.com/rss/allArticle.xml", "ko", "general", 600),
    ("BBC 코리아", "https://feeds.bbci.co.uk/korean/rss.xml", "ko", "general", 600),
    ("RFA 한국어", "https://www.rfa.org/korean/rss2.xml", "ko", "general", 600),
    ("데일리NK", "https://www.dailynk.com/feed/", "ko", "general", 600),
    ("NK News", "https://www.nknews.org/feed/", "en", "war", SLOW),
    ("연합뉴스 영문", "https://en.yna.co.kr/RSS/news.xml", "en", "general", SLOW),
    ("Korea Herald", "https://www.koreaherald.com/rss/newsAll", "en", "general", SLOW),
    # 해외 금융·시장
    ("WSJ", "https://feeds.content.dowjones.io/public/rss/RSSWSJD", "en", "general", NORMAL),
    ("CNBC", "https://www.cnbc.com/id/19854910/device/rss/rss.html", "en", "general", NORMAL),
    ("CNBC", "https://www.cnbc.com/id/19832390/device/rss/rss.html", "en", "general", NORMAL),
    ("CNBC", "https://www.cnbc.com/id/19794221/device/rss/rss.html", "en", "general", NORMAL),
    ("CNBC", "https://www.cnbc.com/id/19836768/device/rss/rss.html", "en", "market", NORMAL),
    ("Bloomberg", "https://feeds.bloomberg.com/industries/news.rss", "en", "market", NORMAL),
    ("Bloomberg", "https://feeds.bloomberg.com/bview/news.rss", "en", "market", NORMAL),
    ("Bloomberg", "https://feeds.bloomberg.com/crypto/news.rss", "en", "crypto", NORMAL),
    ("FT", "https://www.ft.com/markets?format=rss", "en", "market", NORMAL),
    ("FT", "https://www.ft.com/world?format=rss", "en", "general", NORMAL),
    ("FT", "https://www.ft.com/companies?format=rss", "en", "market", NORMAL),
    ("LA Times", "https://www.latimes.com/world-nation/rss2.0.xml", "en", "general", SLOW),
    ("Benzinga", "https://www.benzinga.com/feed", "en", "market", SLOW),
    ("TheStreet", "https://www.thestreet.com/.rss/full/", "en", "market", 1800),  # 피드가 600KB
    ("Economic Times", "https://economictimes.indiatimes.com/rssfeedstopstories.cms", "en", "general", NORMAL),
    ("Economic Times", "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms", "en", "market", NORMAL),
    ("Mint", "https://www.livemint.com/rss/markets", "en", "market", NORMAL),
    ("Business Standard", "https://www.business-standard.com/rss/markets-106.rss", "en", "market", SLOW),
    ("Bangkok Post", "https://www.bangkokpost.com/rss/data/business.xml", "en", "market", SLOW),
    ("Rigzone", "https://www.rigzone.com/news/rss/rigzone_latest.aspx", "en", "market", SLOW),
    ("ForexLive", "https://www.forexlive.com/feed/news", "en", "market", NORMAL),
    ("FXStreet", "https://www.fxstreet.com/rss/news", "en", "market", NORMAL),
    ("The Economist", "https://www.economist.com/finance-and-economics/rss.xml", "en", "market", SLOW),
    ("The Economist", "https://www.economist.com/business/rss.xml", "en", "market", SLOW),
    ("The Economist", "https://www.economist.com/international/rss.xml", "en", "general", SLOW),
    ("Mining.com", "https://www.mining.com/feed/", "en", "market", SLOW),
    ("Nikkei Asia", "https://asia.nikkei.com/rss/feed/nar", "en", "market", SLOW),  # 날짜가 없는 피드: 처음 본 때를 게시 시각으로 (NO_DATE_FEEDS)
    # 해외 종합·정치·분쟁·기술
    ("NPR", "https://feeds.npr.org/1014/rss.xml", "en", "politics", NORMAL),
    ("ABC News", "https://abcnews.go.com/abcnews/politicsheadlines", "en", "politics", NORMAL),
    ("NBC News", "https://feeds.nbcnews.com/nbcnews/public/politics", "en", "politics", NORMAL),
    ("CBS News", "https://www.cbsnews.com/latest/rss/politics", "en", "politics", NORMAL),
    ("CBS News", "https://www.cbsnews.com/latest/rss/moneywatch", "en", "market", NORMAL),
    ("The Atlantic", "https://www.theatlantic.com/feed/all/", "en", "general", SLOW),
    ("Vox", "https://www.vox.com/rss/index.xml", "en", "general", SLOW),
    ("Military Times", "https://www.militarytimes.com/arc/outboundfeeds/rss/?outputType=xml", "en", "war", SLOW),
    ("The War Zone", "https://www.twz.com/feed", "en", "war", 1800),  # 피드가 700KB
    ("Politico Europe", "https://www.politico.eu/feed/", "en", "politics", NORMAL),
    ("EUobserver", "https://euobserver.com/rss", "en", "politics", SLOW),
    ("RTE", "https://www.rte.ie/news/rss/news-headlines.xml", "en", "general", NORMAL),
    ("Spiegel International", "https://www.spiegel.de/international/index.rss", "en", "general", SLOW),
    ("Ukrinform", "https://www.ukrinform.net/rss/block-lastnews", "en", "war", NORMAL),
    ("Ukrainska Pravda", "https://www.pravda.com.ua/eng/rss/", "en", "war", NORMAL),
    ("Global News", "https://globalnews.ca/feed/", "en", "general", SLOW),
    ("ABC Australia", "https://www.abc.net.au/news/feed/51120/rss.xml", "en", "general", NORMAL),
    ("ABC Australia", "https://www.abc.net.au/news/feed/51892/rss.xml", "en", "market", NORMAL),
    ("Taipei Times", "https://www.taipeitimes.com/xml/index.rss", "en", "general", NORMAL),
    ("SCMP", "https://www.scmp.com/rss/4/feed", "en", "general", NORMAL),
    ("SCMP", "https://www.scmp.com/rss/318208/feed", "en", "market", SLOW),
    ("Global Times", "https://www.globaltimes.cn/rss/outbrain.xml", "en", "general", SLOW),
    ("HKFP", "https://hongkongfp.com/feed/", "en", "general", SLOW),
    ("Inquirer", "https://newsinfo.inquirer.net/feed", "en", "general", SLOW),
    ("Rappler", "https://www.rappler.com/feed/", "en", "general", SLOW),
    ("VnExpress", "https://e.vnexpress.net/rss/news.rss", "en", "general", NORMAL),
    ("Dawn", "https://www.dawn.com/feeds/home", "en", "general", SLOW),
    ("Jerusalem Post", "https://www.jpost.com/rss/rssfeedsfrontpage.aspx", "en", "war", NORMAL),
    ("Haaretz", "https://www.haaretz.com/srv/haaretz-latest-headlines", "en", "war", NORMAL),
    ("Middle East Eye", "https://www.middleeasteye.net/rss", "en", "war", NORMAL),
    ("Daily Sabah", "https://www.dailysabah.com/rssFeed/10", "en", "general", SLOW),
    ("Buenos Aires Times", "https://www.batimes.com.ar/feed", "en", "general", SLOW),
    ("Mexico News Daily", "https://mexiconewsdaily.com/feed/", "en", "general", SLOW),
    ("The Verge", "https://www.theverge.com/rss/index.xml", "en", "general", SLOW),
    ("Ars Technica", "https://feeds.arstechnica.com/arstechnica/index", "en", "general", SLOW),
    ("Wired", "https://www.wired.com/feed/rss", "en", "general", SLOW),
    ("Engadget", "https://www.engadget.com/rss.xml", "en", "general", SLOW),
    ("VentureBeat", "https://venturebeat.com/feed/", "en", "general", SLOW),
    ("ZDNet", "https://www.zdnet.com/news/rss.xml", "en", "general", SLOW),
    ("Tom's Hardware", "https://www.tomshardware.com/feeds/all", "en", "general", 1800),  # 피드가 900KB
    ("The Register", "https://www.theregister.com/headlines.atom", "en", "general", SLOW),
    ("9to5Mac", "https://9to5mac.com/feed/", "en", "general", SLOW),
    ("MacRumors", "https://feeds.macrumors.com/MacRumors-All", "en", "general", SLOW),
    # 해외 연예·스포츠 (통째로 연예·스포츠, 뉴스 탭에만)
    ("BBC", "https://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml", "en", "soft", SLOW),
    ("BBC Sport", "https://feeds.bbci.co.uk/sport/rss.xml", "en", "soft", NORMAL),
    ("BBC Sport", "https://feeds.bbci.co.uk/sport/football/rss.xml", "en", "soft", SLOW),
    ("The Guardian", "https://www.theguardian.com/sport/rss", "en", "soft", SLOW),
    ("The Guardian", "https://www.theguardian.com/film/rss", "en", "soft", SLOW),
    ("The Guardian", "https://www.theguardian.com/music/rss", "en", "soft", SLOW),
    ("The Guardian", "https://www.theguardian.com/culture/rss", "en", "soft", SLOW),
    ("NYT", "https://rss.nytimes.com/services/xml/rss/nyt/Arts.xml", "en", "soft", SLOW),
    ("NYT", "https://rss.nytimes.com/services/xml/rss/nyt/Movies.xml", "en", "soft", SLOW),
    ("Variety", "https://variety.com/feed/", "en", "soft", NORMAL),
    ("Hollywood Reporter", "https://www.hollywoodreporter.com/feed/", "en", "soft", NORMAL),
    ("Deadline", "https://deadline.com/feed/", "en", "soft", NORMAL),
    ("Billboard", "https://www.billboard.com/feed/", "en", "soft", SLOW),
    ("Rolling Stone", "https://www.rollingstone.com/feed/", "en", "soft", SLOW),
    ("Pitchfork", "https://pitchfork.com/feed/feed-news/rss", "en", "soft", SLOW),
    ("NME", "https://www.nme.com/feed", "en", "soft", SLOW),
    ("E! News", "https://www.eonline.com/syndication/feeds/rssfeeds/topstories.xml", "en", "soft", SLOW),
    ("TMZ", "https://www.tmz.com/rss.xml", "en", "soft", SLOW),
    ("IndieWire", "https://www.indiewire.com/feed/", "en", "soft", SLOW),
    ("Soompi", "https://www.soompi.com/feed", "en", "soft", SLOW),
    ("Koreaboo", "https://www.koreaboo.com/feed/", "en", "soft", SLOW),
    ("Sky Sports", "https://www.skysports.com/rss/12040", "en", "soft", SLOW),
    ("Sky Sports", "https://www.skysports.com/rss/11095", "en", "soft", SLOW),
    ("CBS Sports", "https://www.cbssports.com/rss/headlines/", "en", "soft", NORMAL),
    ("Yahoo Sports", "https://sports.yahoo.com/rss/", "en", "soft", SLOW),
    ("The Athletic", "https://www.nytimes.com/athletic/rss/news/", "en", "soft", NORMAL),
    ("MLB", "https://www.mlb.com/feeds/news/rss.xml", "en", "soft", SLOW),
    ("Formula 1", "https://www.formula1.com/content/fom-website/en/latest/all.xml", "en", "soft", SLOW),  # 날짜가 없는 피드 (NO_DATE_FEEDS)
]

# ── 세계 매체 (2026-10-26 사용자: 탐지 정확도를 높이려 국내외 매체 추가 — "일본 중국 아랍 등등 전세계 매체를 가리지 않아도 돼").
# 한국 관련 분쟁·항공·해운·보험·공관 소식과 관계있는 국제·아시아 구역 피드 위주. PC에서 한 곳씩 받아 보고 넣었다(10-26).
# 넣지 못한 곳: 마이니치·요미우리·교도 영문·Japan Today·알아라비야·Arab News·RIA·China Daily·Stars and Stripes·Breaking Defense(403·404),
#   NHK·人民网(갱신 멈춤), 新华网(날짜 없음), RT 아랍어(시각이 미래로 찍힘), Times of Israel(robots 금지).
#   이미 있던 피드와 같거나 그 안에 드는 것(SCMP·Taipei Times·CNA·The Hindu·DW 세계·France 24 아시아·Euronews)도 뺐다.
# 10-27 사용자 "전세계 국가를 안가리고 … 전방위적으로": 국제방송 언어별 서비스·통신사·나라별 주요 매체·국제기구·국방·해운·에너지, 구글 뉴스 나라별 판의 세계 주제를 더했다.
#   후보마다 PC에서 한 번씩 받아 보고(robots 허용 · 200 · 날짜 있는 기사 2개 이상 · 가장 새 기사 72시간 안) 통과한 것만 — 후보·결과는 docs/feeds_build/(candidates.py · results.json).
#   2차(같은 날, 사용자 "아직 수집을 안한 뉴스사나 언론사 그런것들도 더찾아서 추가"): 같은 기준, 주소가 틀리면 사이트 첫 화면의 RSS 주소로 — candidates2.py · results2.json.
#   3차(같은 날, 사용자 "진행하면서 3차후보군도 추려둬"): 국제방송 언어별 더 · 나라별 2선 · 분쟁 현지 · 싱크탱크 · 분쟁 공역·해상 보안 — candidates3.py · results3.json.
#   4차(같은 날, 사용자 "4차리스트도 만들어둬"): 미군·미 대사관·각국 여행 경보·핵실험 감시 · 한반도 둘레 지역지 · 분쟁 감시·싱크탱크 · 망명 매체 · 작은 나라 · 구글 뉴스 나라판 국내 주제 — candidates4.py · results4.json.
#   5차(같은 날, 사용자 "더이상 유의미하게 추가할게 없을때까지 n차를 끊임없이"): 각국 공영방송 · 국제방송·통신사 다른 언어판 · 작은 나라(카리브·태평양·아프리카 소국·유럽 소국) — candidates5.py · results5.json.
#   6차(같은 날, 사용자 "6차 후보군은없나?"): 분쟁·긴장 지역 현지 매체(대만 최전방 섬·남중국해·러·우 전선 지역·레바논 남부·시리아·이라크·예멘·이란 군·사헬·소말리아·콩고 동부 등) · 1차에 주소가 틀려 떨어진 주요 매체를 첫 화면으로 다시 — candidates6.py · results6.json.
#   7차(같은 날, 사용자 "분야를 안가리고 스펙트럼을 넓혀서 7차도"): 분야별 세계 매체 — 경제·기술·과학·환경·보건·에너지·농식품·물류·법·인권·인도주의·종교·교육·문화·스포츠·게임(연예·스포츠는 soft) — candidates7.py · results7.json.
#   8차(같은 날, 사용자 "8차로 추가할건있나?"): 한반도 관련 구글 뉴스 검색 언어 13개 더 · 한국 철수·여행 경보 검색(독·불·스페인어) · 국방부·외무부·제재 당국 · 중앙은행·경제 당국 · 구글 뉴스 7개 나라판 분야별 주제(1시간마다) — candidates8.py · results8.json.
#   9차(같은 날, 사용자 "9차 추가하고"): 2~8차에서 떨어진 영향력 큰 매체를 다른 RSS 주소로 다시(NHK는 새 주소 news.web.nhk) — candidates9.py · results9.json.
# 이 묶음의 국내 매체가 아닌 일반(general) 기사는 시장 탭에 올리지 않고 '뉴스' 탭에만 둔다(분쟁·증시·정치로 분류된 것만 시장 탭) — WIDE_FEEDS
GN_JA, GN_ZH_TW, GN_ZH_CN = "hl=ja&gl=JP&ceid=JP:ja", "hl=zh-TW&gl=TW&ceid=TW:zh-Hant", "hl=zh-CN&gl=CN&ceid=CN:zh-Hans"
GN_AR, GN_RU = "hl=ar&gl=AE&ceid=AE:ar", "hl=ru&gl=RU&ceid=RU:ru"
gn_search = lambda q, edition: GN + "/search?q=" + quote(q) + "&" + edition  # (컨테이너는 파이썬 3.11 — f-string 안에 따옴표·역슬래시를 넣지 않으려고 따로 둠)
FEEDS_WORLD = [
    # 일본
    ("야후재팬 뉴스", "https://news.yahoo.co.jp/rss/topics/world.xml", "ja", "general", NORMAL),
    ("야후재팬 뉴스", "https://news.yahoo.co.jp/rss/topics/top-picks.xml", "ja", "general", NORMAL),
    ("아사히신문", "https://www.asahi.com/rss/asahi/newsheadlines.rdf", "ja", "general", NORMAL),
    ("산케이신문", "https://www.sankei.com/arc/outboundfeeds/rss/?outputType=xml", "ja", "general", SLOW),
    ("지지통신", "https://www.jiji.com/rss/ranking.rdf", "ja", "general", SLOW),
    ("연합뉴스 일본어", "https://jp.yna.co.kr/RSS/news.xml", "ja", "general", 600),
    # 중국·대만·홍콩·싱가포르
    ("BBC 중국어", "https://feeds.bbci.co.uk/zhongwen/simp/rss.xml", "zh", "general", SLOW),
    ("중앙통신(대만)", "https://feeds.feedburner.com/rsscna/intworld", "zh", "general", NORMAL),
    ("DW 중국어", "https://rss.dw.com/rdf/rss-chi-all", "zh", "general", SLOW),
    ("RFI 중국어", "https://www.rfi.fr/cn/rss", "zh", "general", SLOW),
    ("연합뉴스 중국어", "https://cn.yna.co.kr/RSS/news.xml", "zh", "general", 600),
    ("Focus Taiwan", "https://feeds.feedburner.com/rsscna/engnews", "en", "general", SLOW),
    ("Straits Times", "https://www.straitstimes.com/news/asia/rss.xml", "en", "general", SLOW),
    # 아랍·중동
    ("BBC 아랍어", "https://feeds.bbci.co.uk/arabic/rss.xml", "ar", "general", SLOW),
    ("알자지라 아랍어", "https://www.aljazeera.net/aljazeerarss/a7c186be-1baa-4bd4-9d80-a84db769f779/73d0e1b4-532f-45ef-b135-bfdff8b8cab9", "ar", "general", SLOW),
    ("프랑스24 아랍어", "https://www.france24.com/ar/rss", "ar", "general", SLOW),
    ("DW 아랍어", "https://rss.dw.com/rdf/rss-ar-all", "ar", "general", SLOW),
    ("스카이뉴스 아라비아", "https://www.skynewsarabia.com/rss", "ar", "general", SLOW),
    ("아샤르크 알아우사트", "https://aawsat.com/feed", "ar", "general", SLOW),
    ("연합뉴스 아랍어", "https://ar.yna.co.kr/RSS/news.xml", "ar", "general", 600),
    ("The National", "https://www.thenationalnews.com/arc/outboundfeeds/rss/?outputType=xml", "en", "general", SLOW),
    # 러시아
    ("타스(러시아어)", "https://tass.ru/rss/v2.xml", "ru", "general", NORMAL),
    ("인테르팍스", "https://www.interfax.ru/rss.asp", "ru", "general", NORMAL),
    ("메두자", "https://meduza.io/rss/all", "ru", "general", SLOW),
    ("BBC 러시아어", "https://feeds.bbci.co.uk/russian/rss.xml", "ru", "general", SLOW),
    # 유럽·남아시아
    ("르몽드", "https://www.lemonde.fr/international/rss_full.xml", "fr", "general", SLOW),
    ("슈피겔", "https://www.spiegel.de/ausland/index.rss", "de", "general", SLOW),
    ("엘파이스", "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/internacional/portada", "es", "general", SLOW),
    ("연합뉴스 스페인어", "https://sp.yna.co.kr/RSS/news.xml", "es", "general", 600),
    ("연합뉴스 프랑스어", "https://fr.yna.co.kr/RSS/news.xml", "fr", "general", 600),
    # 북한 전문·국방
    ("38 North", "https://www.38north.org/feed/", "en", "war", 1800),
    ("Daily NK English", "https://www.dailynk.com/english/feed/", "en", "war", 1800),
    ("Beyond Parallel", "https://beyondparallel.csis.org/feed/", "en", "war", 3600),
    ("The Diplomat", "https://thediplomat.com/feed/", "en", "general", 1800),
    ("USNI News", "https://news.usni.org/feed", "en", "war", 1800),
    ("Defense One", "https://www.defenseone.com/rss/all/", "en", "war", 1800),
    ("연합뉴스", "https://www.yna.co.kr/rss/northkorea.xml", "ko", "war", NORMAL),
    ("통일뉴스", "https://www.tongilnews.com/rss/allArticle.xml", "ko", "general", 600),
    # 항공 (외항사 운항 중단·노선 변경)
    ("AeroRoutes", "https://www.aeroroutes.com/eng?format=rss", "en", "general", 600),
    ("Simple Flying", "https://simpleflying.com/feed/", "en", "general", 600),
    ("One Mile at a Time", "https://onemileatatime.com/feed/", "en", "general", 1800),
    ("Airline Geeks", "https://airlinegeeks.com/feed/", "en", "general", 1800),
    # 해운·보험 (전쟁보험·JWC·선사 할증료)
    ("gCaptain", "https://gcaptain.com/feed/", "en", "general", 1800),
    ("Splash247", "https://splash247.com/feed/", "en", "general", 1800),
    ("Hellenic Shipping News", "https://www.hellenicshippingnews.com/feed/", "en", "general", 600),
    ("The Loadstar", "https://theloadstar.com/feed/", "en", "general", 1800),
    ("Insurance Journal", "https://www.insurancejournal.com/rss/news/", "en", "general", 1800),
    ("Reinsurance News", "https://www.reinsurancene.ws/feed/", "en", "general", 1800),
    ("Artemis", "https://www.artemis.bm/feed/", "en", "general", 1800),
    ("한국해운신문", "https://www.maritimepress.co.kr/rss/allArticle.xml", "ko", "general", 1800),
    ("쉬핑뉴스넷", "https://www.shippingnewsnet.com/rss/allArticle.xml", "ko", "general", 1800),
    # 정부 공식
    ("영국 외무부", "https://www.gov.uk/foreign-travel-advice/south-korea.atom", "en", "war", 1800),  # 한국 여행 권고가 바뀔 때만 새 항목
    ("주한 미국대사관", "https://kr.usembassy.gov/feed/", "en", "general", 600),  # 영사 안내가 섞여 와서 기본은 일반 — 분쟁 낱말이 걸린 것만 시장 탭
    # 구글 뉴스 검색 — 한국 관련 위험 신호(공관 철수·운항 중단·전쟁보험)를 겨냥. 여러 나라 판
    (None, gn_search('"South Korea" evacuation OR "ordered departure" OR "authorized departure" OR "travel advisory" when:1d', GN_TAIL), "en", "war", SLOW),
    (None, gn_search('Incheon OR Seoul flights suspend OR suspends OR suspended when:1d', GN_TAIL), "en", "war", SLOW),
    (None, gn_search('USFK OR "U.S. Forces Korea" dependents OR evacuation OR "stop movement" when:7d', GN_TAIL), "en", "war", SLOW),
    (None, gn_search('"war risk" OR "Joint War Committee" Korea when:7d', GN_TAIL), "en", "war", SLOW),
    (None, gn_search('인천공항 OR 김해공항 운항중단 OR 결항 북한 OR 안보 OR 전쟁 when:1d', GN_KO), "ko", "war", SLOW),
    (None, gn_search('주한미군 OR 미대사관 가족 철수 OR 출국 OR 대피 when:1d', GN_KO), "ko", "war", SLOW),
    (None, gn_search('전쟁보험 OR 전쟁위험할증료 한국 when:7d', GN_KO), "ko", "war", SLOW),
    (None, gn_search('韓国 退避 OR 渡航中止 OR 危険情報 OR 在韓邦人 when:1d', GN_JA), "ja", "war", SLOW),
    (None, gn_search('北朝鮮 攻撃 OR 砲撃 OR 動員 OR 戦争 when:1d', GN_JA), "ja", "war", SLOW),
    (None, gn_search('北韓 OR 朝鮮 戰爭 OR 撤僑 OR 撤離 OR 砲擊 when:1d', GN_ZH_TW), "zh", "war", SLOW),
    (None, gn_search('朝鲜 OR 韩国 战争 OR 撤侨 OR 炮击 when:1d', GN_ZH_CN), "zh", "war", SLOW),
    (None, gn_search('كوريا الشمالية OR كوريا الجنوبية حرب OR إجلاء when:1d', GN_AR), "ar", "war", SLOW),
    (None, gn_search('КНДР OR Корея война OR эвакуация when:1d', GN_RU), "ru", "war", SLOW),
    # ======== 10-27 추가 (220개 피드) ========
    # 국제방송
    ("BBC 페르시아어", "https://feeds.bbci.co.uk/persian/rss.xml", "fa", "general", 600),
    ("BBC 튀르키예어", "https://feeds.bbci.co.uk/turkce/rss.xml", "tr", "general", 600),
    ("BBC 우크라이나어", "https://feeds.bbci.co.uk/ukrainian/rss.xml", "uk", "general", 600),
    ("BBC 힌디어", "https://feeds.bbci.co.uk/hindi/rss.xml", "hi", "general", 600),
    ("BBC 우르두어", "https://feeds.bbci.co.uk/urdu/rss.xml", "ur", "general", 600),
    ("BBC 벵골어", "https://feeds.bbci.co.uk/bengali/rss.xml", "bn", "general", 1200),
    ("BBC 인도네시아어", "https://feeds.bbci.co.uk/indonesia/rss.xml", "id", "general", 1200),
    ("BBC 베트남어", "https://feeds.bbci.co.uk/vietnamese/rss.xml", "vi", "general", 1200),
    ("BBC 태국어", "https://feeds.bbci.co.uk/thai/rss.xml", "th", "general", 1200),
    ("BBC 브라질", "https://feeds.bbci.co.uk/portuguese/rss.xml", "pt", "general", 1200),
    ("BBC 문도", "https://feeds.bbci.co.uk/mundo/rss.xml", "es", "general", 1200),
    ("BBC 아프리크", "https://feeds.bbci.co.uk/afrique/rss.xml", "fr", "general", 1200),
    ("BBC 스와힐리어", "https://feeds.bbci.co.uk/swahili/rss.xml", "sw", "general", 1800),
    ("BBC 하우사어", "https://feeds.bbci.co.uk/hausa/rss.xml", "ha", "general", 1800),
    ("BBC 소말리어", "https://feeds.bbci.co.uk/somali/rss.xml", "so", "general", 1800),
    ("BBC 암하라어", "https://feeds.bbci.co.uk/amharic/rss.xml", "am", "general", 1800),
    ("BBC 파슈토어", "https://feeds.bbci.co.uk/pashto/rss.xml", "ps", "general", 1800),
    ("BBC 우즈베크어", "https://feeds.bbci.co.uk/uzbek/rss.xml", "uz", "general", 1800),
    ("BBC 키르기스어", "https://feeds.bbci.co.uk/kyrgyz/rss.xml", "ky", "general", 1800),
    ("BBC 버마어", "https://feeds.bbci.co.uk/burmese/rss.xml", "my", "general", 1800),
    ("BBC 네팔어", "https://feeds.bbci.co.uk/nepali/rss.xml", "ne", "general", 1800),
    ("BBC 타밀어", "https://feeds.bbci.co.uk/tamil/rss.xml", "ta", "general", 1800),
    ("BBC 세르비아어", "https://feeds.bbci.co.uk/serbian/lat/rss.xml", "sr", "general", 1800),
    ("BBC 아제르바이잔어", "https://feeds.bbci.co.uk/azeri/rss.xml", "az", "general", 1800),
    ("BBC 일본어", "https://feeds.bbci.co.uk/japanese/rss.xml", "ja", "general", 1200),
    ("DW 독일어", "https://rss.dw.com/rdf/rss-de-all", "de", "general", 600),
    ("DW 스페인어", "https://rss.dw.com/rdf/rss-sp-all", "es", "general", 1200),
    ("DW 브라질", "https://rss.dw.com/rdf/rss-br-all", "pt", "general", 1200),
    ("DW 러시아어", "https://rss.dw.com/rdf/rss-ru-all", "ru", "general", 1200),
    ("DW 우크라이나어", "https://rss.dw.com/rdf/rss-ukr-all", "uk", "general", 1200),
    ("DW 튀르키예어", "https://rss.dw.com/rdf/rss-tur-all", "tr", "general", 1200),
    ("DW 페르시아어", "https://rss.dw.com/rdf/rss-per-all", "fa", "general", 1200),
    ("DW 우르두어", "https://rss.dw.com/rdf/rss-urd-all", "ur", "general", 1800),
    ("DW 인도네시아어", "https://rss.dw.com/rdf/rss-ind-all", "id", "general", 1800),
    ("DW 폴란드어", "https://rss.dw.com/rdf/rss-pol-all", "pl", "general", 1800),
    ("RFI 프랑스어", "https://www.rfi.fr/fr/rss", "fr", "general", 600),
    ("RFI 영어", "https://www.rfi.fr/en/rss", "en", "general", 1200),
    ("RFI 스페인어", "https://www.rfi.fr/es/rss", "es", "general", 1200),
    ("RFI 브라질", "https://www.rfi.fr/br/rss", "pt", "general", 1200),
    ("RFI 러시아어", "https://www.rfi.fr/ru/rss", "ru", "general", 1200),
    ("RFI 베트남어", "https://www.rfi.fr/vi/rss", "vi", "general", 1800),
    ("RFI 페르시아어", "https://www.rfi.fr/fa/rss", "fa", "general", 1800),
    ("France 24 프랑스어", "https://www.france24.com/fr/rss", "fr", "general", 600),
    ("France 24 스페인어", "https://www.france24.com/es/rss", "es", "general", 1200),
    ("CGTN", "https://www.cgtn.com/subscribe/rss/section/world.xml", "en", "general", 1200),
    ("Africanews", "https://www.africanews.com/feed/rss", "en", "general", 1800),
    # 통신사
    ("Anadolu", "https://www.aa.com.tr/en/rss/default?cat=world", "en", "general", 600),
    ("아나돌루 튀르키예어", "https://www.aa.com.tr/tr/rss/default?cat=guncel", "tr", "general", 600),
    ("아나돌루 아랍어", "https://www.aa.com.tr/ar/rss/default?cat=guncel", "ar", "general", 1200),
    ("IRNA 영어", "https://en.irna.ir/rss", "en", "general", 1200),
    ("IRNA 페르시아어", "https://www.irna.ir/rss", "fa", "general", 1200),
    ("Mehr", "https://en.mehrnews.com/rss", "en", "general", 1200),
    ("ISNA 페르시아어", "https://www.isna.ir/rss", "fa", "general", 1200),
    ("Ukrinform 우크라이나어", "https://www.ukrinform.ua/rss/block-lastnews", "uk", "general", 600),
    ("UNIAN", "https://rss.unian.net/site/news_ukr.rss", "uk", "general", 600),
    ("Antara", "https://en.antaranews.com/rss/news.xml", "en", "general", 1200),
    ("Agência Brasil", "https://agenciabrasil.ebc.com.br/rss/internacional/feed.xml", "pt", "general", 1200),
    ("Europa Press", "https://www.europapress.es/rss/rss.aspx?ch=00069", "es", "general", 1200),
    ("ANSA", "https://www.ansa.it/sito/notizie/mondo/mondo_rss.xml", "it", "general", 600),
    ("Kazinform", "https://www.inform.kz/rss/eng.xml", "en", "general", 1800),
    ("크렘린", "http://kremlin.ru/events/president/news/feed", "ru", "general", 1200),
    # 중동
    ("Iran International", "https://www.iranintl.com/en/feed", "en", "general", 1200),
    ("Khabar Online", "https://www.khabaronline.ir/rss", "fa", "general", 1200),
    ("Ynet", "https://www.ynet.co.il/Integration/StoryRss2.xml", "he", "general", 600),
    ("Walla", "https://rss.walla.co.il/feed/1", "he", "general", 1200),
    ("Maariv", "https://www.maariv.co.il/Rss/RssChadashot", "he", "general", 1200),
    ("Al-Monitor", "https://www.al-monitor.com/rss", "en", "general", 1200),
    ("Al-Quds Al-Arabi", "https://www.alquds.co.uk/feed/", "ar", "general", 1200),
    ("Al-Masry Al-Youm", "https://www.almasryalyoum.com/rss/rssfeeds", "ar", "general", 1200),
    ("Egypt Independent", "https://www.egyptindependent.com/feed/", "en", "general", 1800),
    ("Daily Sabah", "https://www.dailysabah.com/rss/world", "en", "general", 1200),
    ("Hürriyet", "https://www.hurriyet.com.tr/rss/anasayfa", "tr", "general", 1200),
    ("Sabah", "https://www.sabah.com.tr/rss/anasayfa.xml", "tr", "general", 1200),
    ("Milliyet", "https://www.milliyet.com.tr/rss/rssnew/gundemrss.xml", "tr", "general", 1200),
    ("Cumhuriyet", "https://www.cumhuriyet.com.tr/rss/son_dakika.xml", "tr", "general", 1200),
    # 동유럽
    ("Ukrainska Pravda", "https://www.pravda.com.ua/rss/", "uk", "general", 600),
    ("LB.ua", "https://lb.ua/rss/ukr/news.xml", "uk", "general", 1200),
    ("LIGA.net", "https://www.liga.net/news/all/rss.xml", "uk", "general", 1200),
    ("Kommersant", "https://www.kommersant.ru/RSS/news.xml", "ru", "general", 600),
    ("RBC 러시아", "https://rssexport.rbc.ru/rbcnews/news/30/full.rss", "ru", "general", 600),
    ("Lenta.ru", "https://lenta.ru/rss/news", "ru", "general", 1200),
    ("Vedomosti", "https://www.vedomosti.ru/rss/news", "ru", "general", 1200),
    ("Rossiyskaya Gazeta", "https://rg.ru/xml/index.xml", "ru", "general", 1200),
    ("Novaya Gazeta Europe", "https://novayagazeta.eu/feed/rss", "ru", "general", 1800),
    # 유럽
    ("RTE", "https://www.rte.ie/feeds/rss/?index=/news/world/", "en", "general", 1800),
    ("Le Figaro", "https://www.lefigaro.fr/rss/figaro_international.xml", "fr", "general", 1200),
    ("Franceinfo", "https://www.francetvinfo.fr/monde.rss", "fr", "general", 1200),
    ("Libération", "https://www.liberation.fr/arc/outboundfeeds/rss-all/collection/accueil-une/?outputType=xml", "fr", "general", 1200),
    ("Courrier International", "https://www.courrierinternational.com/feed/all/rss.xml", "fr", "general", 1800),
    ("FAZ", "https://www.faz.net/rss/aktuell/politik/ausland/", "de", "general", 1200),
    ("Süddeutsche Zeitung", "https://rss.sueddeutsche.de/rss/Politik", "de", "general", 1200),
    ("Zeit", "https://newsfeed.zeit.de/politik/ausland/index", "de", "general", 1200),
    ("Tagesschau", "https://www.tagesschau.de/xml/rss2/", "de", "general", 600),
    ("Welt", "https://www.welt.de/feeds/section/politik/ausland.rss", "de", "general", 1200),
    ("n-tv", "https://www.n-tv.de/politik/rss", "de", "general", 1200),
    ("Der Standard", "https://www.derstandard.at/rss/international", "de", "general", 1200),
    ("ORF", "https://rss.orf.at/news.xml", "de", "general", 1200),
    ("NZZ", "https://www.nzz.ch/international.rss", "de", "general", 1200),
    ("SRF", "https://www.srf.ch/news/bnf/rss/1922", "de", "general", 1800),
    ("La Repubblica", "https://www.repubblica.it/rss/esteri/rss2.0.xml", "it", "general", 1200),
    ("Il Sole 24 Ore", "https://www.ilsole24ore.com/rss/mondo.xml", "it", "general", 1200),
    ("RaiNews", "https://www.rainews.it/rss/esteri", "it", "general", 1200),
    ("El Mundo", "https://e00-elmundo.uecdn.es/elmundo/rss/internacional.xml", "es", "general", 1200),
    ("ABC 스페인", "https://www.abc.es/rss/2.0/internacional/", "es", "general", 1200),
    ("La Vanguardia", "https://www.lavanguardia.com/rss/internacional.xml", "es", "general", 1200),
    ("Público 포르투갈", "https://feeds.feedburner.com/PublicoRSS", "pt", "general", 1200),
    ("Observador", "https://observador.pt/feed/", "pt", "general", 1200),
    ("RTP", "https://www.rtp.pt/noticias/rss/mundo", "pt", "general", 1800),
    ("NOS", "https://feeds.nos.nl/nosnieuwsbuitenland", "nl", "general", 1200),
    ("Volkskrant", "https://www.volkskrant.nl/buitenland/rss.xml", "nl", "general", 1800),
    ("VRT NWS", "https://www.vrt.be/vrtnws/nl.rss.articles.xml", "nl", "general", 1800),
    ("SVT", "https://www.svt.se/nyheter/utrikes/rss.xml", "sv", "general", 1200),
    ("NRK", "https://www.nrk.no/urix/toppsaker.rss", "no", "general", 1200),
    ("YLE", "https://feeds.yle.fi/uutiset/v1/majorHeadlines/YLE_UUTISET.rss", "fi", "general", 1200),
    ("YLE News", "https://feeds.yle.fi/uutiset/v1/recent.rss?publisherIds=YLE_NEWS", "en", "general", 1800),
    ("DR", "https://www.dr.dk/nyheder/service/feeds/udland", "da", "general", 1800),
    ("Notes from Poland", "https://notesfrompoland.com/feed/", "en", "general", 1800),
    ("Gazeta Wyborcza", "https://rss.gazeta.pl/pub/rss/wiadomosci.htm", "pl", "general", 1800),
    ("iROZHLAS", "https://www.irozhlas.cz/rss/irozhlas/section/zpravy-svet", "cs", "general", 1800),
    ("ČT24", "https://ct24.ceskatelevize.cz/rss/svet", "cs", "general", 1800),
    ("Telex", "https://telex.hu/rss", "hu", "general", 1800),
    ("HVG", "https://hvg.hu/rss", "hu", "general", 1800),
    ("Digi24", "https://www.digi24.ro/rss", "ro", "general", 1800),
    ("HotNews.ro", "https://www.hotnews.ro/rss", "ro", "general", 1800),
    ("LSM", "https://eng.lsm.lv/rss/", "en", "general", 1800),
    ("ERR News", "https://news.err.ee/rss", "en", "general", 1800),
    ("Cyprus Mail", "https://cyprus-mail.com/feed/", "en", "general", 1800),
    # 미주
    ("PBS NewsHour", "https://www.pbs.org/newshour/feeds/rss/world", "en", "general", 1800),
    ("Foreign Policy", "https://foreignpolicy.com/feed/", "en", "general", 1800),
    ("Globe and Mail", "https://www.theglobeandmail.com/arc/outboundfeeds/rss/category/world/", "en", "general", 1800),
    ("Radio-Canada", "https://ici.radio-canada.ca/rss/96", "fr", "general", 1800),
    ("La Jornada", "https://www.jornada.com.mx/rss/mundo.xml", "es", "general", 1800),
    ("El Financiero", "https://www.elfinanciero.com.mx/arc/outboundfeeds/rss/?outputType=xml", "es", "general", 1800),
    ("Folha", "https://feeds.folha.uol.com.br/mundo/rss091.xml", "pt", "general", 1200),
    ("G1", "https://g1.globo.com/rss/g1/mundo/", "pt", "general", 1200),
    ("Clarín", "https://www.clarin.com/rss/mundo/", "es", "general", 1200),
    ("La Nación", "https://www.lanacion.com.ar/arc/outboundfeeds/rss/category/el-mundo/?outputType=xml", "es", "general", 1200),
    ("Infobae", "https://www.infobae.com/arc/outboundfeeds/rss/", "es", "general", 1200),
    ("MercoPress", "https://en.mercopress.com/rss", "en", "general", 1800),
    ("La Tercera", "https://www.latercera.com/arc/outboundfeeds/rss/?outputType=xml", "es", "general", 1800),
    ("Cooperativa", "https://www.cooperativa.cl/noticias/site/tax/port/all/rss_3___1.xml", "es", "general", 1800),
    ("El Tiempo", "https://www.eltiempo.com/rss/mundo.xml", "es", "general", 1800),
    ("El Comercio 페루", "https://elcomercio.pe/arc/outboundfeeds/rss/?outputType=xml", "es", "general", 1800),
    ("14ymedio", "https://www.14ymedio.com/rss/", "es", "general", 1800),
    # 아프리카
    ("AllAfrica", "https://allafrica.com/tools/headlines/rdf/latest/headlines.rdf", "en", "general", 1200),
    ("Daily Maverick", "https://www.dailymaverick.co.za/dmrss/", "en", "general", 1800),
    ("Premium Times", "https://www.premiumtimesng.com/feed", "en", "general", 1800),
    ("Punch", "https://punchng.com/feed/", "en", "general", 1800),
    ("Vanguard Nigeria", "https://www.vanguardngr.com/feed/", "en", "general", 1800),
    ("Hespress", "https://en.hespress.com/feed", "en", "general", 1800),
    ("Jeune Afrique", "https://www.jeuneafrique.com/feed/", "fr", "general", 1800),
    # 남아시아
    ("Express Tribune", "https://tribune.com.pk/feed/home", "en", "general", 1200),
    ("Geo News", "https://www.geo.tv/rss/1/1", "en", "general", 1200),
    ("Hindustan Times", "https://www.hindustantimes.com/feeds/rss/world-news/rssfeed.xml", "en", "general", 1200),
    ("Indian Express", "https://indianexpress.com/section/world/feed/", "en", "general", 1200),
    ("NDTV", "https://feeds.feedburner.com/ndtvnews-world-news", "en", "general", 1200),
    ("India Today", "https://www.indiatoday.in/rss/1206577", "en", "general", 1800),
    ("NDTV 힌디어", "https://feeds.feedburner.com/ndtvkhabar-latest", "hi", "general", 1800),
    ("Amu TV", "https://amu.tv/feed/", "en", "general", 1800),
    # 동남아
    ("Bangkok Post", "https://www.bangkokpost.com/rss/data/most-recent.xml", "en", "general", 1200),
    ("Khaosod English", "https://www.khaosodenglish.com/feed/", "en", "general", 1800),
    ("Matichon", "https://www.matichon.co.th/feed", "th", "general", 1800),
    ("VnExpress", "https://vnexpress.net/rss/the-gioi.rss", "vi", "general", 1200),
    ("VnExpress", "https://e.vnexpress.net/rss/world.rss", "en", "general", 1800),
    ("Thanh Niên", "https://thanhnien.vn/rss/the-gioi.rss", "vi", "general", 1800),
    ("Inquirer", "https://www.inquirer.net/fullfeed", "en", "general", 1200),
    ("Philstar", "https://www.philstar.com/rss/headlines", "en", "general", 1800),
    ("GMA", "https://data.gmanetwork.com/gno/rss/news/world/feed.xml", "en", "general", 1800),
    ("CNN Indonesia", "https://www.cnnindonesia.com/internasional/rss", "id", "general", 1800),
    ("Malay Mail", "https://www.malaymail.com/feed/rss/", "en", "general", 1800),
    ("Free Malaysia Today", "https://www.freemalaysiatoday.com/feed/", "en", "general", 1800),
    ("Khmer Times", "https://www.khmertimeskh.com/feed/", "en", "general", 1800),
    # 동아시아
    ("自由時報", "https://news.ltn.com.tw/rss/world.xml", "zh", "general", 1200),
    ("RTHK", "https://rthk.hk/rthk/news/rss/e_expressnews_einternational.xml", "en", "general", 1200),
    ("中新网", "https://www.chinanews.com.cn/rss/world.xml", "zh", "general", 1200),
    # 오세아니아
    ("RNZ", "https://www.rnz.co.nz/rss/world.xml", "en", "general", 1800),
    ("RNZ", "https://www.rnz.co.nz/rss/pacific.xml", "en", "general", 1800),
    # 공식
    ("UN News", "https://news.un.org/feed/subscribe/en/news/all/rss.xml", "en", "general", 1200),
    ("미 국방부", "https://www.defense.gov/DesktopModules/ArticleCS/RSS.ashx?max=10&ContentType=1&Site=945", "en", "general", 1200),
    ("ReliefWeb", "https://reliefweb.int/updates/rss.xml", "en", "general", 1800),
    # 국방
    ("War on the Rocks", "https://warontherocks.com/feed/", "en", "war", 1800),
    ("Task & Purpose", "https://taskandpurpose.com/feed/", "en", "war", 1800),
    ("Responsible Statecraft", "https://responsiblestatecraft.org/feed/", "en", "war", 1800),
    # 해운
    ("Marine Insight", "https://www.marineinsight.com/feed/", "en", "general", 1800),
    # 구글뉴스
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-GB&gl=GB&ceid=GB:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-IN&gl=IN&ceid=IN:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-AU&gl=AU&ceid=AU:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-CA&gl=CA&ceid=CA:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-ZA&gl=ZA&ceid=ZA:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-NG&gl=NG&ceid=NG:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-SG&gl=SG&ceid=SG:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-PH&gl=PH&ceid=PH:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-PK&gl=PK&ceid=PK:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=fr&gl=FR&ceid=FR:fr", "fr", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=de&gl=DE&ceid=DE:de", "de", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=it&gl=IT&ceid=IT:it", "it", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=es&gl=ES&ceid=ES:es", "es", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=es-419&gl=MX&ceid=MX:es-419", "es", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=es-419&gl=AR&ceid=AR:es-419", "es", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=pt-BR&gl=BR&ceid=BR:pt-419", "pt", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=pt-PT&gl=PT&ceid=PT:pt-150", "pt", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=nl&gl=NL&ceid=NL:nl", "nl", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=pl&gl=PL&ceid=PL:pl", "pl", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=tr&gl=TR&ceid=TR:tr", "tr", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=uk&gl=UA&ceid=UA:uk", "uk", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=ru&gl=RU&ceid=RU:ru", "ru", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=he&gl=IL&ceid=IL:he", "he", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=ar&gl=SA&ceid=SA:ar", "ar", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=ar&gl=EG&ceid=EG:ar", "ar", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=hi&gl=IN&ceid=IN:hi", "hi", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=id&gl=ID&ceid=ID:id", "id", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=vi&gl=VN&ceid=VN:vi", "vi", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=th&gl=TH&ceid=TH:th", "th", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=ms&gl=MY&ceid=MY:ms", "ms", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=ja&gl=JP&ceid=JP:ja", "ja", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=zh-TW&gl=TW&ceid=TW:zh-Hant", "zh", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=sv&gl=SE&ceid=SE:sv", "sv", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=cs&gl=CZ&ceid=CZ:cs", "cs", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=ro&gl=RO&ceid=RO:ro", "ro", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=el&gl=GR&ceid=GR:el", "el", "general", 1800),
    # ======== 10-27 2차 추가 (232개 피드) ========
    # 국제방송
    ("BBC 구자라트어", "https://feeds.bbci.co.uk/gujarati/rss.xml", "gu", "general", 1800),
    ("BBC 마라티어", "https://feeds.bbci.co.uk/marathi/rss.xml", "mr", "general", 1800),
    ("BBC 텔루구어", "https://feeds.bbci.co.uk/telugu/rss.xml", "te", "general", 1800),
    ("BBC 펀자브어", "https://feeds.bbci.co.uk/punjabi/rss.xml", "pa", "general", 1800),
    ("BBC 싱할라어", "https://feeds.bbci.co.uk/sinhala/rss.xml", "si", "general", 1800),
    ("BBC 티그리냐어", "https://feeds.bbci.co.uk/tigrinya/rss.xml", "ti", "general", 1800),
    ("BBC 오로모어", "https://feeds.bbci.co.uk/afaanoromoo/rss.xml", "om", "general", 1800),
    ("BBC 이그보어", "https://feeds.bbci.co.uk/igbo/rss.xml", "ig", "general", 1800),
    ("BBC 요루바어", "https://feeds.bbci.co.uk/yoruba/rss.xml", "yo", "general", 1800),
    ("BBC 가후자(르완다어)", "https://feeds.bbci.co.uk/gahuza/rss.xml", "rw", "general", 1800),
    ("RFE/RL", "https://www.rferl.org/api/", "en", "general", 1200),
    ("라디오 스보보다", "https://www.svoboda.org/api/", "ru", "general", 1200),
    ("라디오 파르다", "https://www.radiofarda.com/api/", "fa", "general", 1200),
    ("커런트 타임", "https://www.currenttime.tv/api/", "ru", "general", 1200),
    ("VOA", "https://www.voanews.com/api/", "en", "general", 1200),
    # 통신사
    ("APP 파키스탄", "https://www.app.com.pk/feed/", "en", "general", 1800),
    ("Prensa Latina", "https://www.prensa-latina.cu/feed/", "es", "general", 1800),
    ("SANA", "https://sana.sy/en/?feed=rss2", "en", "general", 1800),
    # 동아시아
    ("ETtoday", "https://feeds.feedburner.com/ettoday/global", "zh", "general", 1200),
    ("明報", "https://news.mingpao.com/rss/ins/s00005.xml", "zh", "general", 1800),
    ("TBS NEWS DIG", "https://newsdig.tbs.co.jp/list/feed/rss", "ja", "general", 1200),
    ("東洋経済", "https://toyokeizai.net/list/feed/rss", "ja", "general", 1800),
    ("Japan Forward", "https://japan-forward.com/feed/", "en", "general", 1800),
    ("Asia Times", "https://asiatimes.com/feed/", "en", "general", 1200),
    ("The Interpreter", "https://www.lowyinstitute.org/the-interpreter/rss.xml", "en", "general", 1800),
    # 동남아
    ("VietnamPlus", "https://www.vietnamplus.vn/rss/thegioi-209.rss", "vi", "general", 1200),
    ("VietnamNet", "https://vietnamnet.vn/rss/the-gioi.rss", "vi", "general", 1800),
    ("Thairath", "https://www.thairath.co.th/rss/news", "th", "general", 1200),
    ("Myanmar Now", "https://myanmar-now.org/en/feed/", "en", "general", 1800),
    ("DVB", "https://english.dvb.no/feed/", "en", "general", 1800),
    ("Laotian Times", "https://laotiantimes.com/feed/", "en", "general", 1800),
    ("Phnom Penh Post", "https://www.phnompenhpost.com/rss", "en", "general", 1800),
    ("Republika", "https://www.republika.co.id/rss", "id", "general", 1800),
    ("Malaysiakini", "https://www.malaysiakini.com/rss/en/news.rss", "en", "general", 1800),
    ("New Straits Times", "https://www.nst.com.my/feed", "en", "general", 1800),
    ("Berita Harian", "https://www.bharian.com.my/feed", "ms", "general", 1800),
    # 남아시아
    ("ARY News", "https://arynews.tv/feed/", "en", "general", 1200),
    ("Scroll", "https://feeds.feedburner.com/ScrollinArticles.rss", "en", "general", 1800),
    ("Aaj Tak", "https://www.aajtak.in/rssfeeds/?id=home", "hi", "general", 1200),
    ("Amar Ujala", "https://www.amarujala.com/rss/world-news.xml", "hi", "general", 1800),
    ("Himalayan Times", "https://thehimalayantimes.com/rssFeed/15", "en", "general", 1800),
    # 중앙아시아
    ("Tengrinews", "https://tengrinews.kz/news.rss", "ru", "general", 1200),
    ("24.kg", "https://24.kg/rss/", "ru", "general", 1800),
    ("AKIpress", "https://akipress.com/rss/news.rss", "en", "general", 1800),
    ("Gazeta.uz", "https://www.gazeta.uz/ru/rss/", "ru", "general", 1800),
    ("Kun.uz", "https://kun.uz/news/rss", "uz", "general", 1800),
    ("Asia-Plus", "https://asiaplustj.info/ru/rss", "ru", "general", 1800),
    ("Times of Central Asia", "https://timesca.com/feed/", "en", "general", 1800),
    # 캅카스
    ("OC Media", "https://oc-media.org/feed/", "en", "general", 1800),
    ("JAMnews", "https://jam-news.net/feed/", "en", "general", 1800),
    ("news.am", "https://news.am/eng/rss/", "en", "general", 1800),
    # 동유럽
    ("Fontanka", "https://fontanka.ru/rss-feeds/rss.xml", "ru", "general", 1200),
    ("Mediazona", "https://zona.media/rss", "ru", "general", 1800),
    ("The Insider", "https://theins.ru/feed", "ru", "general", 1800),
    ("Zerkalo", "https://news.zerkalo.io/rss/all.rss", "ru", "general", 1800),
    ("NV", "https://nv.ua/ukr/rss/all.xml", "uk", "general", 1200),
    ("Suspilne", "https://suspilne.media/rss/all.rss", "uk", "general", 1200),
    ("Euromaidan Press", "https://euromaidanpress.com/feed/", "en", "general", 1800),
    ("NewsMaker", "https://newsmaker.md/feed/", "ru", "general", 1800),
    # 유럽
    ("N1 세르비아", "https://n1info.rs/feed/", "sr", "general", 1800),
    ("B92", "https://www.b92.net/info/rss/vesti.xml", "sr", "general", 1800),
    ("Index.hr", "https://www.index.hr/rss", "hr", "general", 1800),
    ("Jutarnji list", "https://www.jutarnji.hr/feed", "hr", "general", 1800),
    ("24ur", "https://www.24ur.com/rss", "sl", "general", 1800),
    ("RTV SLO", "https://img.rtvslo.si/feeds/00.xml", "sl", "general", 1800),
    ("Vijesti", "https://www.vijesti.me/rss", "sr", "general", 1800),
    ("Koha", "https://www.koha.net/rss", "sq", "general", 1800),
    ("BalkanWeb", "https://www.balkanweb.com/feed/", "sq", "general", 1800),
    ("Dnevnik 불가리아", "https://www.dnevnik.bg/rss/", "bg", "general", 1800),
    ("SME", "https://www.sme.sk/rss-title", "sk", "general", 1800),
    ("Aktuality.sk", "https://www.aktuality.sk/rss/", "sk", "general", 1800),
    ("Rzeczpospolita", "https://www.rp.pl/rss_main", "pl", "general", 1800),
    ("Onet", "https://wiadomosci.onet.pl/.feed", "pl", "general", 1800),
    ("Polsat News", "https://www.polsatnews.pl/rss/swiat.xml", "pl", "general", 1800),
    ("LRT", "https://www.lrt.lt/en/news-in-english?rss", "en", "general", 1800),
    ("Postimees", "https://news.postimees.ee/rss", "en", "general", 1800),
    ("Hungary Today", "https://hungarytoday.hu/feed/", "en", "general", 1800),
    ("RÚV", "https://www.ruv.is/rss/frettir", "is", "general", 1800),
    ("Aftonbladet", "https://rss.aftonbladet.se/rss2/small/pages/sections/senastenytt/", "sv", "general", 1200),
    ("Dagens Nyheter", "https://www.dn.se/rss/", "sv", "general", 1800),
    ("VG", "https://www.vg.no/rss/feed/", "no", "general", 1200),
    ("Aftenposten", "https://www.aftenposten.no/rss", "no", "general", 1800),
    ("Politiken", "https://politiken.dk/rss/udland.rss", "da", "general", 1800),
    ("Ilta-Sanomat", "https://www.is.fi/rss/ulkomaat.xml", "fi", "general", 1800),
    ("20 Minutes", "https://www.20minutes.fr/feeds/rss-monde.xml", "fr", "general", 1800),
    ("BFMTV", "https://www.bfmtv.com/rss/international/", "fr", "general", 1200),
    ("L'Express", "https://www.lexpress.fr/arc/outboundfeeds/rss/monde.xml", "fr", "general", 1800),
    ("La Croix", "https://www.la-croix.com/RSS/UNIVERS_WMON", "fr", "general", 1800),
    ("Deutschlandfunk", "https://www.deutschlandfunk.de/nachrichten-100.rss", "de", "general", 1200),
    ("ZDF heute", "https://www.zdf.de/rss/zdf/nachrichten", "de", "general", 1200),
    ("Focus", "https://rss.focus.de/politik/ausland/", "de", "general", 1800),
    ("Stern", "https://www.stern.de/feed/standard/politik/", "de", "general", 1800),
    ("taz", "https://taz.de/!p4615;rss/", "de", "general", 1800),
    ("Handelsblatt", "https://www.handelsblatt.com/contentexport/feed/politik", "de", "general", 1800),
    ("Die Presse", "https://www.diepresse.com/rss/ausland", "de", "general", 1800),
    ("RTS Info", "https://www.rts.ch/info/monde/?format=rss/news", "fr", "general", 1800),
    ("AGI", "https://www.agi.it/estero/rss", "it", "general", 1800),
    ("20minutos", "https://www.20minutos.es/rss/internacional/", "es", "general", 1800),
    ("El Confidencial", "https://rss.elconfidencial.com/mundo/", "es", "general", 1800),
    ("elDiario.es", "https://www.eldiario.es/rss/internacional/", "es", "general", 1800),
    ("El Periódico", "https://www.elperiodico.com/es/rss/internacional/rss.xml", "es", "general", 1800),
    ("NRC", "https://www.nrc.nl/rss/", "nl", "general", 1800),
    ("AD", "https://www.ad.nl/buitenland/rss.xml", "nl", "general", 1800),
    ("RTBF", "https://rss.rtbf.be/article/rss/highlight_rtbf_info.xml", "fr", "general", 1800),
    ("HLN", "https://www.hln.be/buitenland/rss.xml", "nl", "general", 1800),
    ("Irish Times", "https://www.irishtimes.com/arc/outboundfeeds/feed-world/?outputType=xml", "en", "general", 1800),
    ("Irish Independent", "https://www.independent.ie/world-news/rss/", "en", "general", 1800),
    ("Daily Mail", "https://www.dailymail.co.uk/news/worldnews/index.rss", "en", "general", 1200),
    ("Evening Standard", "https://www.standard.co.uk/rss", "en", "general", 1800),
    ("i News", "https://inews.co.uk/news/world/feed", "en", "general", 1800),
    ("ERT", "https://www.ertnews.gr/feed/", "el", "general", 1800),
    ("in.gr", "https://www.in.gr/feed/", "el", "general", 1800),
    ("Proto Thema", "https://www.protothema.gr/rss/", "el", "general", 1800),
    # 중동
    ("Habertürk", "https://www.haberturk.com/rss/kategori/dunya.xml", "tr", "general", 1800),
    ("TRT Haber", "https://www.trthaber.com/dunya_articles.rss", "tr", "general", 1200),
    ("Turkish Minute", "https://www.turkishminute.com/feed/", "en", "general", 1800),
    ("Hürriyet Daily News", "https://www.hurriyetdailynews.com/rss/world", "en", "general", 1800),
    ("Arutz Sheva", "https://www.israelnationalnews.com/Rss.aspx?act=.1", "en", "general", 1200),
    ("Iraqi News", "https://www.iraqinews.com/feed/", "en", "general", 1800),
    ("Roya News", "https://en.royanews.tv/rss", "ar", "general", 1800),
    ("Mada Masr", "https://www.madamasr.com/en/feed/", "en", "general", 1800),
    ("Libya Herald", "https://libyaherald.com/feed/", "en", "general", 1800),
    ("TSA Algérie", "https://www.tsa-algerie.com/feed/", "fr", "general", 1800),
    ("Hespress 아랍어", "https://www.hespress.com/feed", "ar", "general", 1800),
    ("Al Bawaba", "https://www.albawaba.com/rss/all", "en", "general", 1800),
    ("Sabq", "https://sabq.org/api/rss/articles", "ar", "general", 1800),
    ("Dabanga", "https://www.dabangasudan.org/en/feed", "en", "general", 1800),
    ("Radio Tamazuj", "https://www.radiotamazuj.org/en/feed", "en", "general", 1800),
    # 아프리카
    ("Channels TV", "https://www.channelstv.com/feed/", "en", "general", 1800),
    ("Daily Trust", "https://dailytrust.com/feed/", "en", "general", 1800),
    ("ThisDay", "https://www.thisdaylive.com/index.php/feed/", "en", "general", 1800),
    ("MyJoyOnline", "https://www.myjoyonline.com/feed/", "en", "general", 1800),
    ("The Standard 케냐", "https://www.standardmedia.co.ke/rss/headlines.php", "en", "general", 1800),
    ("Nation Africa", "https://nation.africa/kenya/rss.xml", "en", "general", 1800),
    ("Actualite.cd", "https://actualite.cd/rss.xml", "fr", "general", 1800),
    ("IOL", "https://iol.co.za/rss/", "en", "general", 1800),
    ("Club of Mozambique", "https://clubofmozambique.com/feed/", "en", "general", 1800),
    ("The Africa Report", "https://www.theafricareport.com/feed/", "en", "general", 1800),
    ("Le Monde Afrique", "https://www.lemonde.fr/afrique/rss_full.xml", "fr", "general", 1800),
    ("RFI 아프리카", "https://www.rfi.fr/fr/afrique/rss", "fr", "general", 1800),
    ("Fana", "https://www.fanabc.com/english/feed/", "en", "general", 1800),
    ("Lusaka Times", "https://www.lusakatimes.com/feed/", "en", "general", 1800),
    ("Journal du Cameroun", "https://www.journalducameroun.com/feed/", "fr", "general", 1800),
    # 미주
    ("Christian Science Monitor", "https://rss.csmonitor.com/feeds/world", "en", "general", 1800),
    ("Washington Times", "https://www.washingtontimes.com/rss/headlines/news/world/", "en", "general", 1800),
    ("La Presse", "https://www.lapresse.ca/international/rss", "fr", "general", 1800),
    ("Prensa Libre", "https://www.prensalibre.com/feed/", "es", "general", 1800),
    ("La Nación 코스타리카", "https://www.nacion.com/arc/outboundfeeds/rss/?outputType=xml", "es", "general", 1800),
    ("Diario Libre", "https://www.diariolibre.com/rss/portada.xml", "es", "general", 1800),
    ("Jamaica Gleaner", "https://jamaica-gleaner.com/feed/rss.xml", "en", "general", 1800),
    ("Granma", "https://www.granma.cu/feed", "es", "general", 1800),
    ("El Nacional 베네수엘라", "https://www.elnacional.com/feed/", "es", "general", 1800),
    ("Semana", "https://www.semana.com/arc/outboundfeeds/rss/?outputType=xml", "es", "general", 1800),
    ("El Universo", "https://www.eluniverso.com/arc/outboundfeeds/rss/?outputType=xml", "es", "general", 1800),
    ("La República 페루", "https://larepublica.pe/rss/mundo.xml", "es", "general", 1800),
    ("RPP", "https://rpp.pe/rss", "es", "general", 1800),
    ("BioBioChile", "https://feeds.feedburner.com/radiobiobio/NNeJ", "es", "general", 1800),
    ("Perfil", "https://www.perfil.com/feed", "es", "general", 1800),
    ("Estadão", "https://www.estadao.com.br/arc/outboundfeeds/feeds/rss/sections/internacional/?outputType=xml", "pt", "general", 1800),
    ("Poder360", "https://www.poder360.com.br/feed/", "pt", "general", 1800),
    ("O Globo", "https://oglobo.globo.com/rss/oglobo", "pt", "general", 1800),
    # 오세아니아
    ("1News", "https://www.1news.co.nz/arc/outboundfeeds/rss/?outputType=xml", "en", "general", 1800),
    ("Post-Courier", "https://www.postcourier.com.pg/feed/", "en", "general", 1800),
    ("SBS News", "https://www.sbs.com.au/news/topic/world/feed", "en", "general", 1800),
    # 공식
    ("영국 외무부 여행권고", "https://www.gov.uk/foreign-travel-advice.atom", "en", "general", 1800),
    ("미 국무부", "https://www.state.gov/rss-feed/press-releases/feed/", "en", "general", 1800),
    ("백악관", "https://www.whitehouse.gov/news/feed/", "en", "general", 1800),
    # 국방
    ("Naval News", "https://www.navalnews.com/feed/", "en", "war", 1800),
    ("The Aviationist", "https://theaviationist.com/feed/", "en", "war", 1800),
    ("Long War Journal", "https://www.longwarjournal.org/feed", "en", "war", 1800),
    ("Air & Space Forces", "https://www.airandspaceforces.com/feed/", "en", "war", 1800),
    ("C4ISRNet", "https://www.c4isrnet.com/arc/outboundfeeds/rss/?outputType=xml", "en", "war", 1800),
    ("UK Defence Journal", "https://ukdefencejournal.org.uk/feed/", "en", "war", 1800),
    ("Defence Blog", "https://defence-blog.com/feed/", "en", "war", 1800),
    ("Just Security", "https://www.justsecurity.org/feed/", "en", "general", 1800),
    ("Atlantic Council", "https://www.atlanticcouncil.org/feed/", "en", "general", 1800),
    # 해운
    ("Seatrade Maritime", "https://www.seatrade-maritime.com/rss.xml", "en", "general", 1800),
    ("MarineLink", "https://www.marinelink.com/news/rss", "en", "general", 1800),
    ("Offshore Energy", "https://www.offshore-energy.biz/feed/", "en", "general", 1800),
    ("Container News", "https://container-news.com/feed/", "en", "general", 1800),
    # 에너지
    ("World Nuclear News", "https://www.world-nuclear-news.org/rss", "en", "general", 1800),
    # 사이버
    ("The Record", "https://therecord.media/feed/", "en", "general", 1800),
    ("BleepingComputer", "https://www.bleepingcomputer.com/feed/", "en", "general", 1800),
    ("CyberScoop", "https://cyberscoop.com/feed/", "en", "general", 1800),
    ("The Hacker News", "https://feeds.feedburner.com/TheHackersNews", "en", "general", 1800),
    # 구글뉴스
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-NZ&gl=NZ&ceid=NZ:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-IE&gl=IE&ceid=IE:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-KE&gl=KE&ceid=KE:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-GH&gl=GH&ceid=GH:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-TZ&gl=TZ&ceid=TZ:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-UG&gl=UG&ceid=UG:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-ZW&gl=ZW&ceid=ZW:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-ET&gl=ET&ceid=ET:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-NA&gl=NA&ceid=NA:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-BW&gl=BW&ceid=BW:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-IL&gl=IL&ceid=IL:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-ID&gl=ID&ceid=ID:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-MY&gl=MY&ceid=MY:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=lv&gl=LV&ceid=LV:lv", "lv", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=lt&gl=LT&ceid=LT:lt", "lt", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=bn&gl=BD&ceid=BD:bn", "bn", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=ta&gl=IN&ceid=IN:ta", "ta", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=te&gl=IN&ceid=IN:te", "te", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=ml&gl=IN&ceid=IN:ml", "ml", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=mr&gl=IN&ceid=IN:mr", "mr", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=bn&gl=IN&ceid=IN:bn", "bn", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=fr-CA&gl=CA&ceid=CA:fr", "fr", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=fr&gl=BE&ceid=BE:fr", "fr", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=nl&gl=BE&ceid=BE:nl", "nl", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=de&gl=CH&ceid=CH:de", "de", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=fr&gl=CH&ceid=CH:fr", "fr", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=de&gl=AT&ceid=AT:de", "de", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=hu&gl=HU&ceid=HU:hu", "hu", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=sk&gl=SK&ceid=SK:sk", "sk", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=sl&gl=SI&ceid=SI:sl", "sl", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=sr&gl=RS&ceid=RS:sr", "sr", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=bg&gl=BG&ceid=BG:bg", "bg", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=no&gl=NO&ceid=NO:no", "no", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=es-419&gl=CL&ceid=CL:es-419", "es", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=es-419&gl=CO&ceid=CO:es-419", "es", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=es-419&gl=PE&ceid=PE:es-419", "es", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=es-419&gl=VE&ceid=VE:es-419", "es", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=es-419&gl=CU&ceid=CU:es-419", "es", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=es-419&gl=US&ceid=US:es-419", "es", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=ar&gl=LB&ceid=LB:ar", "ar", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=ar&gl=AE&ceid=AE:ar", "ar", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=fr&gl=MA&ceid=MA:fr", "fr", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=fr&gl=SN&ceid=SN:fr", "fr", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=zh-HK&gl=HK&ceid=HK:zh-Hant", "zh", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=zh-CN&gl=CN&ceid=CN:zh-Hans", "zh", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/WORLD?hl=ru&gl=UA&ceid=UA:ru", "ru", "general", 1800),
    # ======== 10-27 3차 추가 (168개 피드) ========
    # 국제방송
    ("DW 알바니아어", "https://rss.dw.com/rdf/rss-alb-all", "sq", "general", 1800),
    ("DW 보스니아어", "https://rss.dw.com/rdf/rss-bos-all", "bs", "general", 1800),
    ("DW 다리어", "https://rss.dw.com/rdf/rss-dar-all", "fa", "general", 1800),
    ("DW 루마니아어", "https://rss.dw.com/rdf/rss-rom-all", "ro", "general", 1800),
    ("DW 세르비아어", "https://rss.dw.com/rdf/rss-ser-all", "sr", "general", 1800),
    ("DW 벵골어", "https://rss.dw.com/rdf/rss-ben-all", "bn", "general", 1800),
    ("DW 그리스어", "https://rss.dw.com/rdf/rss-gre-all", "el", "general", 1800),
    ("RFI 루마니아어", "https://www.rfi.fr/ro/rss", "ro", "general", 1800),
    ("RFI 하우사어", "https://www.rfi.fr/ha/rss", "ha", "general", 1800),
    ("RFI 스와힐리어", "https://www.rfi.fr/sw/rss", "sw", "general", 1800),
    ("RFI 크메르어", "https://www.rfi.fr/km/rss", "km", "general", 1800),
    ("RFI 포르투갈어(아프리카)", "https://www.rfi.fr/pt/rss", "pt", "general", 1800),
    ("RFI 우크라이나어", "https://www.rfi.fr/uk/rss", "uk", "general", 1800),
    ("Euronews 프랑스어", "https://fr.euronews.com/rss", "fr", "general", 1200),
    ("Euronews 포르투갈어", "https://pt.euronews.com/rss", "pt", "general", 1800),
    ("Euronews 튀르키예어", "https://tr.euronews.com/rss", "tr", "general", 1800),
    ("라디오 스보보다(우크라이나)", "https://www.radiosvoboda.org/api/", "uk", "general", 1200),
    ("라디오 스바보다(벨라루스)", "https://www.svaboda.org/api/", "be", "general", 1800),
    ("라디오 타비수플레바(조지아)", "https://www.radiotavisupleba.ge/api/", "ka", "general", 1800),
    ("아자투티운(아르메니아)", "https://www.azatutyun.am/api/", "en", "general", 1800),
    ("아자들리크(아제르바이잔)", "https://www.azadliq.org/api/", "az", "general", 1800),
    ("아자티크(카자흐)", "https://www.azattyq.org/api/", "kk", "general", 1800),
    ("아자티크(키르기스)", "https://www.azattyk.org/api/", "ky", "general", 1800),
    ("오조디(타지크)", "https://www.ozodi.org/api/", "tg", "general", 1800),
    ("오조들리크(우즈베크)", "https://www.ozodlik.org/api/", "uz", "general", 1800),
    ("아자트하바르(투르크멘)", "https://www.azathabar.com/api/", "tk", "general", 1800),
    ("유럽 자유 라디오(몰도바)", "https://www.europalibera.md/api/", "ro", "general", 1800),
    ("유럽 자유 라디오(발칸)", "https://www.slobodnaevropa.org/api/", "sr", "general", 1800),
    ("크림 레알리", "https://ru.krymr.com/api/", "ru", "general", 1800),
    ("라디오 마샬(파키스탄 파슈토)", "https://mashaal.rferl.org/api/", "ps", "general", 1800),
    ("VOA 중국어", "https://www.voachinese.com/api/", "zh", "general", 1200),
    ("VOA 페르시아어", "https://ir.voanews.com/api/", "fa", "general", 1800),
    ("VOA 우크라이나어", "https://www.holosameryky.com/api/", "uk", "general", 1800),
    ("RT 스페인어", "https://actualidad.rt.com/feeds/all.rss", "es", "general", 1200),
    ("RT 러시아어", "https://russian.rt.com/rss", "ru", "general", 1200),
    ("아나돌루 러시아어", "https://www.aa.com.tr/ru/rss/default?cat=guncel", "ru", "general", 1800),
    ("아나돌루 프랑스어", "https://www.aa.com.tr/fr/rss/default?cat=guncel", "fr", "general", 1800),
    ("아나돌루 페르시아어", "https://www.aa.com.tr/fa/rss/default?cat=guncel", "fa", "general", 1800),
    ("아나돌루 보스니아어", "https://www.aa.com.tr/ba/rss/default?cat=guncel", "bs", "general", 1800),
    ("Al Jazeera Balkans", "https://balkans.aljazeera.net/rss.xml", "bs", "general", 1800),
    ("Independent Persian", "https://www.independentpersian.com/rss.xml", "fa", "general", 1800),
    ("Independent Arabia", "https://www.independentarabia.com/rss.xml", "ar", "general", 1800),
    ("Independent Türkçe", "https://www.indyturk.com/rss.xml", "tr", "general", 1800),
    # 한국 관련
    ("Korea Times", "https://feed.koreatimes.co.kr/k/allnews.xml", "en", "general", 1200),
    ("Korea Pro", "https://koreapro.org/feed/", "en", "general", 1800),
    # 동아시아
    ("FNNプライムオンライン", "https://www.fnn.jp/list/feed/rss", "ja", "general", 1200),
    ("首相官邸", "https://www.kantei.go.jp/index-jnews.rdf", "ja", "general", 1800),
    ("纽约时报中文网", "https://cn.nytimes.com/rss/", "zh", "general", 1800),
    ("公視新聞", "https://news.pts.org.tw/xml/newsfeed.xml", "zh", "general", 1200),
    ("新頭殼", "https://newtalk.tw/rss/all", "zh", "general", 1800),
    ("星島", "https://www.stheadline.com/rss", "zh", "general", 1800),
    # 동남아
    ("Dân Trí", "https://dantri.com.vn/rss/the-gioi.rss", "vi", "general", 1800),
    ("Prachatai English", "https://prachataienglish.com/rss.xml", "en", "general", 1800),
    ("Manila Times", "https://www.manilatimes.net/news/feed/", "en", "general", 1800),
    ("Liputan6", "https://feed.liputan6.com/rss/news", "id", "general", 1800),
    ("Antara 인도네시아어", "https://www.antaranews.com/rss/terkini.xml", "id", "general", 1200),
    # 남아시아
    ("Business Recorder", "https://www.brecorder.com/feeds/latest-news", "en", "general", 1800),
    ("Daily Times 파키스탄", "https://dailytimes.com.pk/feed/", "en", "general", 1800),
    ("Navbharat Times", "https://navbharattimes.indiatimes.com/langapi/sitemap/gstandrssfeed.xml", "hi", "general", 1800),
    ("Onlinekhabar English", "https://english.onlinekhabar.com/feed", "en", "general", 1800),
    # 중앙아시아
    ("Daryo", "https://daryo.uz/en/rss-full/", "en", "general", 1800),
    ("UzDaily", "https://www.uzdaily.uz/en/rss/", "en", "general", 1800),
    ("Vlast.kz", "https://vlast.kz/feed/", "ru", "general", 1800),
    # 캅카스
    ("Armenian Weekly", "https://armenianweekly.com/feed/", "en", "general", 1800),
    # 동유럽
    ("MK", "https://www.mk.ru/rss/index.xml", "ru", "general", 1800),
    ("AiF", "https://aif.ru/rss/all.php", "ru", "general", 1800),
    ("The Bell", "https://thebell.io/feed", "ru", "general", 1800),
    ("TV Rain", "https://tvrain.ru/export/rss/all.xml", "ru", "general", 1800),
    ("ZN.ua", "https://zn.ua/rss/full.rss", "uk", "general", 1800),
    ("TSN", "https://tsn.ua/rss/full.rss", "uk", "general", 1200),
    ("Ziarul de Gardă", "https://www.zdg.md/feed/", "ro", "general", 1800),
    # 유럽
    ("Wirtualna Polska", "https://wiadomosci.wp.pl/rss.xml", "pl", "general", 1800),
    ("Novinky", "https://www.novinky.cz/rss", "cs", "general", 1800),
    ("Radio Prague International", "https://english.radio.cz/rcz-rss/en", "en", "general", 1800),
    ("Index.hu", "https://index.hu/24ora/rss/", "hu", "general", 1800),
    ("444", "https://444.hu/feed", "hu", "general", 1800),
    ("Magyar Nemzet", "https://magyarnemzet.hu/feed/", "hu", "general", 1800),
    ("G4Media", "https://www.g4media.ro/feed", "ro", "general", 1800),
    ("Mediapool", "https://www.mediapool.bg/rss", "bg", "general", 1800),
    ("Naftemporiki", "https://www.naftemporiki.gr/feed/", "el", "general", 1800),
    ("Danas", "https://www.danas.rs/feed/", "sr", "general", 1800),
    ("Večernji list", "https://www.vecernji.hr/feeds/latest", "hr", "general", 1800),
    ("Telegrafi", "https://telegrafi.com/feed/", "sq", "general", 1800),
    ("15min", "https://www.15min.lt/rss", "lt", "general", 1800),
    ("Le Temps", "https://www.letemps.ch/articles.rss", "fr", "general", 1800),
    ("20 Minuten", "https://partner-feeds.20min.ch/rss/20minuten/ausland", "de", "general", 1800),
    ("t-online", "https://www.t-online.de/nachrichten/ausland/feed.rss", "de", "general", 1800),
    ("Augen geradeaus!", "https://augengeradeaus.net/feed/", "de", "war", 1800),
    ("TF1 Info", "https://www.tf1info.fr/feeds/rss-une.xml", "fr", "general", 1800),
    ("Opex360", "https://www.opex360.com/feed/", "fr", "war", 1800),
    ("Le Grand Continent", "https://legrandcontinent.eu/fr/feed/", "fr", "general", 1800),
    ("Trouw", "https://www.trouw.nl/buitenland/rss.xml", "nl", "general", 1800),
    ("NU.nl", "https://www.nu.nl/rss/Buitenland", "nl", "general", 1800),
    ("TheJournal.ie", "https://www.thejournal.ie/feed/", "en", "general", 1800),
    ("Mirror", "https://www.mirror.co.uk/news/world-news/?service=rss", "en", "general", 1800),
    ("Daily Express", "https://www.express.co.uk/posts/rss/78/world", "en", "general", 1800),
    ("The Conversation", "https://theconversation.com/global/articles.atom", "en", "general", 1800),
    ("RUSI", "https://www.rusi.org/rss/latest-commentary.xml", "en", "war", 1800),
    ("Expressen", "https://feeds.expressen.se/nyheter/", "sv", "general", 1800),
    ("Svenska Dagbladet", "https://www.svd.se/feed/articles.rss", "sv", "general", 1800),
    ("Iltalehti", "https://www.iltalehti.fi/rss/ulkomaat.xml", "fi", "general", 1800),
    ("La Razón", "https://www.larazon.es/?outputType=xml", "es", "general", 1800),
    ("El Español", "https://www.elespanol.com/rss/mundo/", "es", "general", 1800),
    ("Infodefensa", "https://www.infodefensa.com/feed/all", "es", "war", 1800),
    ("TGCom24", "https://www.tgcom24.mediaset.it/rss/mondo.xml", "it", "general", 1800),
    ("Analisi Difesa", "https://www.analisidifesa.it/feed/", "it", "war", 1800),
    ("Formiche", "https://formiche.net/feed/", "it", "general", 1800),
    # 중동
    ("Yeni Şafak", "https://www.yenisafak.com/rss?xml=dunya", "tr", "general", 1800),
    ("JNS", "https://www.jns.org/feed/", "en", "general", 1800),
    ("Srugim", "https://www.srugim.co.il/feed", "he", "general", 1800),
    ("Mondoweiss", "https://mondoweiss.net/feed/", "en", "general", 1800),
    ("This is Beirut", "https://thisisbeirut.com.lb/rss/news", "en", "general", 1800),
    ("Syria Direct", "https://syriadirect.org/feed/", "en", "general", 1800),
    ("North Press Agency", "https://npasyria.com/en/feed/", "en", "general", 1800),
    ("Hamshahri", "https://www.hamshahrionline.ir/rss", "fa", "general", 1800),
    ("Asriran", "https://www.asriran.com/fa/rss/allnews", "fa", "general", 1800),
    ("IranWire", "https://iranwire.com/en/feed/", "en", "general", 1800),
    ("Daily News Egypt", "https://www.dailynewsegypt.com/feed/", "en", "general", 1800),
    ("Kapitalis", "https://kapitalis.com/tunisie/feed/", "fr", "general", 1800),
    ("Echorouk", "https://www.echoroukonline.com/feed", "ar", "general", 1800),
    ("TelQuel", "https://telquel.ma/feed", "fr", "general", 1800),
    ("Sudans Post", "https://www.sudanspost.com/feed/", "en", "general", 1800),
    ("Eye Radio", "https://www.eyeradio.org/feed/", "en", "general", 1800),
    # 아프리카
    ("Somali Guardian", "https://somaliguardian.com/feed/", "en", "general", 1800),
    ("Hiiraan Online", "https://hiiraan.com/news.xml", "en", "general", 1800),
    ("Daily News 탄자니아", "https://dailynews.co.tz/feed/", "en", "general", 1800),
    ("KT Press", "https://www.ktpress.rw/feed/", "en", "general", 1800),
    ("Iwacu", "https://www.iwacu-burundi.org/feed/", "fr", "general", 1800),
    ("Cameroon News Agency", "https://cameroonnewsagency.com/feed/", "en", "general", 1800),
    ("Tchadinfos", "https://tchadinfos.com/feed/", "fr", "general", 1800),
    ("Leadership", "https://leadership.ng/feed/", "en", "general", 1800),
    ("HumAngle", "https://humanglemedia.com/feed/", "en", "war", 1800),
    ("Lefaso.net", "https://lefaso.net/spip.php?page=backend", "fr", "general", 1800),
    ("FrontPage Africa", "https://frontpageafricaonline.com/feed/", "en", "general", 1800),
    ("The Namibian", "https://www.namibian.com.na/feed/", "en", "general", 1800),
    ("Nyasa Times", "https://www.nyasatimes.com/feed/", "en", "general", 1800),
    ("Midi Madagasikara", "https://midi-madagasikara.mg/feed/", "fr", "general", 1800),
    # 미주
    ("HuffPost", "https://www.huffpost.com/section/world-news/feed", "en", "general", 1800),
    ("New York Post", "https://nypost.com/world-news/feed/", "en", "general", 1800),
    ("The Intercept", "https://theintercept.com/feed/?lang=en", "en", "general", 1800),
    ("Breitbart", "https://feeds.feedburner.com/breitbart", "en", "general", 1800),
    ("DefenseScoop", "https://defensescoop.com/feed/", "en", "war", 1800),
    ("SpaceNews", "https://spacenews.com/feed/", "en", "general", 1800),
    ("19FortyFive", "https://www.19fortyfive.com/feed/", "en", "war", 1800),
    ("Haiti Libre", "https://www.haitilibre.com/rss-flash-en.xml", "en", "general", 1800),
    ("Cubadebate", "http://www.cubadebate.cu/feed/", "es", "general", 1800),
    ("Diario de Cuba", "https://diariodecuba.com/rss.xml", "es", "general", 1800),
    ("El Pitazo", "https://elpitazo.net/feed/", "es", "general", 1800),
    ("TalCual", "https://talcualdigital.com/feed/", "es", "general", 1800),
    ("teleSUR", "https://www.telesurtv.net/feed/", "es", "general", 1800),
    ("Metrópoles", "https://www.metropoles.com/feed", "pt", "general", 1800),
    # 오세아니아
    ("The Age", "https://www.theage.com.au/rss/world.xml", "en", "general", 1800),
    ("ASPI Strategist", "https://www.aspistrategist.org.au/feed/", "en", "war", 1800),
    ("Islands Business", "https://islandsbusiness.com/feed/", "en", "general", 1800),
    # 항공
    ("AeroTime", "https://www.aerotime.aero/feed", "en", "general", 1800),
    ("Paddle Your Own Kanoo", "https://www.paddleyourownkanoo.com/feed/", "en", "general", 1800),
    ("View from the Wing", "https://viewfromthewing.com/feed/", "en", "general", 1800),
    ("Skift", "https://skift.com/feed/", "en", "general", 1800),
    ("EASA", "https://www.easa.europa.eu/en/newsroom-and-events/news/feed.xml", "en", "general", 1800),
    # 해운
    ("FreightWaves", "https://www.freightwaves.com/news/feed", "en", "general", 1800),
    ("Baird Maritime", "https://www.bairdmaritime.com/feed/", "en", "general", 1800),
    # 에너지
    ("LNG Prime", "https://lngprime.com/feed/", "en", "general", 1800),
    # 재난
    ("GDACS", "https://www.gdacs.org/xml/rss.xml", "en", "general", 1800),
    # 보건
    ("STAT", "https://www.statnews.com/feed/", "en", "general", 1800),
    # 사이버
    ("Dark Reading", "https://www.darkreading.com/rss.xml", "en", "general", 1800),
    ("SecurityWeek", "https://www.securityweek.com/feed/", "en", "general", 1800),
    ("Cloudflare 블로그", "https://blog.cloudflare.com/rss/", "en", "general", 1800),
    # ======== 10-27 4차 추가 (67개 피드) ========
    # 공관
    ("주일 미국대사관", "https://jp.usembassy.gov/feed/", "en", "general", 1800),
    ("주중 미국대사관", "https://china.usembassy-china.org.cn/feed/", "en", "general", 1800),
    ("주우크라이나 미국대사관", "https://ua.usembassy.gov/feed/", "en", "general", 1800),
    ("주이스라엘 미국대사관", "https://il.usembassy.gov/feed/", "en", "general", 1800),
    ("주레바논 미국대사관", "https://lb.usembassy.gov/feed/", "en", "general", 1800),
    ("주이라크 미국대사관", "https://iq.usembassy.gov/feed/", "en", "general", 1800),
    ("주사우디 미국대사관", "https://sa.usembassy.gov/feed/", "en", "general", 1800),
    ("주인도 미국대사관", "https://in.usembassy.gov/feed/", "en", "general", 1800),
    # 공식
    ("Army Inform", "https://armyinform.com.ua/feed/", "uk", "war", 1200),
    # 일본 지역
    ("沖縄タイムス", "https://www.okinawatimes.co.jp/list/feed/rss", "ja", "general", 1800),
    # 러시아 극동
    ("VL.ru", "http://www.newsvl.ru/rss", "ru", "general", 1800),
    ("PrimaMedia", "https://primamedia.ru/export/new/news_main43.rss", "ru", "general", 1800),
    ("DVhab", "https://www.dvnovosti.ru/rss/", "ru", "general", 1800),
    # 중국
    ("China Digital Times", "https://chinadigitaltimes.net/feed/", "en", "general", 1800),
    # 미국 태평양
    ("Honolulu Star-Advertiser", "https://www.staradvertiser.com/feed/", "en", "general", 1800),
    ("Pacific Island Times", "https://www.pacificislandtimes.com/blog-feed.xml", "en", "general", 1800),
    ("Anchorage Daily News", "https://www.adn.com/arc/outboundfeeds/rss/?outputType=xml", "en", "general", 1800),
    # 국방
    ("Middle East Monitor", "https://www.middleeastmonitor.com/feed/", "en", "general", 1800),
    ("FDD", "https://www.fdd.org/feed/", "en", "general", 1800),
    ("Jamestown Foundation", "https://jamestown.org/feed/", "en", "general", 1800),
    ("Naval Today", "https://www.navaltoday.com/feed/", "en", "war", 1800),
    ("Navy Lookout", "https://www.navylookout.com/feed/", "en", "war", 1800),
    ("VPK.name", "https://vpk.name/rss/", "ru", "war", 1800),
    # 싱크탱크
    ("AEI", "https://www.aei.org/feed/", "en", "general", 1800),
    ("Nautilus Institute", "https://nautilus.org/feed/", "en", "general", 1800),
    # 망명
    ("Phayul", "https://phayul.com/feed/", "en", "general", 1800),  # www 주소는 이 주소로 영구 넘김(301) — 느린 서버라 한 번 더 오가는 것을 줄임
    ("8am Media", "https://8am.media/eng/feed/", "en", "general", 1800),
    # 아시아
    ("Tatoli", "https://en.tatoli.tl/feed/", "en", "general", 1800),
    # 아프리카
    ("Agence Ecofin", "https://www.agenceecofin.com/component/obrss/agence-ecofin-full", "fr", "general", 1800),
    ("Sahara Medias", "https://saharamedias.net/feed/", "ar", "general", 1800),
    ("Expresso das Ilhas", "https://expressodasilhas.cv/rss", "pt", "general", 1800),
    ("Carta de Moçambique", "https://cartamz.com/feed/", "pt", "general", 1800),
    ("Le Mauricien", "https://www.lemauricien.com/feed/", "fr", "general", 1800),
    # 미주
    ("Barbados Today", "https://barbadostoday.bb/feed/", "en", "general", 1800),
    ("Gestión", "https://gestion.pe/arcio/rss/", "es", "general", 1800),
    # 오세아니아
    ("Tahiti Infos", "https://www.tahiti-infos.com/xml/syndication.rss", "fr", "general", 1800),
    # 유럽
    ("Gibraltar Chronicle", "https://www.chronicle.gi/feed/", "en", "general", 1800),
    ("Delo", "https://www.delo.si/rss", "sl", "general", 1800),
    # 구글뉴스
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=en-US&gl=US&ceid=US:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=en-GB&gl=GB&ceid=GB:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=ja&gl=JP&ceid=JP:ja", "ja", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=zh-TW&gl=TW&ceid=TW:zh-Hant", "zh", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=zh-HK&gl=HK&ceid=HK:zh-Hant", "zh", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=zh-CN&gl=CN&ceid=CN:zh-Hans", "zh", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=ru&gl=RU&ceid=RU:ru", "ru", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=uk&gl=UA&ceid=UA:uk", "uk", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=he&gl=IL&ceid=IL:he", "he", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=ar&gl=SA&ceid=SA:ar", "ar", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=ar&gl=AE&ceid=AE:ar", "ar", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=ar&gl=EG&ceid=EG:ar", "ar", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=ar&gl=LB&ceid=LB:ar", "ar", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=tr&gl=TR&ceid=TR:tr", "tr", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=en-IN&gl=IN&ceid=IN:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=en-PK&gl=PK&ceid=PK:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=en-PH&gl=PH&ceid=PH:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=id&gl=ID&ceid=ID:id", "id", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=vi&gl=VN&ceid=VN:vi", "vi", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=th&gl=TH&ceid=TH:th", "th", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=de&gl=DE&ceid=DE:de", "de", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=fr&gl=FR&ceid=FR:fr", "fr", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=pl&gl=PL&ceid=PL:pl", "pl", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=en-AU&gl=AU&ceid=AU:en", "en", "general", 1800),
    (None, "https://news.google.com/rss/headlines/section/topic/NATION?hl=en-SG&gl=SG&ceid=SG:en", "en", "general", 1800),
    # ======== 10-27 5차 추가 (45개 피드) ========
    # 공영방송
    ("STVR 뉴스", "https://spravy.stvr.sk/feed/", "sk", "general", 1800),
    ("IRIB News", "https://www.irib-news.ir/fa/rss/allnews", "fa", "general", 1800),
    ("PTV News 필리핀", "https://ptvnews.ph/feed/", "en", "general", 1800),
    ("RTM Berita", "https://berita.rtm.gov.my/feed/", "ms", "general", 1800),
    ("VTV", "https://vtv.vn/rss/home.rss", "vi", "general", 1800),
    ("MNB", "https://www.mnb.mn/rss.xml", "mn", "general", 1800),
    ("GBC 가나", "https://www.gbcghanaonline.com/feed/", "en", "general", 1800),
    ("FBC 피지", "https://www.fbcnews.com.fj/feed/", "en", "general", 1800),
    ("Vatican News", "https://www.vaticannews.va/en.rss.xml", "en", "general", 1800),
    # 국제방송
    ("UN News 프랑스어", "https://news.un.org/feed/subscribe/fr/news/all/rss.xml", "fr", "general", 1800),
    ("UN News 스페인어", "https://news.un.org/feed/subscribe/es/news/all/rss.xml", "es", "general", 1800),
    ("UN News 러시아어", "https://news.un.org/feed/subscribe/ru/news/all/rss.xml", "ru", "general", 1800),
    ("UN News 중국어", "https://news.un.org/feed/subscribe/zh/news/all/rss.xml", "zh", "general", 1800),
    ("UN News 아랍어", "https://news.un.org/feed/subscribe/ar/news/all/rss.xml", "ar", "general", 1800),
    ("UN News 포르투갈어", "https://news.un.org/feed/subscribe/pt/news/all/rss.xml", "pt", "general", 1800),
    ("UN News 스와힐리어", "https://news.un.org/feed/subscribe/sw/news/all/rss.xml", "sw", "general", 1800),
    ("Sputnik 스페인어", "https://noticiaslatam.lat/export/rss2/archive/index.xml", "es", "general", 1800),
    ("Sputnik 아랍어", "https://sarabic.ae/export/rss2/archive/index.xml", "ar", "general", 1800),
    ("Sputnik 아프리크", "https://fr.sputniknews.africa/export/rss2/archive/index.xml", "fr", "general", 1800),
    ("Sputnik 중국어", "https://sputniknews.cn/export/rss2/archive/index.xml", "zh", "general", 1800),
    ("Sputnik 인도", "https://sputniknews.in/export/rss2/archive/index.xml", "en", "general", 1800),
    ("Sputnik 브라질", "https://noticiabrasil.net.br/export/rss2/archive/index.xml", "pt", "general", 1800),
    ("Sputnik 페르시아어", "https://spnfa.ir/export/rss2/archive/index.xml", "fa", "general", 1800),
    ("TRT 아랍어", "https://www.trtarabi.com/feed/rss.xml", "ar", "general", 1800),
    ("TRT 러시아어", "https://www.trtrussian.com/feed/rss.xml", "ru", "general", 1800),
    ("TRT 프랑스어", "https://www.trtfrancais.com/feed/rss.xml", "fr", "general", 1800),
    ("TRT 독일어", "https://www.trtdeutsch.com/feed/rss.xml", "de", "general", 1800),
    # 카리브
    ("The Tribune 바하마", "https://www.tribune242.com/rss/headlines/", "en", "general", 1800),
    ("NOW Grenada", "https://nowgrenada.com/feed/", "en", "general", 1800),
    ("Antigua Observer", "https://antiguaobserver.com/feed/", "en", "general", 1800),
    ("Dominica News Online", "https://dominicanewsonline.com/news/feed/", "en", "general", 1800),
    ("iWitness News", "https://www.iwnsvg.com/feed/", "en", "general", 1800),
    ("Cayman Compass", "https://www.caymancompass.com/feed/", "en", "general", 1800),
    ("Kaieteur News", "https://www.kaieteurnewsonline.com/feed/", "en", "general", 1800),
    # 태평양
    ("Solomon Times", "https://www.solomontimes.com/rss/latest-news.xml", "en", "general", 1800),
    # 아프리카
    ("24h au Bénin", "https://www.24haubenin.info/spip.php?page=backend", "fr", "general", 1800),
    ("The Point 감비아", "https://thepoint.gm/posts/rss/xml", "en", "general", 1800),
    ("O Democrata 기니비사우", "https://www.odemocratagb.com/?feed=rss2", "pt", "general", 1800),
    ("Corbeau News", "https://www.corbeaunews-centrafrique.org/feed/", "fr", "general", 1800),
    ("Téla Nón", "https://www.telanon.info/feed/", "pt", "general", 1800),
    ("Lesotho Times", "https://lestimes.com/?feed=rss2", "en", "general", 1800),
    ("Times of Eswatini", "https://times.co.sz/feed/", "en", "general", 1800),
    # 유럽
    ("Diari d'Andorra", "https://www.diariandorra.ad/rss/home.xml", "ca", "general", 1800),
    # 중동
    ("News of Bahrain", "https://www.newsofbahrain.com/rss/en.xml", "en", "general", 1800),
    ("Yemen Monitor", "https://www.yemenmonitor.com/en/feed", "en", "general", 1800),
    # ======== 10-27 6차 추가 (60개 피드) ========
    # 일본
    ("朝雲新聞", "https://www.asagumo-news.com/blog-feed.xml", "ja", "war", 1800),
    ("文春オンライン", "https://bunshun.jp/list/feed/rss", "ja", "general", 1800),
    # 동남아
    ("Jubi Papua", "https://jubi.id/feed/", "id", "general", 1800),
    ("Tirto", "https://tirto.id/sitemap/r/google-discover", "id", "general", 1800),
    ("Myanmar Now 버마어", "https://myanmar-now.org/mm/feed/", "my", "general", 1800),
    ("Thai Enquirer", "https://www.thaienquirer.com/feed/", "en", "general", 1800),
    # 남아시아
    ("Greater Kashmir", "https://www.greaterkashmir.com/rss", "en", "general", 1800),
    ("Kashmir Observer", "https://kashmirobserver.net/feed/", "en", "general", 1800),
    ("EastMojo", "https://www.eastmojo.com/feed/", "en", "general", 1800),
    ("The Balochistan Post", "https://thebalochistanpost.net/feed/", "en", "general", 1800),
    ("Express 우르두", "https://www.express.pk/feed/", "ur", "general", 1800),
    # 러시아 지역
    ("161.ru 로스토프", "https://161.ru/rss-feeds/rss.xml", "ru", "general", 1800),
    ("RIA Dagestan", "https://riadagestan.ru/rss", "ru", "general", 1800),
    ("NGS 노보시비르스크", "https://ngs.ru/rss-feeds/rss.xml", "ru", "general", 1800),
    # 우크라이나
    ("UNN", "https://unn.ua/rss/news_uk.xml", "uk", "general", 1800),
    ("24 Kanal", "https://24tv.ua/rss/all.xml", "uk", "general", 1800),
    # 중동
    ("Evrensel", "https://www.evrensel.net/rss/haber.xml", "tr", "general", 1800),
    ("Sözcü", "https://www.sozcu.com.tr/feeds/rsssubpub", "tr", "general", 1800),
    ("Jewish Press", "https://www.jewishpress.com/feed/", "en", "general", 1800),
    ("Janoubia", "https://janoubia.com/feed/", "ar", "general", 1800),
    ("Syria TV", "https://www.syria.tv/rss2", "ar", "general", 1800),
    ("Baghdad Today", "https://baghdadtoday.news/rss.xml", "ar", "general", 1800),
    # 964 RSS는 접근값이 포함되어 제외한다.
    ("Javan", "https://www.javanonline.ir/fa/rss/allnews", "fa", "general", 1800),
    ("Defa Press", "https://defapress.ir/fa/rss/allnews", "fa", "war", 1800),
    ("Mashregh", "https://www.mashreghnews.ir/rss", "fa", "general", 1800),
    ("YJC", "https://www.yjc.ir/fa/rss/allnews", "fa", "general", 1800),
    ("Libya Review", "https://libyareview.com/feed/", "en", "general", 1800),
    ("Hespress 프랑스어", "https://fr.hespress.com/feed", "fr", "general", 1800),
    # 아프리카
    ("Ayin Network", "https://3ayin.com/en/feed/", "en", "general", 1800),
    ("Darfur24", "https://darfur24.com/feed/", "ar", "general", 1800),
    ("Malijet", "https://malijet.com/rss", "fr", "general", 1800),
    ("Burkina24", "https://www.burkina24.com/feed/", "fr", "general", 1800),
    ("Wakat Séra", "https://www.wakatsera.com/feed/", "fr", "general", 1800),
    ("Seneweb", "https://www.seneweb.com/feed", "fr", "general", 1800),
    ("Dakaractu", "https://www.dakaractu.com/xml/syndication.rss", "fr", "general", 1800),
    ("Daily Post Nigeria", "https://dailypost.ng/feed/", "en", "general", 1800),
    ("BusinessDay Nigeria", "https://businessday.ng/feed/", "en", "general", 1800),
    ("Nigerian Tribune", "https://tribuneonlineng.com/feed/", "en", "general", 1800),
    ("Daily Nigerian", "https://dailynigerian.com/feed/", "en", "general", 1800),
    ("Legit.ng", "https://www.legit.ng/rss/all.rss", "en", "general", 1800),
    ("Mimi Mefo Info", "https://mimimefoinfos.com/feed/", "en", "general", 1800),
    ("Caasimada", "https://www.caasimada.net/feed/", "so", "general", 1800),
    ("Kenyans.co.ke", "https://www.kenyans.co.ke/feeds/news", "en", "general", 1800),
    ("Capital FM 케냐", "https://www.capitalfm.co.ke/news/feed/", "en", "general", 1800),
    ("Citizen Digital", "https://www.citizen.digital/feed.xml", "en", "general", 1800),
    ("Nile Post", "https://nilepost.co.ug/feed/", "en", "general", 1800),
    ("Kivu Morning Post", "https://kivumorningpost.com/feed/", "fr", "general", 1800),
    ("Moneyweb", "https://www.moneyweb.co.za/feed/", "en", "general", 1800),
    # 미주
    ("InSight Crime", "https://insightcrime.org/feed/", "en", "general", 1800),
    ("Zeta Tijuana", "https://zetatijuana.com/feed/", "es", "general", 1800),
    ("Runrunes", "https://runrun.es/feed/", "es", "general", 1800),
    # 북극
    ("Nunatsiaq News", "https://nunatsiaq.com/feed/", "en", "general", 1800),
    # 우주
    ("NASASpaceflight", "https://www.nasaspaceflight.com/feed/", "en", "general", 1800),
    ("Space.com", "https://www.space.com/feeds/all", "en", "general", 1800),
    # 다시
    ("TRT World", "https://www.trtworld.com/feed/rss.xml", "en", "general", 1200),
    ("Novinite", "https://www.novinite.com/services/news_rdf.php", "en", "general", 1800),
    ("Mail & Guardian", "https://mg.co.za/atom/", "en", "general", 1800),
    ("RBC-Ukraine", "https://www.rbc.ua/static/rss/all.rus.rss.xml", "ru", "general", 1800),
    # ======== 10-27 7차 추가 (115개 피드) ========
    # 경제
    ("DigiTimes", "https://www.digitimes.com/rss/daily.xml", "en", "general", 1800),
    ("BusinessWorld", "https://www.bworldonline.com/feed/", "en", "general", 1800),
    ("Hindu BusinessLine", "https://www.thehindubusinessline.com/feeder/default.rss", "en", "general", 1800),
    ("ダイヤモンド・オンライン", "https://diamond.jp/list/feed/rss/dol", "ja", "general", 1800),
    ("プレジデントオンライン", "https://president.jp/list/rss", "ja", "general", 1800),
    ("ITmedia ビジネス", "https://rss.itmedia.co.jp/rss/2.0/business.xml", "ja", "general", 1800),
    ("Arabian Business", "https://www.arabianbusiness.com/feed", "en", "general", 1800),
    ("Bloomberg HT", "https://www.bloomberght.com/rss", "tr", "general", 1800),
    ("Expansión", "https://e00-expansion.uecdn.es/rss/portada.xml", "es", "general", 1800),
    ("Jornal de Negócios", "https://www.jornaldenegocios.pt/rss", "pt", "general", 1800),
    ("WirtschaftsWoche", "https://www.wiwo.de/contentexport/feed/rss/schlagzeilen", "de", "general", 1800),
    ("manager magazin", "https://www.manager-magazin.de/news/index.rss", "de", "general", 1800),
    ("Dagens Industri", "https://www.di.se/rss", "sv", "general", 1800),
    ("E24", "https://e24.no/rss", "no", "general", 1800),
    ("Bankier.pl", "https://www.bankier.pl/rss/wiadomosci.xml", "pl", "general", 1800),
    ("Portfolio.hu", "https://www.portfolio.hu/rss/all.xml", "hu", "general", 1800),
    ("Ziarul Financiar", "https://www.zf.ro/rss", "ro", "general", 1800),
    ("Prime", "https://1prime.ru/export/rss2/index.xml", "ru", "general", 1800),
    ("Finmarket", "https://www.finmarket.ru/rss/mainnews.asp", "ru", "general", 1800),
    ("City A.M.", "https://www.cityam.com/feed/", "en", "general", 1800),
    ("This is Money", "https://www.thisismoney.co.uk/money/index.rss", "en", "general", 1800),
    ("Euractiv", "https://www.euractiv.com/feed/", "en", "general", 1800),
    ("Valor Econômico", "https://valor.globo.com/rss/valor", "pt", "general", 1800),
    ("Exame", "https://exame.com/feed/", "pt", "general", 1800),
    ("InfoMoney", "https://www.infomoney.com.br/feed/", "pt", "general", 1800),
    ("Expansión 멕시코", "https://expansion.mx/rss", "es", "general", 1800),
    ("Quartz", "https://qz.com/rss", "en", "general", 1800),
    ("Forbes", "https://www.forbes.com/business/feed/", "en", "general", 1800),
    ("Nairametrics", "https://nairametrics.com/feed/", "en", "general", 1800),
    ("Business Daily Africa", "https://www.businessdailyafrica.com/bd/rss.xml", "en", "general", 1800),
    ("Business Insider Africa", "https://africa.businessinsider.com/rss", "en", "general", 1800),
    # 기술
    ("TechNode", "https://technode.com/feed/", "en", "general", 1800),
    ("Pandaily", "https://pandaily.com/feed/", "en", "general", 1800),
    ("e27", "https://e27.co/feed/", "en", "general", 1800),
    ("Inc42", "https://inc42.com/feed/", "en", "general", 1800),
    ("Gadgets 360", "https://feeds.feedburner.com/gadgets360-latest", "en", "general", 1800),
    ("TechCabal", "https://techcabal.com/feed/", "en", "general", 1800),
    ("heise online", "https://www.heise.de/rss/heise-atom.xml", "de", "general", 1800),
    ("Golem", "https://rss.golem.de/rss.php?feed=RSS2.0", "de", "general", 1800),
    ("Numerama", "https://www.numerama.com/feed/", "fr", "general", 1800),
    ("Xataka", "https://www.xataka.com/feedburner.xml", "es", "general", 1800),
    ("Tecnoblog", "https://tecnoblog.net/feed/", "pt", "general", 1800),
    ("Habr", "https://habr.com/ru/rss/all/all/", "ru", "general", 1800),
    ("ITmedia NEWS", "https://rss.itmedia.co.jp/rss/2.0/itmedia_all.xml", "ja", "general", 1800),
    ("GIGAZINE", "https://gigazine.net/news/rss_2.0/", "ja", "general", 1800),
    ("IT之家", "https://www.ithome.com/rss/", "zh", "general", 1800),
    ("The Next Web", "https://thenextweb.com/feed", "en", "general", 1800),
    ("Gizmodo", "https://gizmodo.com/feed", "en", "general", 1800),
    ("Mashable", "https://mashable.com/feeds/rss/all", "en", "general", 1800),
    ("CNET", "https://www.cnet.com/rss/news/", "en", "general", 1800),
    ("EE Times", "https://www.eetimes.com/feed/", "en", "general", 1800),
    ("Semiconductor Engineering", "https://semiengineering.com/feed/", "en", "general", 1800),
    ("The Elec", "https://www.thelec.net/rss/allArticle.xml", "en", "general", 1800),
    ("MIT Technology Review", "https://www.technologyreview.com/feed/", "en", "general", 1800),
    ("IEEE Spectrum", "https://spectrum.ieee.org/feeds/feed.rss", "en", "general", 1800),
    ("The Decoder", "https://the-decoder.com/feed/", "en", "general", 1800),
    ("Electrek", "https://electrek.co/feed/", "en", "general", 1800),
    ("CleanTechnica", "https://cleantechnica.com/feed/", "en", "general", 1800),
    # 과학
    ("Nature", "https://www.nature.com/nature.rss", "en", "general", 1800),
    ("Science", "https://www.science.org/rss/news_current.xml", "en", "general", 1800),
    ("Scientific American", "http://rss.sciam.com/ScientificAmerican-Global", "en", "general", 1800),
    ("Phys.org", "https://phys.org/rss-feed/", "en", "general", 1800),
    ("ScienceDaily", "https://www.sciencedaily.com/rss/all.xml", "en", "general", 1800),
    ("Quanta Magazine", "https://www.quantamagazine.org/feed/", "en", "general", 1800),
    ("Futura Sciences", "https://www.futura-sciences.com/rss/actualites.xml", "fr", "general", 1800),
    ("Universe Today", "https://www.universetoday.com/feed/", "en", "general", 1800),
    ("NASA", "https://www.nasa.gov/feed/", "en", "general", 1800),
    ("ESA", "https://www.esa.int/rss/news.rss", "en", "general", 1800),  # 'ESA Space News' — 옛 Space_News 피드는 404, ESA 의 TopNews 피드 주소가 여기로 영구 넘김(301)
    # 환경
    ("Inside Climate News", "https://insideclimatenews.org/feed/", "en", "general", 1800),
    ("Grist", "https://grist.org/feed/", "en", "general", 1800),
    ("Mongabay", "https://news.mongabay.com/feed/", "en", "general", 1800),
    ("Climate Home News", "https://www.climatechangenews.com/feed/", "en", "general", 1800),
    ("Yale Environment 360", "https://e360.yale.edu/feed.xml", "en", "general", 1800),
    ("Eco-Business", "https://www.eco-business.com/feeds/all/", "en", "general", 1800),
    ("The Watchers", "https://watchers.news/feed/", "en", "general", 1800),
    # 보건
    ("Endpoints News", "https://endpts.com/feed/", "en", "general", 1800),
    ("MedPage Today", "https://www.medpagetoday.com/rss/headlines.xml", "en", "general", 1800),
    ("BMJ", "https://www.bmj.com/rss/recent.xml", "en", "general", 1800),
    ("Health Policy Watch", "https://healthpolicy-watch.news/feed/", "en", "general", 1800),
    ("KFF Health News", "https://kffhealthnews.org/feed/", "en", "general", 1800),
    ("Medical Xpress", "https://medicalxpress.com/rss-feed/", "en", "general", 1800),
    # 에너지
    ("pv magazine", "https://www.pv-magazine.com/feed/", "en", "general", 1800),
    ("electrive", "https://www.electrive.com/feed/", "en", "general", 1800),
    # 농식품
    ("AgFunderNews", "https://agfundernews.com/feed", "en", "general", 1800),
    ("Successful Farming", "https://feeds-api.dotdashmeredith.com/v1/rss/google/77cb61c1-0387-45bf-80e6-3f2976e90672", "en", "general", 1800),
    # 물류
    ("Supply Chain Dive", "https://www.supplychaindive.com/feeds/news/", "en", "general", 1800),
    ("Air Cargo News", "https://www.aircargonews.net/feed/", "en", "general", 1800),
    # 법·인권
    ("SCOTUSblog", "https://www.scotusblog.com/feed/", "en", "general", 1800),
    ("Amnesty International", "https://www.amnesty.org/en/feed/", "en", "general", 1800),
    ("CPJ", "https://cpj.org/feed/", "en", "general", 1800),
    # 인도주의
    ("Global Voices", "https://globalvoices.org/feed/", "en", "general", 1800),
    # 사회
    ("Religion News Service", "https://religionnews.com/feed/", "en", "general", 1800),
    ("Crux", "https://cruxnow.com/feed", "en", "general", 1800),
    # 문화
    ("The Art Newspaper", "https://www.theartnewspaper.com/rss.xml", "en", "soft", 1800),
    ("Artnet News", "https://news.artnet.com/feed", "en", "soft", 1800),
    ("Literary Hub", "https://lithub.com/feed/", "en", "soft", 1800),
    ("WWD", "https://wwd.com/feed/", "en", "soft", 1800),
    ("Business of Fashion", "https://www.businessoffashion.com/arc/outboundfeeds/rss/", "en", "soft", 1800),
    ("Eater", "https://www.eater.com/rss/index.xml", "en", "soft", 1800),
    ("Screen Daily", "https://www.screendaily.com/45202.rss", "en", "soft", 1800),
    ("Bollywood Hungama", "https://www.bollywoodhungama.com/feed/", "en", "soft", 1800),
    ("Anime News Network", "https://www.animenewsnetwork.com/all/rss.xml", "en", "soft", 1800),
    # 스포츠
    ("ESPNcricinfo", "https://www.espncricinfo.com/rss/content/story/feeds/0.xml", "en", "soft", 1800),
    ("Marca", "https://e00-marca.uecdn.es/rss/portada.xml", "es", "soft", 1800),
    ("AS", "https://feeds.as.com/mrss-s/pages/as/site/as.com/portada/", "es", "soft", 1800),
    ("L'Équipe", "https://dwh.lequipe.fr/api/edito/rss?path=/", "fr", "soft", 1800),
    ("kicker", "https://newsfeed.kicker.de/news/aktuell", "de", "soft", 1800),
    ("Olé", "https://www.ole.com.ar/rss/ultimas-noticias/", "es", "soft", 1800),
    ("Sport-Express", "https://www.sport-express.ru/services/materials/news/basketball/se/", "ru", "soft", 1800),
    # 게임
    ("IGN", "https://feeds.feedburner.com/ign/all", "en", "soft", 1800),
    ("Kotaku", "https://kotaku.com/rss", "en", "soft", 1800),
    ("Polygon", "https://www.polygon.com/rss/index.xml", "en", "soft", 1800),
    ("Eurogamer", "https://www.eurogamer.net/feed", "en", "soft", 1800),
    ("GameSpot", "https://www.gamespot.com/feeds/news/", "en", "soft", 1800),
    ("4Gamer", "https://www.4gamer.net/rss/index.xml", "ja", "soft", 1800),
    # ======== 10-27 8차 추가 (71개 피드) ========
    # 구글뉴스
    (None, "https://news.google.com/rss/search?q=Nordkorea%20Rakete%20OR%20Raketen%20OR%20Krieg%20OR%20Angriff%20when%3A1d&hl=de&gl=DE&ceid=DE:de", "de", "war", 1800),
    (None, "https://news.google.com/rss/search?q=%22Cor%C3%A9e%20du%20Nord%22%20missile%20OR%20guerre%20OR%20attaque%20when%3A1d&hl=fr&gl=FR&ceid=FR:fr", "fr", "war", 1800),
    (None, "https://news.google.com/rss/search?q=%22Corea%20del%20Norte%22%20misil%20OR%20guerra%20OR%20ataque%20when%3A1d&hl=es&gl=ES&ceid=ES:es", "es", "war", 1800),
    (None, "https://news.google.com/rss/search?q=%22Coreia%20do%20Norte%22%20m%C3%ADssil%20OR%20guerra%20OR%20ataque%20when%3A1d&hl=pt-BR&gl=BR&ceid=BR:pt-419", "pt", "war", 1800),
    (None, "https://news.google.com/rss/search?q=%22Corea%20del%20Nord%22%20missile%20OR%20guerra%20when%3A1d&hl=it&gl=IT&ceid=IT:it", "it", "war", 1800),
    (None, "https://news.google.com/rss/search?q=%22Kuzey%20Kore%22%20f%C3%BCze%20OR%20sava%C5%9F%20OR%20sald%C4%B1r%C4%B1%20when%3A1d&hl=tr&gl=TR&ceid=TR:tr", "tr", "war", 1800),
    (None, "https://news.google.com/rss/search?q=%D0%9A%D0%9D%D0%94%D0%A0%20OR%20%22%D0%9F%D1%96%D0%B2%D0%BD%D1%96%D1%87%D0%BD%D0%B0%20%D0%9A%D0%BE%D1%80%D0%B5%D1%8F%22%20%D1%80%D0%B0%D0%BA%D0%B5%D1%82%D0%B0%20OR%20%D0%B2%D1%96%D0%B9%D0%BD%D0%B0%20when%3A1d&hl=uk&gl=UA&ceid=UA:uk", "uk", "war", 1800),
    (None, "https://news.google.com/rss/search?q=%22%D7%A6%D7%A4%D7%95%D7%9F%20%D7%A7%D7%95%D7%A8%D7%99%D7%90%D7%94%22%20%D7%98%D7%99%D7%9C%20OR%20%D7%9E%D7%9C%D7%97%D7%9E%D7%94%20when%3A1d&hl=he&gl=IL&ceid=IL:he", "he", "war", 1800),
    (None, "https://news.google.com/rss/search?q=%22%E0%A4%89%E0%A4%A4%E0%A5%8D%E0%A4%A4%E0%A4%B0%20%E0%A4%95%E0%A5%8B%E0%A4%B0%E0%A4%BF%E0%A4%AF%E0%A4%BE%22%20%E0%A4%AE%E0%A4%BF%E0%A4%B8%E0%A4%BE%E0%A4%87%E0%A4%B2%20OR%20%E0%A4%AF%E0%A5%81%E0%A4%A6%E0%A5%8D%E0%A4%A7%20when%3A1d&hl=hi&gl=IN&ceid=IN:hi", "hi", "war", 1800),
    (None, "https://news.google.com/rss/search?q=%22Tri%E1%BB%81u%20Ti%C3%AAn%22%20%22t%C3%AAn%20l%E1%BB%ADa%22%20OR%20%22chi%E1%BA%BFn%20tranh%22%20when%3A1d&hl=vi&gl=VN&ceid=VN:vi", "vi", "war", 1800),
    (None, "https://news.google.com/rss/search?q=%E0%B9%80%E0%B8%81%E0%B8%B2%E0%B8%AB%E0%B8%A5%E0%B8%B5%E0%B9%80%E0%B8%AB%E0%B8%99%E0%B8%B7%E0%B8%AD%20%E0%B8%82%E0%B8%B5%E0%B8%9B%E0%B8%99%E0%B8%B2%E0%B8%A7%E0%B8%B8%E0%B8%98%20OR%20%E0%B8%AA%E0%B8%87%E0%B8%84%E0%B8%A3%E0%B8%B2%E0%B8%A1%20when%3A1d&hl=th&gl=TH&ceid=TH:th", "th", "war", 1800),
    (None, "https://news.google.com/rss/search?q=%22Korea%20Utara%22%20rudal%20OR%20perang%20when%3A1d&hl=id&gl=ID&ceid=ID:id", "id", "war", 1800),
    (None, "https://news.google.com/rss/search?q=%22Korea%20P%C3%B3%C5%82nocna%22%20rakieta%20OR%20wojna%20when%3A1d&hl=pl&gl=PL&ceid=PL:pl", "pl", "war", 1800),
    (None, "https://news.google.com/rss/search?q=%22Korean%20Peninsula%22%20OR%20DPRK%20military%20OR%20missile%20OR%20artillery%20when%3A1d&hl=en-US&gl=US&ceid=US:en", "en", "war", 1800),
    (None, "https://news.google.com/rss/search?q=S%C3%BCdkorea%20Reisewarnung%20OR%20Evakuierung%20OR%20Ausreise%20when%3A7d&hl=de&gl=DE&ceid=DE:de", "de", "war", 1800),
    (None, "https://news.google.com/rss/search?q=%22Cor%C3%A9e%20du%20Sud%22%20%C3%A9vacuation%20OR%20%22conseils%20aux%20voyageurs%22%20when%3A7d&hl=fr&gl=FR&ceid=FR:fr", "fr", "war", 1800),
    (None, "https://news.google.com/rss/search?q=%22Corea%20del%20Sur%22%20evacuaci%C3%B3n%20OR%20%22alerta%20de%20viaje%22%20when%3A7d&hl=es&gl=ES&ceid=ES:es", "es", "war", 1800),
    # 공식
    ("영국 국방부", "https://www.gov.uk/government/organisations/ministry-of-defence.atom", "en", "war", 1800),
    ("영국 외무부 발표", "https://www.gov.uk/government/organisations/foreign-commonwealth-development-office.atom", "en", "general", 1800),
    ("영국 총리실", "https://www.gov.uk/government/organisations/prime-ministers-office-10-downing-street.atom", "en", "general", 1800),
    ("미 국방부 보도자료", "https://www.defense.gov/DesktopModules/ArticleCS/RSS.ashx?ContentType=9&Site=945&max=10", "en", "war", 1800),
    ("캐나다 외무부", "https://api.io.canada.ca/io-server/gc/news/en/v2?dept=departmentofforeignaffairstradeanddevelopment&sort=publishedDate&orderBy=desc&pick=50&format=atom", "en", "general", 1800),
    # 경제 당국
    ("연준", "https://www.federalreserve.gov/feeds/press_all.xml", "en", "market", 1800),
    ("ECB", "https://www.ecb.europa.eu/rss/press.html", "en", "market", 1800),
    ("영란은행", "https://www.bankofengland.co.uk/rss/news", "en", "market", 1800),
    ("일본은행", "https://www.boj.or.jp/rss/whatsnew.xml", "ja", "market", 1800),
    ("인도 중앙은행", "https://www.rbi.org.in/pressreleases_rss.xml", "en", "market", 1800),
    ("BIS", "https://www.bis.org/doclist/all_pressrels.rss", "en", "market", 1800),
    ("SEC", "https://www.sec.gov/news/pressreleases.rss", "en", "market", 1800),
    ("WTO", "https://www.wto.org/library/rss/latest_news_e.xml", "en", "general", 1800),
    # 구글뉴스
    (None, "https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=en-GB&gl=GB&ceid=GB:en", "en", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=en-IN&gl=IN&ceid=IN:en", "en", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=ja&gl=JP&ceid=JP:ja", "ja", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=de&gl=DE&ceid=DE:de", "de", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=fr&gl=FR&ceid=FR:fr", "fr", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=pt-BR&gl=BR&ceid=BR:pt-419", "pt", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/TECHNOLOGY?hl=en-US&gl=US&ceid=US:en", "en", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/TECHNOLOGY?hl=en-GB&gl=GB&ceid=GB:en", "en", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/TECHNOLOGY?hl=en-IN&gl=IN&ceid=IN:en", "en", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/TECHNOLOGY?hl=ja&gl=JP&ceid=JP:ja", "ja", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/TECHNOLOGY?hl=de&gl=DE&ceid=DE:de", "de", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/TECHNOLOGY?hl=fr&gl=FR&ceid=FR:fr", "fr", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/TECHNOLOGY?hl=pt-BR&gl=BR&ceid=BR:pt-419", "pt", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/SCIENCE?hl=en-US&gl=US&ceid=US:en", "en", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/SCIENCE?hl=en-GB&gl=GB&ceid=GB:en", "en", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/SCIENCE?hl=en-IN&gl=IN&ceid=IN:en", "en", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/SCIENCE?hl=ja&gl=JP&ceid=JP:ja", "ja", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/SCIENCE?hl=de&gl=DE&ceid=DE:de", "de", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/SCIENCE?hl=fr&gl=FR&ceid=FR:fr", "fr", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/SCIENCE?hl=pt-BR&gl=BR&ceid=BR:pt-419", "pt", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/HEALTH?hl=en-US&gl=US&ceid=US:en", "en", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/HEALTH?hl=en-GB&gl=GB&ceid=GB:en", "en", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/HEALTH?hl=en-IN&gl=IN&ceid=IN:en", "en", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/HEALTH?hl=ja&gl=JP&ceid=JP:ja", "ja", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/HEALTH?hl=de&gl=DE&ceid=DE:de", "de", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/HEALTH?hl=fr&gl=FR&ceid=FR:fr", "fr", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/HEALTH?hl=pt-BR&gl=BR&ceid=BR:pt-419", "pt", "general", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/SPORTS?hl=en-US&gl=US&ceid=US:en", "en", "soft", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/SPORTS?hl=en-GB&gl=GB&ceid=GB:en", "en", "soft", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/SPORTS?hl=en-IN&gl=IN&ceid=IN:en", "en", "soft", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/SPORTS?hl=ja&gl=JP&ceid=JP:ja", "ja", "soft", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/SPORTS?hl=de&gl=DE&ceid=DE:de", "de", "soft", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/SPORTS?hl=fr&gl=FR&ceid=FR:fr", "fr", "soft", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/SPORTS?hl=pt-BR&gl=BR&ceid=BR:pt-419", "pt", "soft", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/ENTERTAINMENT?hl=en-US&gl=US&ceid=US:en", "en", "soft", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/ENTERTAINMENT?hl=en-GB&gl=GB&ceid=GB:en", "en", "soft", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/ENTERTAINMENT?hl=en-IN&gl=IN&ceid=IN:en", "en", "soft", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/ENTERTAINMENT?hl=ja&gl=JP&ceid=JP:ja", "ja", "soft", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/ENTERTAINMENT?hl=de&gl=DE&ceid=DE:de", "de", "soft", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/ENTERTAINMENT?hl=fr&gl=FR&ceid=FR:fr", "fr", "soft", 3600),
    (None, "https://news.google.com/rss/headlines/section/topic/ENTERTAINMENT?hl=pt-BR&gl=BR&ceid=BR:pt-419", "pt", "soft", 3600),
    # ======== 10-27 9차 추가 (9개 피드) ========
    # 다시
    ("NHK", "https://news.web.nhk/n-data/conf/na/rss/cat0.xml", "ja", "general", 1200),
    ("NHK 국제", "https://news.web.nhk/n-data/conf/na/rss/cat6.xml", "ja", "general", 1200),
    ("Yahoo News", "https://news.yahoo.com/rss/", "en", "general", 1200),
    ("Detik", "https://news.detik.com/rss", "id", "general", 1200),
    ("Dhaka Tribune", "https://www.dhakatribune.com/feed/", "en", "general", 1800),
    ("Tagesspiegel", "https://www.tagesspiegel.de/contentexport/feed/home", "de", "general", 1800),
    ("Saudi Gazette", "https://saudigazette.com.sa/rssFeed/74", "en", "general", 1800),
    ("Naharnet", "https://www.naharnet.com/tags/world/en/feed.atom", "en", "general", 1800),
    ("OCHA", "https://www.unocha.org/rss.xml", "en", "general", 1800),
]
FEEDS += FEEDS_WORLD
WIDE_FEEDS = {f[1] for f in FEEDS_WORLD if f[2] != "ko"}
# 구글 뉴스 나라별 판의 주제 피드(10-27)는 서버가 켜질 때 한꺼번에 몰리지 않게 첫 수집을 10분 안에서 흩는다 (같은 곳에 수십 건이 동시에 가면 막힐 수 있어서)
STAGGER_FEEDS = {f[1] for f in FEEDS_WORLD if "/headlines/section/topic/" in f[1]}  # 10-27 4차부터 세계 말고 국내·분야 주제도
# 날짜가 아예 없는 피드: 서버가 켜진 뒤 새로 나타난 기사에 '처음 본 때'를 게시 시각으로 붙인다 (켜질 때 이미 있던 기사는 시각을 알 수 없어 내보내지 않는다)
NO_DATE_FEEDS = {"https://asia.nikkei.com/rss/feed/nar", "https://www.formula1.com/content/fom-website/en/latest/all.xml"}
# 구글 뉴스 검색에 섞여 나오는 자동 생성·광고성 매체
GN_BLOCK = {"MarketBeat", "Simply Wall Street", "Stock Traders Daily", "The Motley Fool", "GuruFocus", "Pluang", "CryptoRank", "IndexBox", "MSN", "AOL.com",
            # 거래소·중개사가 자기 사이트에 올리는 홍보성 글, 구글이 엉뚱하게 붙이는 출처
            "Bitget", "Robinhood", "Binance", "MEXC", "KuCoin", "Bybit", "OKX", "CoinEx", "Yellow.com", "finance.biggo.com", "Calgary Roughnecks", "네이버 프리미엄콘텐츠"}
GN_RENAME = {"v.daum.net": "다음뉴스", "yonhapnewstv.co.kr": "연합뉴스TV", "n.news.naver.com": "네이버뉴스"}  # 출처가 주소로만 오는 경우

RE_HANGUL = re.compile(r"[가-힣]")
RE_OTHER_SCRIPT = re.compile(r"[぀-ヿ؀-ۿЀ-ӿ฀-๿]")  # 영어 피드에 섞여 오는 일본어·아랍어·러시아어·태국어 제목
RE_HAN = re.compile(r"[一-鿿]")
# 일본어·중국어 등으로 쓰인 제목인가 (국내 매체의 일본어판 기사가 같은 피드에 섞여 온다). 한글이 섞인 제목과 영어 제목은 해당 없음
foreign_script = lambda title: not RE_HANGUL.search(title) and bool(RE_OTHER_SCRIPT.search(title) or len(RE_HAN.findall(title)) >= 3)
RE_BARE_ENTITY = re.compile(r"(?<![&A-Za-z0-9])(quot|middot|hellip|lsquo|rsquo|ldquo|rdquo|lt|gt|nbsp|amp|apos);")  # '&'가 빠진 채 오는 문자 참조 (프레시안)


def clean_title(text):
    """피드 제목 정리: 문자 참조를 글자로 되돌리고(두 번 감싸였거나 '&'가 빠진 것도), HTML 태그와 겹친 공백을 없앤다. <속보> 같은 꺾쇠 머리표는 남긴다"""
    text = html.unescape(RE_BARE_ENTITY.sub(r"&\1;", html.unescape(text or "")))
    return re.sub(r"\s+", " ", re.sub(r"</?[A-Za-z][^>]*>", "", text)).strip()
RE_CRYPTO = re.compile(r"비트코인|이더리움|가상자산|암호화폐|코인|스테이블|bitcoin|crypto|ethereum|stablecoin|\bbtc\b", re.I)
# 종합·정치 피드는 제목 키워드로 다시 나눈다 (위에서부터 먼저 걸리는 분류)
RE_GENERAL = [
    ("war", re.compile(r"전쟁|공습|미사일|휴전|종전|교전|침공|폭격|포격|피격|파병|봉쇄|후티|하마스|헤즈볼라|나토|제재|정상회담|외교|핵무기|핵협상|핵시설|핵실험|비핵화|군사"
                       r"|우크라|러시아|이스라엘|가자지구|호르무즈|(?<![가-힣])이란|(?<![가-힣])북한|北"  # '~이란'(조사)과 나라 이름을 구분
                       r"|\bwar\b|airstrike|air strike|strikes? on|missile|drone|shelling|ceasefire|invasion|offensive|frontline"
                       r"|houthi|hamas|hezbollah|ukrain|gaza|\bnato\b|sanction|military|troops|\barmy\b|hostage|nuclear|diplomat"
                       # 영어 밖의 외국어 피드(10-26): 일본어·중국어(간체·번체)·아랍어·러시아어·프랑스어·독일어·스페인어
                       r"|戦争|戦闘|ミサイル|空爆|砲撃|攻撃|停戦|侵攻|北朝鮮|自衛隊|核実験|退避"
                       r"|战争|戰爭|导弹|飛彈|空袭|空襲|炮击|砲擊|停火|入侵|朝鲜|北韓|军事|軍事|撤侨|撤僑|解放军|解放軍"
                       r"|حرب|صاروخ|صواريخ|غارة|غارات|قصف|هجوم|عسكري|اجتياح|إطلاق النار|كوريا"
                       r"|войн|ракет|обстрел|удар|вторжени|перемири|военн|КНДР|Пхеньян|эвакуац"
                       r"|guerre|frappes?\b|corée du nord|militaire|bombardement|cessez-le-feu"
                       r"|krieg|rakete|luftangriff|nordkorea|militär|waffenruhe"
                       r"|guerra|misil|bombardeo|corea del norte|\bmilitar\b|alto el fuego"
                       # 10-27에 더한 언어: 튀르키예어·우크라이나어 / 페르시아어·우르두어·히브리어 / 힌디어·벵골어 / 인도네시아·말레이어·베트남어·태국어
                       #   / 폴란드어·네덜란드어·북유럽·핀란드어 / 이탈리아어·포르투갈어·헝가리어·체코어·루마니아어·그리스어 / 아프리카·중앙아시아·미얀마·타밀어
                       #   (짧아서 다른 낱말에 섞이는 것은 뺐다: 이탈리아어 vita·rata, 인도네시아어 perangkat 등)
                       r"|savaş|füze|saldırı|ateşkes|kuzey kore|війн|обстріл|евакуац"
                       r"|جنگ|موشک|حمله|پهپاد|کره شمالی|میزائل|حملہ|מלחמ|טילים|תקיפ|הפסקת אש|צפון קוריאה"
                       r"|युद्ध|मिसाइल|हमला|हमले|उत्तर कोरिया|যুদ্ধ|ক্ষেপণাস্ত্র|হামলা"
                       r"|\bperang\b|rudal|serangan udara|gencatan senjata|korea utara|peluru berpandu|chiến tranh|tên lửa|không kích|triều tiên|สงคราม|ขีปนาวุธ|เกาหลีเหนือ"
                       r"|wojn|rakiet|ostrzał|korea północna|oorlog|noord-korea|\braket|missil|\bkrig|\bsota\b|\bsodan\b|ohjus|pohjois-korea"
                       r"|corea del nord|bombardament|míssil|mísseis|coreia do norte|bombardeio|cessar-fogo|háború|rakéta|észak-korea|válk|severní korea"
                       r"|război|rachet|coreea de nord|πόλεμ|πύραυλ|βόρεια κορέα"
                       r"|kombora|dagaal|ጦርነት|ሚሳኤል|جګړه|توغندي|urush|согуш|müharibə|စစ်ပွဲ|ဒုံးကျည်|ஏவுகணை"
                       # 10-27 2차 언어: 남슬라브·슬로바키아·슬로베니아 / 아이슬란드·벨라루스·알바니아·리투아니아·라트비아 / 인도 여러 말·싱할라 / 티그리냐·오로모·이그보·르완다 (요루바어 ogun은 나이지리아 오군주와, 남슬라브 rat은 이탈리아어 rata와, 알바니아어 luft는 독일어 Luft·Lufthansa와 겹쳐 쓰지 않았다)
                       r"|projektil|granatir|\bvojn|\bvojsk|stríð|вайн|\blufta\b|\bluftë|\bkaras\b|\bkarš\b|યુદ્ધ|యుద్ధ|യുദ്ധ|ਜੰਗ|ਯੁੱਧ|යුද්ධ|ውግእ|waraana|\bagha\b|intambara"
                       # 10-27 3차 언어: 조지아·아르메니아·카자흐·타지크·투르크멘·마케도니아·크메르·에스토니아
                       r"|ომი|ომის|ომში|պատերազմ|соғыс|ҷанг|\buruş|војн|សង្គ្រាម|\bsõda|\bsõja"
                       # 10-27 5차 언어: 몽골어
                       r"|дайн", re.I)),
    ("market", re.compile(r"증시|코스피|코스닥|주가|금리|연준|환율|물가|실적|관세|나스닥|국채|유가"
                          r"|\bstocks?\b|\bshares\b|\bfed\b|inflation|tariff|earnings|wall street|nasdaq|treasur|\bbonds?\b|yields?\b"
                          r"|rate cut|rate hike|interest rate|central bank|\boil\b|crude|\bopec|\bgdp\b|recession|econom|investor|\bipo\b", re.I)),
    ("politics", re.compile(r"대통령|국회|선거|총리|여당|야당|트럼프|백악관|의회"
                            r"|president|election|congress|senate|white house|trump|parliament|prime minister|\bvote|government|republican|democrat", re.I)),
]


def _classify(title, default):
    if default == "crypto" or RE_CRYPTO.search(title): return "crypto"
    if default == "market":  # 시장 피드에 섞여 오는 분쟁 소식만 따로 뺀다
        return "war" if RE_GENERAL[0][1].search(title) else default
    for cat, pattern in RE_GENERAL:
        if pattern.search(title): return cat
    return default


# 기사 거르기는 두 단계다.
# - 어느 화면에도 내보내지 않는 것(_is_junk): 일정·운세·날씨·부고 같은 안내성 기사, 상품 홍보성 기사, 국내 매체의 외국어판 기사
# - 시장 탭에는 내보내지 않고 주제와 관계없이 다 보는 '뉴스' 탭에만 내보내는 것: 연예·스포츠 기사(분류 soft), 증시·분쟁·정치와 무관한 국내 기사(분류 general)
RE_NOTICE = re.compile(r"[\[(<【]\s*(?:(?:오늘의\s*)?주요\s*일정|알림|부고|부음|인사|동정|게시판|(?:오늘|내일|주말|이번\s*주)\s*(?:의\s*)?날씨)\s*[\])>】]|오늘의\s*운세")
RE_PROMO_LINK = re.compile(r"/(?:startup_story|sponsored|advertorial)/", re.I)  # 상품 홍보 구역 (조선일보 startup_story 등)
RE_PROMO_TITLE = re.compile(r"특가|공동구매|타임세일|사은품")
RE_PHOTO = re.compile(r"[\[(<]\s*(?:[A-Za-z]{0,3}포토[^\])>]{0,4}|사진|화보)\s*[\])>]")  # [포토], [사진], [MD포토] 같은 사진 설명 기사
# 매체가 연예·스포츠 구역에 올린 기사 (주소의 구역 이름. star.mt.co.kr, biz.chosun.com/entertainment/, theguardian.com/sport/ 등)
RE_SOFT_LINK = re.compile(r"/(?:entertainment|arts-entertainment|entertain|enter|ent|celebrity|celeb|showbiz|star|sports?|athletic|_sn)(?:[/_.]|$)", re.I)  # _sn: YTN의 스포츠 구역
SOFT_SECTIONS = {"연예", "스포츠", "entertainment", "celebrity", "celebrities", "showbiz", "sport", "sports", "tv"}  # 피드가 기사에 붙여 보내는 구역 이름
RE_SOFT_TITLE = re.compile(r"♥|열애|근황|컴백|아이돌(?!봄)|걸그룹|보이그룹|팬미팅|예능|시청률|뮤직비디오|신곡|(?<![가-힣])화보|미모|몸매|셀카|득남|득녀|연예인|연예계|소속사|트로트"
                           r"|개그맨|개그우먼|방송인|K팝|케이팝|(?<![가-힣])(?:배우|가수|래퍼)\s[가-힣]{2,4}"
                           r"|celebrit|kardashian|taylor swift|beyonc|red carpet|\bgrammys?\b|\boscars\b|academy awards?|\bemmys?\b|k-pop|pop ?star"
                           r"|reality (?:tv|star|show)|\bactress\b|\brapper\b|showbiz|supermodel|boy band|girl group", re.I)
RE_SOFT_KEEP = re.compile(r"매출|영업이익|수출|공급망|인수|합병|상장|투자|집회|시위")  # 연예·스포츠 얘기가 섞여도 남길 산업·사회 소식
# 증시·분쟁·정치·크립토·산업 소식인가. 구역 이름표나 제목 낱말만으로 판단할 때, 이런 소식이면 연예·스포츠·홍보 낱말이 섞여 있어도 그쪽으로 넘기지 않는다
hard_news = lambda title: bool(RE_CRYPTO.search(title) or RE_SOFT_KEEP.search(title) or any(pattern.search(title) for _, pattern in RE_GENERAL))


# 매체마다 구역 이름이 다르다: '연예일반', '연예가화제', '해외축구', '야구(국내)', '방송·연예', '올림픽·아시안게임', '문화·스포츠', 'SPORTS+' …
RE_SOFT_LABEL = re.compile(r"연예|스포츠|야구|축구|농구|배구|골프|올림픽|아시안게임|가요|예능|드라마|대중문화|(?<![a-z])sports?(?![a-z])|(?<![a-z])entertain|^(?:스타|영화|music|k-?pop)$", re.I)
# 구역 표시가 없는 목록(KBS·중앙일보 등의 최신 기사 목록)에서 스포츠 기사를 알아보는 제목 낱말. 다른 뜻으로도 쓰이는 낱말(삼진·세이브·안타·홈런·올림픽·월드컵, 흔한 이름의 선수)은 넣지 않는다
RE_SPORT_TITLE = re.compile(r"프로야구|프로축구|프로농구|프로배구|여자배구|여자농구|한국시리즈|플레이오프|준PO|포스트시즌|스토브리그|KBO|MLB|메이저리그|월드시리즈|K리그|프리미어리그|EPL|라리가|분데스리가|챔피언스리그|유로파리그"
                            r"|(?:축구|야구|농구|배구)\s?(?:국가)?대표팀|홍명보호|태극전사|KBL|WKBL|V리그|(?<![A-Za-z])(?:NBA|PGA|LPGA|KLPGA|KPGA|UFC|WBC|LCK|ATP|WTA)(?![A-Za-z])|롤드컵"
                            r"|세계선수권|금메달|은메달|동메달|메달리스트|해트트릭|멀티골|결승골|선제골|동점골|득점왕|선발승|완봉승|홀인원|언더파|KO승|판정승"
                            r"|손흥민|이강인|황희찬|오타니|이정후|류현진|안세영|신유빈|우상혁|황선우")


def _soft_section(label):
    parts = [p.strip().lower() for p in re.split(r"[/|,]", label)]  # '스포츠|스포츠일반', 'News/Entertainment', 'Asia ,Sport' 같은 묶음 표기
    return parts[0] in SOFT_SECTIONS or parts[-1] in SOFT_SECTIONS or bool(RE_SOFT_LABEL.search(label.strip()))


def _is_junk(title, link, lang="ko"):
    # 외국 문자 제목은 국내·영어 피드에 섞여 온 것만 버린다. 일본어·중국어·아랍어 등 그 언어 피드(10-26 추가)의 기사는 남긴다
    return bool(RE_NOTICE.search(title) or RE_PROMO_LINK.search(link) or (lang in ("ko", "en") and foreign_script(title))
                or (RE_PROMO_TITLE.search(title) and not hard_news(title)))


def _is_soft(title, link, sections):
    if RE_SOFT_LINK.search(link): return True
    # 매체가 연예·스포츠 구역에 올린 기사는 제목에 '순위 전쟁', '대통령배' 같은 낱말이 있어도 그쪽으로 넘기지 않는다. 크립토와 산업 소식(매출·인수·투자 등)만 남긴다
    if any(_soft_section(s) for s in sections): return not (RE_CRYPTO.search(title) or RE_SOFT_KEEP.search(title))
    return not hard_news(title) and bool(RE_SOFT_TITLE.search(title) or RE_SPORT_TITLE.search(title))


# 시장 탭에 내보내는 국내 기사는 경제·증시, 전쟁·외교, 정치, 크립토와 관련된 것뿐이다 (사회·문화·생활 기사가 너무 많이 섞여 들어와서).
# 1) 기사 자체의 구역(주소·이름표)으로 기본 분류를 바로잡는다: 전체기사 피드는 기본 분류를 믿을 수 없다
KO_SECTION_LINK = [("market", re.compile(r"/(?:economy|business|stocks?|financ(?:e|ial)|money|markets?|industry|realestate|real_estate|realty|estate|tech|technology|it)(?:[/_.-]|$)", re.I)),
                   ("politics", re.compile(r"/politics?(?:[/_.-]|$)", re.I)),
                   ("general", re.compile(r"/(?:society|culture|living|life|lifestyle|people|travel|health|topics|world|international|inter|global|opinion)(?:[/_.-]|$)", re.I))]
KO_SECTION_LABEL = [("market", re.compile(r"경제|증권|금융|산업|부동산|IT|주식|펀드|국제시황|자동차|생활경제|재테크|기업|마켓|시황|재계|통상|유통|과학|테크")),
                    ("politics", re.compile(r"정치|정당|대통령실|국회|국방|외교|북한")),
                    ("general", re.compile(r"사회|법조|문화|영화|공연|전시|여행|레저|교육|의료|의학|건강|전국|지역|인물|사람|포토|날씨|라이프|국제|사설|칼럼|외부칼럼|오피니언"))]
# 2) 그래도 종합으로 남는 기사는 제목에 아래 낱말이 있어야 남긴다 (RE_GENERAL보다 넓게 잡은 국내용 낱말)
KO_RELEVANT = [
    ("war", re.compile(r"젤렌스키|푸틴|네타냐후|김정은|시진핑|테러|쿠데타|남중국해|대만|중동|걸프|예멘|시리아|레바논|이라크|파키스탄|아프간|쿠바|베네수엘라|아람코"
                       r"|폭음|사살|격추|국경수비대|미군|전투기|군함|항모|잠수함|F-\d\d|회담|APEC|G7|G20|미중|한미|한일|한중|북미|미러|유엔|안보리")),
    ("market", re.compile(r"경제|금융|은행|증권|보험사|보험료|카드사|대출|부채|채권|펀드|배당|공모주|공모가|공모\s?청약|수주|공시|기술수출|기술이전|출시|상장|주식|(?<!민)주주(?!의)|자사주|시총|시가총액|매출|영업익|영업이익|순이익|흑자|적자|투자"
                          r"|수출|수입|무역|통상협상|통상정책|공급망|반도체|배터리|이차전지|전기차|자동차|조선업|조선사|원전|데이터센터|인공지능|삼성전자|하이닉스|현대차|LG전자|엔비디아|테슬라|(?<!파인)애플|TSMC"
                          r"|기업|산업|부동산|아파트|집값|전세(?![계기])|분양|재건축|세금|세제|감세|증세|예산|재정|한은|한국은행|금통위|기준금리|고용|일자리|실업률|임금|소비|내수|인플레|성장률"
                          r"|경기\s?(?:침체|둔화|회복|부양|전망)|달러|엔화|위안화|원화|금값|원자재|원유|석유|정유|천연가스|전기요금|한전|철강|석유화학|건설사|건설업|해운업|해운사|항공사|유통|이커머스"
                          r"|플랫폼|스타트업|로봇|바이오|제약사|신약|임상|통신사|클라우드|해킹|개인정보|인수|합병|규제|공정위|금융위|금감원|기재부|산업부|국세청"
                          r"|기금|연금|추경|기획처|노조|파업|임단협"
                          r"|(?<![A-Za-z])(?:AI|ETF|GDP|LNG|M&A|IPO)(?![A-Za-z])")),
    ("politics", re.compile(r"민주당|국민의힘|국힘|여야|與|野|尹|정부|장관|특검|탄핵|대통령실|청와대|국무회의|국회의원|총선|대선|지방선거|공천|국정감사|국감|헌재|개헌|총재|자민당|내각")),
]


def _ko_default(link, sections, default):
    if default == "crypto": return default
    label = re.split(r"[/|,>]", sections[0])[0].strip() if sections else ""
    for cat, pattern in KO_SECTION_LINK:
        if pattern.search(link): return cat
    for cat, pattern in KO_SECTION_LABEL:
        if label and pattern.match(label): return cat
    return default


# 도로 돌발 속보: '[속보] 경부고속도로 승용차 관련 사고 처리중'처럼 국가교통정보센터의 돌발 정보를 그대로 옮긴 한 줄짜리 기사 (하루 수십 건).
# 다른 분류에 섞이지 않게 '교통사고' 분류로 따로 모은다. 사건 기사로 쓴 사고 소식(…추돌…사망)은 여기 넣지 않는다
RE_TRAFFIC = re.compile(r"(?:사고|화재|고장|낙하물)\s*처리\s*중")
RE_TRAFFIC_WHERE = re.compile(r"속보|고속도로|국도|도로|터널|분기점|나들목|쉼터|휴게소|대교|(?<![A-Za-z])(?:IC|JC|JCT)(?![A-Za-z])")  # 도로 얘기일 때만 (회사 기사의 '사고 처리 중'은 아니다)


def item_cat(title, link, sections, lang, default):
    """(분류, 시장 탭에 내보낼지). 어느 화면에도 내보내지 않을 기사면 (None, False)"""
    if _is_junk(title, link, lang): return None, False
    if lang == "ko" and RE_TRAFFIC.search(title) and RE_TRAFFIC_WHERE.search(title): return "traffic", False
    if _is_soft(title, link, sections): return (None, False) if RE_PHOTO.search(title) else ("soft", False)  # 경기·행사 사진 설명은 한 번에 수십 건씩 올라와 목록을 덮는다
    if lang == "en": return _classify(title, default), True
    if lang != "ko":  # 영어 밖의 외국어(10-26): 분쟁·증시·정치로 걸리거나 피드 분류가 정해진 것(war 등)만 시장 탭에, 나머지는 '뉴스' 탭에만
        cat = _classify(title, default)
        return cat, cat != "general"
    cat = _classify(title, _ko_default(link, sections, default))
    if cat != "general": return cat, True
    cat = next((c for c, pattern in KO_RELEVANT if pattern.search(title)), None)
    return (cat, True) if cat else ("general", False)


def _parse_date(text, lang):
    text = (text or "").strip()
    try:
        if re.match(r"\d{4}-\d{2}-\d{2}", text): dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        else: dt = parsedate_to_datetime(re.sub(r"([+-]\d{2}):(\d{2})$", r"\1\2", text))
    except Exception:
        return None
    if dt.tzinfo is None: dt = dt.replace(tzinfo=KST if lang == "ko" else timezone.utc)  # 시간대 표기가 없을 때
    return dt.timestamp()


NEWS_MAX_AGE = 24 * 3600
FEED_CLOCK_FIX = {"https://www.daejonilbo.com/rss/allArticle.xml": 9 * 3600}  # 시각을 틀리게 적는 피드 -> 더할 초. 대전일보는 9시간 이르게 적는다 (기사 화면의 입력 시각과 견주어 확인, 2026-10-10)
FEED_STATE = {}  # 주소 -> {items, next(다음 수집 시각), cond(ETag 등), error}
# 속보 전용 피드. 여기서 온 기사는 속보 테이프에 올린다 (국내 것은 증시·전쟁·정치·크립토로 분류된 것만)
FLASH_FEEDS = {"https://www.financialjuice.com/feed.ashx?xy=rss", "https://feeds.content.dowjones.io/public/rss/mw_bulletins", "https://www.newsis.com/RSS/sokbo.xml"}
RE_FLASH_KO = re.compile(r"속보|[\[(<]\s*(?:[1-9]보|긴급)\s*[\])>]")  # 화면(terminal.html)의 속보 판정과 같은 규칙
# 국내가 아닌 기사 전부. 영어 밖의 속보 표시(10-26)는 제목 맨 앞이나 【 】 머리표일 때만 친다 ("中国でも速報"처럼 문장 속 낱말은 아님)
RE_FLASH_EN = re.compile(r"\b(breaking|just in|alert)\b|^\s*[【\[]?\s*(?:速報|速报|快讯|快訊|突发|突發|عاجل|срочно|молния|терміново|pilne)|\beilmeldung\b|última hora|\balerte\b", re.I)
is_flash = lambda i: bool(i.get("flash") or (RE_FLASH_KO if i["lang"] == "ko" else RE_FLASH_EN).search(i["title"]))
FEED_POOL = ThreadPoolExecutor(max_workers=60)  # 처음 켰을 때 한 바퀴 도는 시간을 줄인다 (피드 280개쯤일 때 40, 10-27 세계 매체를 더해 700개를 넘어 60)


def _fetch_feed(feed):
    src, url, lang, default_cat, every = feed
    state, now = FEED_STATE[url], time.time()
    try:
        res = SESSION.get(url, headers=state["cond"], timeout=8)
        if res.status_code == 304:  # 바뀐 게 없으면 본문 없이 끝난다
            state.update(next=now + every, error=None, blocked=0)  # 304 도 사이트가 답한 것 — 앞서 실패한 표시(error·401/403/404/405/410 이어진 수)를 지운다. 안 지우면 한 번 끊긴 피드가 새 기사가 올라와 200 을 받을 때까지 '지금 실패'(/status 피드.failing)에 남는다
            return
        if res.status_code in (401, 403, 404, 405, 410):  # 막는다(401·403)·없다(404·410)·안 받는다(405)는 뜻. 5분마다 다시 두드리지 않고 30분, 1시간, 2시간 … 길어도 6시간 쉰다 (풀리면 다음 수집 때 저절로 돌아온다)
            # 404·405·410 은 11-12 에 보탬: 미 대사관·국무부·연준 누리집이 이 서버에만 405·404 를 주는데(다른 곳에선 받아짐), 5분마다 다시 부르면 빈도로 막는 규칙일 때 막힘을 스스로 이어 간다
            state["blocked"] = state.get("blocked", 0) + 1
            state["next"], state["error"] = now + min(1800 * 2 ** (state["blocked"] - 1), 6 * 3600), f"HTTP {res.status_code} ({'사이트가 막아서' if res.status_code in (401, 403) else '받지 못해'} 쉬는 중)"
            return
        if res.status_code == 429:  # 너무 자주 불렀다는 뜻. 서버가 알려준 시간(없으면 15분, 길어도 1시간) 동안 쉰다
            retry = res.headers.get("Retry-After", "")
            state["next"], state["error"] = now + min(3600, max(900, int(retry) if retry.isdigit() else 900)), "HTTP 429 (요청이 너무 잦아 쉬는 중)"
            return
        res.raise_for_status()
        root = ET.fromstring(res.content)
    except Exception as e:
        state["next"], state["error"] = now + 300, f"{type(e).__name__}: {e}"[:200]  # 막히거나 죽은 피드는 5분 쉰다
        return
    cond = {"If-None-Match": res.headers.get("ETag"), "If-Modified-Since": res.headers.get("Last-Modified")}

    items, dropped = [], 0
    known, seen = state.get("seen"), {}  # 날짜만 주는 목록에서 기사를 처음 본 때. 서버가 켜지고 첫 수집이면 known은 None
    for node in root.iter():
        kind = node.tag.split("}")[-1]
        if kind not in ("item", "entry", "url"): continue  # RSS는 item, Atom은 entry, 뉴스 사이트맵은 url
        f = {}
        for c in node: f.setdefault(c.tag.split("}")[-1], (c.text or "").strip() or c.get("href", ""))
        sections = [c.text or c.get("term") or "" for c in node if c.tag.split("}")[-1] == "category"]
        if kind == "url":  # 뉴스 사이트맵: RSS가 없는 매체가 검색 엔진용으로 내는 최신 기사 목록. 제목과 시각은 news 묶음 안에 있다 (그 묶음이 없는 url은 기사가 아니다)
            news = next((c for c in node if c.tag.split("}")[-1] == "news"), None)
            if news is None: continue
            for c in news: f[c.tag.split("}")[-1]] = (c.text or "").strip()
            f["link"], f["pubDate"] = f.get("loc", ""), f.get("publication_date") or f.get("lastmod", "")
        title = clean_title(f.get("title", ""))
        link, name, item_lang = html.unescape(f.get("link", "")), src, lang  # 주소의 '&'를 두 번 감싸 보내는 피드가 있다
        if link.startswith("null/"): link = "https://" + url.split("/")[2] + link[4:]  # 사이트 주소 없이 'null/article/…'로 보내는 피드 (산케이, 10-26)
        if src is None:  # 구글 뉴스: 매체 이름이 항목에 있고 제목 끝에도 붙어 있다
            raw_name = f.get("source", "")
            name = GN_RENAME.get(raw_name, raw_name)
            if not name or name in GN_BLOCK: continue
            if title.endswith(" - " + raw_name): title = title[:-len(raw_name) - 3]
            if RE_HANGUL.search(title): item_lang = "ko"
        elif title.startswith(src + ": "):  # 제목 앞에 매체 이름을 붙여 보내는 피드 (FinancialJuice)
            title = title[len(src) + 2:]
        when = f.get("pubDate") or f.get("date") or f.get("published") or f.get("updated") or ""
        ts = _parse_date(when, lang)
        if not when and url in NO_DATE_FEEDS: ts = seen[link] = (known or {}).get(link) or (now if known is not None else 0)
        if not title or not ts or not link.startswith(("http://", "https://")): continue
        ts += FEED_CLOCK_FIX.get(url, 0)
        if len(when.strip()) == 10:
            # 시각 없이 날짜만 주는 목록(KBC광주방송, 이코노미스트): 서버가 켜진 뒤 새로 나타난 오늘 기사는 처음 본 때를 게시 시각으로 삼는다. 켜질 때 이미 있던 기사는 시각을 알 수 없어 0시로 둔다
            ts = seen[link] = (known or {}).get(link) or (now if known is not None and now - ts < 86400 else ts)
        if ts < now - NEWS_MAX_AGE or ts > now + 600: continue  # 시각이 미래로 찍히는 피드는 목록 맨 위를 차지하므로 버린다
        # 전체기사 피드는 기본 분류(증시)를 믿지 않는다: 기사 주소나 이름표가 경제 구역이라고 알려 주거나 제목에 관련 낱말이 있을 때만 증시로 친다
        if default_cat == "soft":  # 연예·스포츠 구역 피드: 기사를 통째로 그 분류로 친다 (안내·홍보와 사진 설명은 다른 피드와 같이 뺀다)
            cat, core = (None, False) if _is_junk(title, link, item_lang) or RE_PHOTO.search(title) else ("soft", False)
        else:
            cat, core = item_cat(title, link, sections, item_lang, "general" if url in MIXED_FEEDS and default_cat == "market" else default_cat)
            if core and cat == "general" and url in WIDE_FEEDS: core = False  # 세계 매체 묶음(10-26)의 일반 기사는 '뉴스' 탭에만
        if not cat:
            dropped += 1
            continue
        item = {"id": hashlib.md5(link.encode()).hexdigest()[:10], "title": title, "link": link, "src": name,
                "lang": item_lang, "cat": cat, "ts": int(min(ts, now))}
        if not core: item["wide"] = 1  # 시장 탭에는 안 나가고 '뉴스' 탭에만 나가는 기사 (연예·스포츠, 국내 일반)
        elif url in FLASH_FEEDS: item["flash"] = 1  # 속보 전용 피드라도 연예·생활 기사까지 속보로 치지는 않는다
        items.append(item)
    state.update(items=items, dropped=dropped, seen=seen, blocked=0, cond={k: v for k, v in cond.items() if v}, error=None,
                 next=now + every * random.uniform(0.85, 1.15))  # 피드들이 한꺼번에 몰리지 않게 조금씩 어긋나게


NEWS_SCOPE = {"core": set()}  # 시장 탭에 나가는 기사 id. 뉴스 캐시(NEWS)에는 '뉴스' 탭용까지 전부 들어 있다
NEWS_ALL = {"items": []}  # 하루치 전부 (최신 3,000건 밖의 것까지). 뉴스 탭의 '하루치 전부 받기'와 낱말 감시(q)가 쓴다 (2026-10-11)
# 경제지의 전체기사 피드. 사회·스포츠·연예 기사가 섞여 오는데 기사에 구역 표시가 없는 곳도 있다 (헤럴드경제 등)
MIXED_FEEDS = {"https://biz.heraldcorp.com/rss/google/newsAll", "http://rss.edaily.co.kr/edaily_news.xml","https://rss.etoday.co.kr/eto/etoday_news_all.xml", "https://www.newstomato.com/rss/",
               "https://rss.mt.co.kr/mt_news.xml", "https://www.fnnews.com/rss/r20/fn_realnews_all.xml", "https://biz.chosun.com/arc/outboundfeeds/rss/?outputType=xml"}


def load_news():
    now, due = time.time(), []
    for feed in FEEDS:
        state = FEED_STATE.setdefault(feed[1], {"items": [], "next": now + random.uniform(20, 600) if feed[1] in STAGGER_FEEDS else 0.0, "cond": {}, "error": None})
        if state["next"] <= now:
            state["next"] = now + 60  # 수집이 끝나기 전에 다시 걸리지 않게 미리 미뤄둔다
            due.append(feed)
    cold = not any(s["items"] for s in FEED_STATE.values())
    # 느린 피드는 기다리지 않는다. 뒤에서 마저 받고 다음 회차에 합쳐진다
    wait([FEED_POOL.submit(_fetch_feed, feed) for feed in due], timeout=12 if cold else 4)

    # 같은 제목은 하나만 남긴다. 구글 뉴스(중계 링크)보다 매체 직접 피드가 우선
    merged = [it for s in list(FEED_STATE.values()) for it in s["items"]]
    cutoff, seen, items = now - NEWS_MAX_AGE, set(), []
    for it in sorted(merged, key=lambda i: (i["link"].startswith(GN), -i["ts"])):
        key = re.sub(r"\W+", "", unicodedata.normalize("NFKC", it["title"])).lower()  # 호환 한자(李 등)까지 맞춰서 비교
        if it["ts"] < cutoff or it["id"] in seen or key in seen: continue
        seen.update((it["id"], key))
        items.append(it)
    if not items: raise RuntimeError("수집된 뉴스 없음")
    items.sort(key=lambda i: -i["ts"])
    # ---- 시장 탭에 나가는 목록 (연예·스포츠와 국내 일반 기사는 뺀 것)
    # 최신 400건이 기본. 해외 기사가 훨씬 많아 그것만으로는 국내·분류별 보기가 얇아지므로, 국내 기사와 분류마다 최신 것을 일정 수만큼 더 얹는다
    core = [i for i in items if not i.get("wide")]
    keep = {i["id"] for i in core[:400]}
    add = lambda rows, count: keep.update(i["id"] for i in rows[:count])
    add([i for i in core if i["lang"] == "ko"], 200)
    for cat in ("market", "crypto", "war", "politics", "general"):
        add([i for i in core if i["cat"] == cat], 100)
        add([i for i in core if i["cat"] == cat and i["lang"] == "ko"], 60)
    # 속보 테이프용: 최근 3시간 안의 속보는 건수 제한 없이 전부 남긴다. 속보가 뜸할 때를 위해 12시간 안의 것도 국내·해외 각각 최신 80건까지는 남긴다
    for home in (True, False):
        flash = [i for i in core if (i["lang"] == "ko") == home and is_flash(i)]
        keep.update(i["id"] for i in flash if i["ts"] > now - 3 * 3600)
        add([i for i in flash if i["ts"] > now - 12 * 3600], 80)
    # ---- '뉴스' 탭에 나가는 목록: 주제와 관계없이 최신 3,000건, 그리고 속보는 주제와 관계없이 같은 기준으로 더 남긴다
    # (2,000건이었는데 2026-10-10에 국내 매체 86곳과 연예·스포츠 구역을 더하면서 덮는 시간이 4시간대로 줄어 늘렸다)
    wide = {i["id"] for i in items[:3000]}
    for home in (True, False):
        flash = [i for i in items if (i["lang"] == "ko") == home and is_flash(i)]
        wide.update(i["id"] for i in flash if i["ts"] > now - 3 * 3600)
        wide.update(i["id"] for i in [i for i in flash if i["ts"] > now - 12 * 3600][:80])
    NEWS_SCOPE["core"] = keep
    NEWS_ALL["items"] = items
    return [i for i in items if i["id"] in keep or i["id"] in wide]


# ---------------------------------------------------------------- 소셜·오픈소스 정보 계정 (뉴스 탭 '소셜·OSINT')
# 2026-10-27 사용자: "뉴스칸에 아예 소셜 오픈소스 정보계정위주로해서 별도 하위탭 신설한뒤에 그부분에 대해서만 볼수있게해" ·
#   "그렇게 하고 텔레그램도 넣어" · "금융쪽도 저 소스들에서 추가하도록해 트럼프의 트루스소셜이나 각종 애널리스트 금융관계자 기업관계자 빅테크관계자등등 할수있으면 전부".
# 받는 곳: Bluesky 계정(목록 주소는 https://bsky.app/profile/<계정>/rss 꼴 그대로 두되, 10-28부터 글은 공식 공개 API getAuthorFeed 로 받는다 — BSKY_API 참고) 미리보기(https://t.me/s/<채널> — 공식 RSS가 없어 화면을 읽는 비공식 방법,
#   · 트루스소셜 공개 API(Mastodon 계열 /api/v1/accounts/<번호>/statuses, 로그인 없이 됨) · Mastodon·Substack·기업 공식 소식 RSS.
# 확인되지 않은 글·진영 선전이 섞이므로 뉴스 목록·시장 탭·속보·낱말 감시와 섞지 않고 /news/social(뉴스 탭 '소셜·OSINT')로만 내보낸다.
# Reddit은 robots.txt가 모든 수집을 막고, X·Threads는 무료로 받을 길이 없어 넣지 않았다. 테러 단체로 지정된 조직의 공식 채널은 넣지 않는다.
# 후보·결과는 docs/feeds_build/(social_candidates*.py · results_social*.json · bsky_discover.py · bsky_found.json). 활동이 멈춘 계정(마지막 글이 7일 넘게 전)은 뺐다.
# (이름, 주소, 언어, 묶음, 수집 주기 초). 묶음: osint(오픈소스 정보·분석) · alert(공식 경보·군·정부) · monitor(감시) · figures(주요 인물·당국) · finance(금융·경제)
#   · corp(기업·빅테크·기술 분석) · media(언론) · partisan(진영 채널 — 선전 주의)
BSKY, TG, TRUTH = "https://bsky.app/profile/", "https://t.me/s/", "https://truthsocial.com/api/v1/accounts/"
FEEDS_SOCIAL = [
    ("Devin Nunes (트루스소셜)", TRUTH + "107777378958166346/statuses?exclude_replies=true&limit=20", "en", "figures", 1800),
    ("Donald J. Trump", TRUTH + "107780257626128497/statuses?exclude_replies=true&limit=20", "en", "figures", 300),
    ("White House (트루스소셜)", TRUTH + "113686491998750334/statuses?exclude_replies=true&limit=20", "en", "figures", 600),
    ("연준 연설", "https://www.federalreserve.gov/feeds/speeches.xml", "en", "figures", 1800),
#     ("Віталій Кличко", TG + "vitaliy_klitschko", "uk", "alert", 900),
#     ("Мария Захарова", TG + "mariavladimirovnazakharova", "ru", "alert", 900),
#     ("러시아 국방부", TG + "mod_russia", "ru", "alert", 900),
#     ("러시아 외무부", TG + "MID_Russia", "ru", "alert", 1800),
#     ("우크라이나 공군", TG + "kpszsu", "uk", "alert", 600),
#     ("우크라이나 총참모부", TG + "GeneralStaffZSU", "uk", "alert", 900),
#     ("이스라엘군 IDF", TG + "idfofficial", "en", "alert", 900),
#     ("젤렌스키", TG + "V_Zelenskiy_official", "uk", "alert", 900),
    ("\"Online Rent-a-Sage\" Bret Devereaux", BSKY + "bretdevereaux.bsky.social/rss", "en", "osint", 1800),
    ("1Team1Fight 🔔🇺🇦", BSKY + "1team1fight.bsky.social/rss", "en", "osint", 1800),
    ("24Hours Ukraine", BSKY + "24hoursukraine.bsky.social/rss", "en", "osint", 900),
    ("38 North", BSKY + "38north.org/rss", "en", "osint", 1800),
    ("@Adventurer56 - Don’t Major in Minor Things!", BSKY + "adventurer56.bsky.social/rss", "en", "osint", 900),
    ("@steffrichard73.bsky.social 💙💛🦈🌻🍉🦝🚜✊🇺🇦", BSKY + "steffrichard73.bsky.social/rss", "fr", "osint", 1800),
    ("Aaron Reichlin-Melnick", BSKY + "reichlinmelnick.bsky.social/rss", "en", "osint", 1800),
#     ("Abu Ali Express", TG + "abualiexpress", "he", "osint", 900),
#     ("Abu Ali Express (영어)", TG + "englishabuali", "en", "osint", 900),
    ("Alex Bond 🇺🇦", BSKY + "alexbondodua.bsky.social/rss", "uk", "osint", 1800),
    ("Alex Wellerstein", BSKY + "wellerstein.bsky.social/rss", "en", "osint", 1800),
    ("Alexandra Braun", BSKY + "rainbraun.bsky.social/rss", "de", "osint", 1800),
    ("All Source News", BSKY + "allsourcenews.bsky.social/rss", "en", "osint", 1800),
    ("Alma Research Center", "https://israel-alma.org/feed/", "en", "osint", 1800),
    ("Ambassador Ken Fairfax (ret)", BSKY + "portlandken.bsky.social/rss", "en", "osint", 1800),
    ("Ames Wick Kitty Sniper", BSKY + "ameswick.bsky.social/rss", "en", "osint", 1800),
    ("AmplifyUkraine 🔱🇺🇦", BSKY + "amplifyukraine.eu/rss", "en", "osint", 900),
    ("Anders Puck Nielsen", BSKY + "anderspucknielsen.dk/rss", "en", "osint", 1800),
    ("Anders Åslund", BSKY + "andersaslund.bsky.social/rss", "en", "osint", 1800),
    ("andi", BSKY + "andil.bsky.social/rss", "en", "osint", 1800),
    ("Andreas Umland", BSKY + "umland.eurosky.social/rss", "de", "osint", 1800),
    ("Andrej Matisak", BSKY + "matisaksk.bsky.social/rss", "en", "osint", 1800),
    ("Andrew Chakhoyan 🇺🇦", BSKY + "andrewchak.bsky.social/rss", "en", "osint", 1800),
    ("Andrew Facini", BSKY + "andrewfacini.com/rss", "en", "osint", 1800),
    ("Andrew Knight (Fella) 🇪🇺🇬🇧", BSKY + "andrewknightfella.bsky.social/rss", "en", "osint", 900),
    ("Andrii Katriuk 🇺🇦", BSKY + "andriikatriuk.bsky.social/rss", "uk", "osint", 1800),
    ("András Tóth-Czifra", BSKY + "minczifra.bsky.social/rss", "hu", "osint", 1800),
    ("Andy Carvin", BSKY + "acarv.in/rss", "en", "osint", 1800),
    ("Ankit Panda", BSKY + "nktpnd.bsky.social/rss", "en", "osint", 1800),
    ("Anna from Ukraine", BSKY + "annafromukraine.bsky.social/rss", "uk", "osint", 1800),
    ("Anton Gerashchenko", BSKY + "antongerashchenko.bsky.social/rss", "uk", "osint", 900),
    ("Aram Shabanian", BSKY + "aramshabanian.bsky.social/rss", "en", "osint", 1800),
    ("Bartelds", BSKY + "bartelds.bsky.social/rss", "en", "osint", 900),
    ("Bellingcat", BSKY + "bellingcat.com/rss", "en", "osint", 900),
    ("BenB 🇺🇦", BSKY + "benborges.xyz/rss", "en", "osint", 900),
    ("Bjørn Ihler", BSKY + "bjornih.bsky.social/rss", "en", "osint", 1800),
    ("Borderland Beat", "https://www.borderlandbeat.com/feeds/posts/default", "en", "osint", 1800),
    ("Brian Finucane", BSKY + "bcfinucane.bsky.social/rss", "en", "osint", 1800),
    ("Brian Hioe", BSKY + "brianhioe.bsky.social/rss", "en", "osint", 1800),
    ("Brian Krebs", "https://infosec.exchange/@briankrebs.rss", "en", "osint", 3600),
    ("Bunkerhunter", BSKY + "bunkerhunter.bsky.social/rss", "de", "osint", 900),
    ("Business Ukraine magazine", BSKY + "businessukraine.bsky.social/rss", "en", "osint", 1800),
    ("Caltech Seismological Laboratory", BSKY + "caltechseismo.bsky.social/rss", "en", "osint", 1800),
    ("Cara Jackson", BSKY + "carajackson.bsky.social/rss", "en", "osint", 1800),
    ("Carnegie Endowment", BSKY + "carnegieendowment.org/rss", "en", "osint", 1800),
    ("Casus Belli: Ukraine 2014 | 🔱⚒️🌅", BSKY + "doctoradmiral.bsky.social/rss", "en", "osint", 1800),
    ("Catalin Cimpanu", "https://mastodon.social/@campuscodi.rss", "en", "osint", 3600),
    ("Catalin Cimpanu", BSKY + "campuscodi.risky.biz/rss", "en", "osint", 1800),
    ("Charles Keener", BSKY + "charleskeener.bsky.social/rss", "en", "osint", 900),
    ("Charlie Thomas", BSKY + "cthomasjamh.bsky.social/rss", "en", "osint", 1800),
    ("Cheryl Rofer", BSKY + "cherylrofer.bsky.social/rss", "en", "osint", 1800),
    ("ChinaTalk", "https://www.chinatalk.media/feed", "en", "osint", 3600),
#     ("Clash Report", TG + "ClashReport", "en", "osint", 600),
    ("Claudia", BSKY + "signorina37.ransomnews.online/rss", "it", "osint", 1800),
    ("CONFLICT NEWS FELLA", BSKY + "warosintfella.bsky.social/rss", "en", "osint", 900),
    ("Corporal Frisk", BSKY + "corporalfrisk.com/rss", "en", "osint", 1800),
    ("Crisis Group", BSKY + "crisisgroup.org/rss", "en", "osint", 1800),
    ("CSIS", BSKY + "csis.org/rss", "en", "osint", 1800),
    ("Cyber Detective", BSKY + "cybdetective.bsky.social/rss", "en", "osint", 1800),
    ("D.Radka, #NAFO 🇨🇿🤝🇺🇦", BSKY + "dradka.bsky.social/rss", "cs", "osint", 900),
    ("Dan Silverman", BSKY + "dmsilverman.bsky.social/rss", "en", "osint", 1800),
    ("Danny Palmer", BSKY + "dannypalmer.bsky.social/rss", "en", "osint", 1800),
    ("Data projects by Texty.org.ua", BSKY + "texty.org/rss", "en", "osint", 1800),
    ("David Burbach 🇺🇸", BSKY + "dburbach.bsky.social/rss", "en", "osint", 1800),
    ("David Reevely", BSKY + "davidreevely.bsky.social/rss", "en", "osint", 1800),
    ("David Wearing", BSKY + "davidwearing.bsky.social/rss", "en", "osint", 1800),
#     ("DeepState", TG + "DeepStateUA", "uk", "osint", 900),
    ("Denis Trubetskoy", BSKY + "denistrubetskoy.bsky.social/rss", "ru", "osint", 1800),
    ("Denys from Ukraine", BSKY + "glushko.bsky.social/rss", "uk", "osint", 1800),
    ("Dimko Zhluktenko", BSKY + "dim0kq.bsky.social/rss", "en", "osint", 1800),
    ("Doug Saunders", BSKY + "dougsaunders.bsky.social/rss", "en", "osint", 1800),
    ("Douglas Guilfoyle", BSKY + "djag2.bsky.social/rss", "en", "osint", 1800),
    ("Dr Anna Hájková", BSKY + "ankahajkova.bsky.social/rss", "en", "osint", 1800),
    ("Dr Jo Ball", BSKY + "drjeball.bsky.social/rss", "en", "osint", 1800),
    ("Drobotun Vitalii", BSKY + "drobotunv.bsky.social/rss", "uk", "osint", 1800),
    ("Dzyga's Paw", BSKY + "dzygaspaw.com/rss", "en", "osint", 1800),
    ("eaglecanfly.bsky.social", BSKY + "eaglecanfly.bsky.social/rss", "en", "osint", 1800),
    ("Eliot Higgins", BSKY + "eliothiggins.bsky.social/rss", "en", "osint", 900),
    ("Ember", BSKY + "ember-energy.org/rss", "en", "osint", 1800),
    ("Emmanuelle Chaze", BSKY + "emmanuellechaze.com/rss", "en", "osint", 1800),
    ("Eric Geller", BSKY + "ericjgeller.com/rss", "en", "osint", 1800),
    ("Euan MacDonald", BSKY + "euanmacdonald.bsky.social/rss", "en", "osint", 1800),
    ("Euromaidan Press", BSKY + "euromaidanpress.bsky.social/rss", "en", "osint", 900),
    ("evacide", BSKY + "evacide.bsky.social/rss", "en", "osint", 1800),
    ("Evergreen Intel 👻", BSKY + "vcdgf555.bsky.social/rss", "en", "osint", 1800),
    ("Faine Greenwood", BSKY + "faineg.com/rss", "en", "osint", 900),
    ("Fellas for Europe e.V.", BSKY + "fellas4europe.bsky.social/rss", "de", "osint", 1800),
    ("Feral Feminist", BSKY + "disa-khazad-dum.bsky.social/rss", "en", "osint", 1800),
    ("Florian Flade", BSKY + "florianflade.bsky.social/rss", "de", "osint", 1800),
    ("Franz-Stefan Gady", BSKY + "hoanssolo.bsky.social/rss", "en", "osint", 1800),
    ("French Aid to Europe 🇫🇷🇪🇺", BSKY + "aidefranceukr.bsky.social/rss", "en", "osint", 1800),
    ("GAU", BSKY + "deaidua.org/rss", "en", "osint", 1800),
    ("GeoConfirmed", BSKY + "geoconfirmed.org/rss", "en", "osint", 600),
    ("Giles Wilkes", BSKY + "gilesyb.bsky.social/rss", "en", "osint", 1800),
    ("Giorgi Revishvili", BSKY + "revishvili.bsky.social/rss", "en", "osint", 1800),
    ("Goldy", BSKY + "goldy.horsesass.org/rss", "en", "osint", 1800),
    ("Graham Macklin", BSKY + "grahammacklin.bsky.social/rss", "en", "osint", 1800),
    ("Green Alliance", BSKY + "green-alliance.org.uk/rss", "en", "osint", 1800),
    ("Guillaume ANCEL", BSKY + "guillaumeancel.bsky.social/rss", "fr", "osint", 1800),
    ("Guy Bundestrivago", BSKY + "convolutedname.bsky.social/rss", "en", "osint", 1800),
    ("H I Sutton", BSKY + "covertshores.bsky.social/rss", "en", "osint", 1800),
    ("heinemandave", BSKY + "heinemandave.bsky.social/rss", "en", "osint", 1800),
    ("Igor Sushko", BSKY + "igorsushko.bsky.social/rss", "en", "osint", 1800),
    ("Ilmari Käihkö", BSKY + "kaihko.bsky.social/rss", "fi", "osint", 1800),
    ("InfoSec", BSKY + "infosec.skyfleet.blue/rss", "en", "osint", 900),
    ("InfoSecSherpa 🏔️ Lake Ontario 🚣‍♀️", BSKY + "infosecsherpa.bsky.social/rss", "en", "osint", 1800),
    ("Infosecsie (ツンデレ)", BSKY + "myraccoonhands.com/rss", "en", "osint", 1800),
    ("Inside Ukraine 🇺🇦", BSKY + "insideukraine.bsky.social/rss", "en", "osint", 900),
#     ("Insider Paper", TG + "insiderpaper", "en", "osint", 900),
    ("Intel Night OWL 🦉🇺🇸", BSKY + "intelnightowl.bsky.social/rss", "en", "osint", 900),
    ("Iron-Fella  🇺🇸 🔔🇺🇦  Stark Industries", BSKY + "iron-fella.bsky.social/rss", "en", "osint", 1800),
    ("Jacob Ware", BSKY + "jacobware.bsky.social/rss", "en", "osint", 1800),
    ("Jakub Janovsky", BSKY + "rebel44cz.bsky.social/rss", "cs", "osint", 1800),
    ("James Cameron", BSKY + "jjjcameron.bsky.social/rss", "en", "osint", 1800),
    ("Jana Zikmundova", BSKY + "jzk55.bsky.social/rss", "en", "osint", 1800),
    ("Jeffrey Lewis", BSKY + "armscontrolwonk.bsky.social/rss", "en", "osint", 1800),
    ("Jill Sargent Russell, PhD", BSKY + "jsargentr.bsky.social/rss", "en", "osint", 900),
    ("JMMMMM Fellllla", BSKY + "jmmmmm.bsky.social/rss", "fr", "osint", 1800),
    ("Joe Slowik", BSKY + "pylos.co/rss", "en", "osint", 1800),
    ("Joe Uchill", BSKY + "joeuchill.bsky.social/rss", "en", "osint", 1800),
    ("John Horgan", BSKY + "johnhorgan.bsky.social/rss", "en", "osint", 1800),
    ("John Kostyack", BSKY + "kostyack.bsky.social/rss", "en", "osint", 1800),
    ("Josh Gerstein", BSKY + "joshgerstein.bsky.social/rss", "en", "osint", 1800),
    ("Josh Manning", BSKY + "joshmanning.bsky.social/rss", "en", "osint", 1800),
    ("Julia Subbotina", BSKY + "juliasubbotina.bsky.social/rss", "ru", "osint", 1800),
    ("Justin Wolfers", BSKY + "justinwolfers.bsky.social/rss", "en", "osint", 1800),
    ("JW Mason", BSKY + "jwmason.bsky.social/rss", "en", "osint", 1800),
    ("Kaja Kallas", BSKY + "kajakallas.bsky.social/rss", "en", "osint", 1800),
    ("Kat  🕊️", BSKY + "smith83k.bsky.social/rss", "en", "osint", 1800),
    ("Kate from Kharkiv", BSKY + "kateinkharkiv.bsky.social/rss", "en", "osint", 900),
    ("Katerina Horbunova", BSKY + "blue-eyed.bsky.social/rss", "ru", "osint", 1800),
    ("Kevin Beaumont", "https://cyberplace.social/@GossiTheDog.rss", "en", "osint", 1800),
    ("Kevin Rothrock", BSKY + "kevinrothrock.me/rss", "en", "osint", 1800),
    ("Kyiv Post", BSKY + "kyivpost.com/rss", "ru", "osint", 900),
    ("Lars Wienand", BSKY + "larswienand.bsky.social/rss", "de", "osint", 1800),
    ("Lawfare", BSKY + "lawfaremedia.org/rss", "en", "osint", 1800),
    ("Lisa Forte", BSKY + "lisaforte.bsky.social/rss", "en", "osint", 1800),
    ("Little Think Tank", BSKY + "littlethinktank.fr/rss", "fr", "osint", 900),
    ("Liveuamap", BSKY + "liveuamap.com/rss", "en", "osint", 600),
#     ("Liveuamap", TG + "liveuamap", "en", "osint", 900),
    ("Malcontent News", BSKY + "malcontentnews.bsky.social/rss", "en", "osint", 1800),
    ("Maria Popova", BSKY + "popovaprof.bsky.social/rss", "en", "osint", 1800),
    ("Matthew Ford", BSKY + "warmatters.bsky.social/rss", "en", "osint", 1800),
    ("Matthew Gertz", BSKY + "mattgertz.bsky.social/rss", "en", "osint", 1800),
    ("Matthew Gracie", BSKY + "infosecgoon.bsky.social/rss", "en", "osint", 1800),
    ("Matthew Hay Brown", BSKY + "matthewhaybrown.bsky.social/rss", "en", "osint", 1800),
    ("Matthew Palmer", BSKY + "so3brocktree.bsky.social/rss", "en", "osint", 1800),
    ("Meanwhile in Ukraine", BSKY + "meanwhileua.bsky.social/rss", "en", "osint", 1800),
    ("Michael McFaul", BSKY + "mcfaulmike.bsky.social/rss", "en", "osint", 1800),
    ("Mick Ryan", BSKY + "warinthefuture.bsky.social/rss", "en", "osint", 1800),
    ("Mick Ryan (Futura Doctrina)", "https://mickryan.substack.com/feed", "en", "osint", 3600),
#     ("Middle East Spectator", TG + "Middle_East_Spectator", "en", "osint", 900),
    ("Military Watch Magazine", "https://militarywatchmagazine.com/feeds/headlines", "en", "osint", 1800),
    ("MilitaryLand", BSKY + "militaryland.net/rss", "en", "osint", 1800),
    ("Minkadoo - Keeper of the Flame", BSKY + "minkadoo.bsky.social/rss", "en", "osint", 900),
    ("miСkeУ 🐾 StruntzyFella 😺 🇮🇹🇺🇦🇪🇺🇬🇪", BSKY + "mickeynafofella.bsky.social/rss", "en", "osint", 1800),
    ("Mohamed A. El-Erian", BSKY + "elerianm.bsky.social/rss", "en", "osint", 1800),
    ("monitor", BSKY + "war-monitor.org/rss", "uk", "osint", 900),
    ("Morgan Polikoff", BSKY + "mpolikoff.bsky.social/rss", "en", "osint", 1800),
    ("Mujtaba Rahman", BSKY + "mijrahman.bsky.social/rss", "en", "osint", 1800),
    ("Nadiia Omelchuk🇺🇦", BSKY + "ukrainianart.bsky.social/rss", "uk", "osint", 1800),
    ("Nafnlaus 🇮🇸🇪🇺🇺🇦", BSKY + "nafnlaus.bsky.social/rss", "en", "osint", 1800),
    ("NAFO 69th Sniffing Brigade", BSKY + "69thsb.bsky.social/rss", "en", "osint", 1800),
    ("NAFO'S Grammy", BSKY + "grammynafopart2.bsky.social/rss", "en", "osint", 1800),
    ("NeuroFellaMD 📚🎃👻🧛‍♀️", BSKY + "melissaf.bsky.social/rss", "en", "osint", 1800),
#     ("NEXTA Live", TG + "nexta_live", "ru", "osint", 600),
    ("NickNAFO NicoletteNAFO", BSKY + "nicknafo.bsky.social/rss", "en", "osint", 1800),
    ("Nicolas Hénin", BSKY + "nicolashenin.net/rss", "fr", "osint", 1800),
    ("Nikolas Gvosdev", BSKY + "fpriorbis.bsky.social/rss", "en", "osint", 1800),
    ("Nina", BSKY + "ninaselina.bsky.social/rss", "en", "osint", 1800),
    ("NK News", BSKY + "nknewsorg.bsky.social/rss", "en", "osint", 1800),
#     ("NOELREPORTS", TG + "noel_reports", "en", "osint", 600),
    ("NOELREPORTS", BSKY + "noelreports.com/rss", "en", "osint", 900),
    ("Nordic OSINT Monitor.bsky.social", BSKY + "nordicosintmonitor.bsky.social/rss", "fi", "osint", 1800),
    ("Official Toonie Tuesday", BSKY + "toonietuesday.bsky.social/rss", "en", "osint", 1800),
    ("Oksii ✚ 🇺🇦", BSKY + "oksii33.bsky.social/rss", "en", "osint", 900),
    ("Oleksa Drachewych", BSKY + "odrachewych.bsky.social/rss", "en", "osint", 1800),
    ("Olena Halushka", BSKY + "halushka.bsky.social/rss", "uk", "osint", 1800),
    ("Olga Lautman 🇺🇦", BSKY + "olgalautman.bsky.social/rss", "en", "osint", 1800),
    ("Olga Patlyuk", BSKY + "olgapatluyk.bsky.social/rss", "uk", "osint", 1800),
    ("Orin Kerr", BSKY + "orinkerr.bsky.social/rss", "en", "osint", 1800),
#     ("OSINTdefender", TG + "osintdefender", "en", "osint", 900),
    ("OSINTRadar", BSKY + "osintradar.bsky.social/rss", "en", "osint", 900),
    ("Oz Katerji", BSKY + "ozkaterji.bsky.social/rss", "en", "osint", 1800),
    ("Paul Gogo", BSKY + "paugog.bsky.social/rss", "fr", "osint", 1800),
    ("Paul Rieckhoff", BSKY + "rieckhoff.bsky.social/rss", "en", "osint", 1800),
    ("Pekkaoletettu 🇺🇦 🇫🇮 🇸🇪 🇧🇻 🇩🇰 🇮🇸 🐧🦩", BSKY + "hadetbra2.bsky.social/rss", "fi", "osint", 1800),
    ("Phillips O'Brien", BSKY + "phillipspobrien.bsky.social/rss", "en", "osint", 1800),
    ("Phillips O'Brien (Substack)", "https://phillipspobrien.substack.com/feed", "en", "osint", 3600),
    ("Pufferfish 🇪🇺", BSKY + "culturesurfer.eurosky.social/rss", "de", "osint", 900),
    ("Ragnar Gudmundsson", BSKY + "ragnarbjartur.bsky.social/rss", "en", "osint", 1800),
    ("Romeo Kokriatski", BSKY + "vagrantjourno.bsky.social/rss", "en", "osint", 1800),
    ("Ruth Deyermond", BSKY + "ruthdeyermond.bsky.social/rss", "en", "osint", 1800),
    ("Ryan McBeth", BSKY + "ryanmcbeth.bsky.social/rss", "en", "osint", 1800),
    ("Samuel Bendett", BSKY + "sambendett.bsky.social/rss", "en", "osint", 1800),
    ("Sara Mitchell", BSKY + "sbmitche.bsky.social/rss", "en", "osint", 1800),
    ("Secretary of Defense Rock", BSKY + "sodrock.bsky.social/rss", "en", "osint", 1800),
    ("Seismological Society of America", BSKY + "seismosocam.bsky.social/rss", "en", "osint", 1800),
    ("Shaun Pinner", BSKY + "shaunpinner.bsky.social/rss", "en", "osint", 1800),
    ("Shipwreck", BSKY + "shipwreck75.bsky.social/rss", "en", "osint", 900),
    ("Sinocism", "https://sinocism.com/feed", "en", "osint", 3600),
    ("Stephen McDonell", BSKY + "stephenmcdonell.bsky.social/rss", "en", "osint", 1800),
    ("Stephen Schwartz", BSKY + "atomicanalyst.bsky.social/rss", "en", "osint", 1800),
    ("Steve Herman", BSKY + "newsguy.bsky.social/rss", "en", "osint", 1800),
    ("Steven Heydemann", BSKY + "stevenhyde.bsky.social/rss", "en", "osint", 1800),
    ("Tau Cabalander", BSKY + "taucabalander.bsky.social/rss", "en", "osint", 1800),
    ("TeamYuri #TeamYuri", BSKY + "teamyuri.bsky.social/rss", "en", "osint", 1800),
    ("The Analyst", BSKY + "militaryanalyst.bsky.social/rss", "en", "osint", 1800),
    ("The hedgehog", BSKY + "the-hedgehog.bsky.social/rss", "en", "osint", 900),
    ("The New Voice of Ukraine", BSKY + "english.nv.ua/rss", "ru", "osint", 900),
    ("The Ukrainian Review", BSKY + "theukrainianreview.bsky.social/rss", "uk", "osint", 900),
    ("The War Monitor", BSKY + "warmonitor.net/rss", "en", "osint", 1800),
    ("Thibochemko Thibochemkovich", BSKY + "thibochemko.bsky.social/rss", "fr", "osint", 1800),
    ("Thomas Juneau", BSKY + "thomasjuneau.bsky.social/rss", "en", "osint", 1800),
    ("TP", BSKY + "teep47.bsky.social/rss", "en", "osint", 1800),
    ("Ukraine Advocate 🇺🇦", BSKY + "eugenemcparland.eurosky.social/rss", "en", "osint", 900),
    ("Ukraine Aid Operations", BSKY + "ukraineaidops.org/rss", "en", "osint", 1800),
    ("Ukraine Matters (Georgijs)", BSKY + "ukrainematters.bsky.social/rss", "en", "osint", 1800),
    ("Ukraine Rally DC", BSKY + "ukrainerallydc.bsky.social/rss", "en", "osint", 1800),
    ("Ukraine Vibes 🎧🌻", BSKY + "uavibes.bsky.social/rss", "uk", "osint", 1800),
    ("Ukraine War Brief Podcast", BSKY + "ukrainewarpod.bsky.social/rss", "en", "osint", 1800),
    ("UkraineWorld", BSKY + "ukraineworld.bsky.social/rss", "en", "osint", 1800),
    ("Ukrainki_UA", BSKY + "ukrainki.bsky.social/rss", "de", "osint", 1800),
    ("Ukrainska Pravda 🇺🇦", BSKY + "pravda.ua/rss", "en", "osint", 900),
    ("Ukraїner", BSKY + "ukrainer.bsky.social/rss", "uk", "osint", 1800),
    ("UNITED24", BSKY + "u24.gov.ua/rss", "en", "osint", 1800),
    ("Violet Blue®", BSKY + "violetblue.bsky.social/rss", "en", "osint", 1800),
#     ("War Monitor", TG + "warmonitors", "en", "osint", 600),
    ("WarTranslated", BSKY + "wartranslated.bsky.social/rss", "en", "osint", 900),
    ("Weird Spy Satellite", BSKY + "weirdsatellite.bsky.social/rss", "en", "osint", 900),
    ("Whitney Champion 🍪", BSKY + "whit.zip/rss", "en", "osint", 1800),
    ("Wild Hornets 🐝", BSKY + "wildhornets.bsky.social/rss", "uk", "osint", 1800),
    ("WildBee🐝", BSKY + "wildbeeofficial.bsky.social/rss", "en", "osint", 900),
    ("Yana 🇺🇦", BSKY + "yanadear.bsky.social/rss", "en", "osint", 900),
    ("Yaroslava", BSKY + "strategywoman.bsky.social/rss", "en", "osint", 1800),
    ("Yen-han Chen 陳彥翰 🇹🇼🇺🇸🇺🇦", BSKY + "chen-yenhan.bsky.social/rss", "en", "osint", 1800),
    ("Yuri Chornomorets", BSKY + "y-chornomorets.bsky.social/rss", "uk", "osint", 1800),
    ("🇬🇾🗽Sydette The Dreaded Gorgon🗽🇬🇾", BSKY + "blackamazon.bsky.social/rss", "en", "osint", 900),
    ("💙💯% support 4 Ukraine🇺🇦 &Canada& Mexico🇲🇽 🇸🇪🇨🇦🇸🇪", BSKY + "pauliethaswede.bsky.social/rss", "en", "osint", 1800),
    ("🦋 Still Standing 🦋", BSKY + "imstillstanding.bsky.social/rss", "en", "osint", 900),
    ("Cloudflare Radar", BSKY + "radar.cloudflare.com/rss", "en", "monitor", 1800),
    ("Flightradar24", BSKY + "flightradar24.com/rss", "en", "monitor", 900),
    ("NetBlocks", BSKY + "netblocks.org/rss", "en", "monitor", 600),
    ("OPSGROUP", "https://ops.group/blog/feed/", "en", "monitor", 1800),
    ("Adam Parkhomenko", BSKY + "adamparkhomenko.bsky.social/rss", "en", "finance", 1800),
    ("Alex Selby-Boothroyd", BSKY + "alexselbyb.bsky.social/rss", "en", "finance", 1800),
    ("Andrew Longhurst 🇨🇦 🍉", BSKY + "alonghurst.bsky.social/rss", "en", "finance", 1800),
    ("Anna Goeddeke", BSKY + "annagoeddeke.bsky.social/rss", "de", "finance", 1800),
    ("Apricitas Economics", "https://www.apricitas.io/feed", "en", "finance", 3600),
    ("Armine Yalnizyan", BSKY + "armineyalnizyan.bsky.social/rss", "en", "finance", 1800),
    ("Ben Zipperer", BSKY + "benzipperer.org/rss", "en", "finance", 1800),
    ("Benjamin Braun", BSKY + "benbraun.social/rss", "en", "finance", 1800),
    ("Birthe Larsen", BSKY + "birthelarsen.bsky.social/rss", "da", "finance", 1800),
    ("Blake Shaffer 🇨🇦", BSKY + "blakeshaffer.bsky.social/rss", "en", "finance", 1800),
    ("BrokenBanker", BSKY + "brokenbanker.bsky.social/rss", "en", "finance", 1800),
    ("Carissa Véliz", BSKY + "carissaveliz.bsky.social/rss", "en", "finance", 1800),
    ("CEO of Beckett Mariner", BSKY + "kariizumi.bsky.social/rss", "en", "finance", 900),
    ("CEO of Hung Nerds", BSKY + "sadtomato.hyper.wang/rss", "en", "finance", 1800),
    ("Chris Giles", BSKY + "chrisgiles.ft.com/rss", "en", "finance", 1800),
    ("Christian Weller", BSKY + "profcew.bsky.social/rss", "en", "finance", 1800),
    ("Christopher Webb", BSKY + "cwebbonline.com/rss", "en", "finance", 900),
#     ("Cointelegraph (텔레그램)", TG + "cointelegraph", "en", "finance", 1800),
    ("Colin Camerer", BSKY + "cfcamerer.bsky.social/rss", "en", "finance", 1800),
    ("Concoda", "https://concoda.substack.com/feed", "en", "finance", 3600),
    ("Corporate Europe Observatory (CEO)", BSKY + "corporateeurope.org/rss", "en", "finance", 1800),
    ("Dan Rohde", BSKY + "danrohde.bsky.social/rss", "en", "finance", 1800),
    ("Daniel Knowles", BSKY + "dlknowles.bsky.social/rss", "en", "finance", 1800),
    ("Daryl Fairweather ⛅", BSKY + "fairweatherphd.bsky.social/rss", "en", "finance", 1800),
    ("DataTrek's Nick Colas & Jessica Rabe", BSKY + "datatrekresearch.bsky.social/rss", "en", "finance", 1800),
    ("David A. Weinberg", BSKY + "davidaweinberg.bsky.social/rss", "en", "finance", 1800),
    ("David Rothschild", BSKY + "davmicrot.bsky.social/rss", "en", "finance", 1800),
    ("Dean Baker", BSKY + "deanbaker13.bsky.social/rss", "en", "finance", 1800),
    ("Diane Coyle", BSKY + "dianecoyle1859.bsky.social/rss", "en", "finance", 1800),
    ("Dom White", BSKY + "domw.bsky.social/rss", "en", "finance", 1800),
    ("Doomberg", "https://doomberg.substack.com/feed", "en", "finance", 3600),
    ("Downtown Josh Brown", BSKY + "downtownjoshbrown.bsky.social/rss", "en", "finance", 1800),
    ("Dr. Mike P. Moffatt", BSKY + "mikepmoffatt.bsky.social/rss", "en", "finance", 1800),
    ("Duncan Weldon", BSKY + "duncanweldon.bsky.social/rss", "en", "finance", 1800),
    ("Ed Bradford", BSKY + "fullcarry.net/rss", "en", "finance", 1800),
    ("Erica Ifill", BSKY + "wickdchiq.bsky.social/rss", "en", "finance", 1800),
    ("European Central Bank", BSKY + "ecb.europa.eu/rss", "en", "finance", 1800),
    ("Federal Reserve", BSKY + "federalreserve.gov/rss", "en", "finance", 1800),
    ("Gavin Jackson", BSKY + "gavinjackson.bsky.social/rss", "en", "finance", 1800),
    ("Gbenga Ajilore", BSKY + "gbenga-ajilore.bsky.social/rss", "en", "finance", 1800),
    ("Georg Weizsäcker", BSKY + "georgweizsaecker.bsky.social/rss", "de", "finance", 1800),
    ("George Pearkes", BSKY + "peark.es/rss", "en", "finance", 900),
    ("Gernot Wagner", BSKY + "gwagner.com/rss", "en", "finance", 1800),
    ("Greg Greene (he/him/his)", BSKY + "greene.haus/rss", "en", "finance", 1800),
    ("Guy Berger", BSKY + "econberger.bsky.social/rss", "en", "finance", 1800),
    ("Harris Foster", BSKY + "harris.zone/rss", "en", "finance", 1800),
    ("Ian Smith", BSKY + "iankmsmith.ft.com/rss", "en", "finance", 1800),
    ("Isaiah Bishop", BSKY + "isaiahbishop.bsky.social/rss", "en", "finance", 900),
    ("Jay Kuo", BSKY + "nycjayjay.bsky.social/rss", "en", "finance", 900),
    ("Jeff Doctor", BSKY + "jeff.doctor/rss", "en", "finance", 1800),
    ("Jim Stanford", BSKY + "jimbostanford.bsky.social/rss", "en", "finance", 1800),
    ("Joe Brusuelas", BSKY + "joebrusuelas.bsky.social/rss", "en", "finance", 1800),
    ("Joe Sarling", BSKY + "joesarling.bsky.social/rss", "en", "finance", 1800),
    ("John P de New 🇦🇺🇨🇦🇩🇪🇪🇺", BSKY + "denewjohn.bsky.social/rss", "en", "finance", 1800),
    ("John Quiggin", BSKY + "johnquiggin.bsky.social/rss", "en", "finance", 1800),
    ("Joseph Cotterill", BSKY + "jsphctrl.ft.com/rss", "en", "finance", 1800),
    ("Karl Schamotta", BSKY + "karl-schamotta.bsky.social/rss", "en", "finance", 1800),
    ("Kevin Hjortshøj O’Rourke", BSKY + "kevinhorourke.eurosky.social/rss", "en", "finance", 1800),
    ("Lisa Kramer", BSKY + "lisakramer.com/rss", "en", "finance", 1800),
#     ("MarketTwits", TG + "markettwits", "ru", "finance", 600),
    ("Matt Steinglass", BSKY + "mattsteinglass.bsky.social/rss", "en", "finance", 1800),
    ("Mehdi Hasan", BSKY + "mehdirhasan.bsky.social/rss", "en", "finance", 1800),
    ("Michael Clemens", BSKY + "mclem.org/rss", "en", "finance", 1800),
    ("Mike Murphy", BSKY + "mjamurphy.bsky.social/rss", "en", "finance", 1800),
    ("Naomi Smith", BSKY + "pimlicat.bsky.social/rss", "en", "finance", 1800),
    ("Net Interest", "https://www.netinterest.co/feed", "en", "finance", 3600),
    ("New York Magazine", BSKY + "nymag.com/rss", "en", "finance", 900),
    ("Nicholas Whyte 白怀珂", BSKY + "nwhyte.bsky.social/rss", "en", "finance", 1800),
    ("Nina Jankowicz", BSKY + "ninajankowicz.com/rss", "en", "finance", 1800),
    ("Noahpinion", "https://www.noahpinion.blog/feed", "en", "finance", 3600),
    ("Patrick De Haan", BSKY + "gasbuddyguy.bsky.social/rss", "en", "finance", 1800),
    ("Paul Kiernan", BSKY + "pkwsj.bsky.social/rss", "en", "finance", 1800),
    ("Paul Langley", BSKY + "paullangley.bsky.social/rss", "en", "finance", 1800),
    ("Paul Lewis", BSKY + "paullewismoney.bsky.social/rss", "en", "finance", 1800),
    ("possSCREAM, the CEO of Tricky", BSKY + "possqueen.dev/rss", "en", "finance", 900),
    ("Prof Dynarski", BSKY + "dynarski.bsky.social/rss", "en", "finance", 1800),
    ("Robin Brooks", BSKY + "robin-j-brooks.bsky.social/rss", "en", "finance", 1800),
    ("Sam Freedman", BSKY + "samfr.bsky.social/rss", "en", "finance", 1800),
    ("Sascha O. Becker", BSKY + "essobecker.bsky.social/rss", "en", "finance", 1800),
    ("Sean Casten", BSKY + "seancasten.bsky.social/rss", "en", "finance", 1800),
    ("Stanley Pignal", BSKY + "spignal.bsky.social/rss", "en", "finance", 1800),
    ("Stef Walter", BSKY + "stephaniewalter.bsky.social/rss", "en", "finance", 1800),
    ("Steve Rattner", BSKY + "steverattner.bsky.social/rss", "en", "finance", 1800),
    ("The Overshoot", "https://theovershoot.co/feed", "en", "finance", 3600),
    ("The Wall Street Journal", BSKY + "wsj.com/rss", "en", "finance", 900),
    ("Thiemo Fetzer 🇪🇺🇺🇦 - same handle elsewhere", BSKY + "trfetzer.com/rss", "en", "finance", 1800),
    ("Tim Leunig", BSKY + "timleunig.bsky.social/rss", "en", "finance", 1800),
    ("Toby Nangle", BSKY + "tobyn.bsky.social/rss", "en", "finance", 1800),
    ("Travis Reese (Against war with NATO)", BSKY + "ctreese2.bsky.social/rss", "en", "finance", 1800),
    ("Trevon Logan", BSKY + "trevondlogan.bsky.social/rss", "en", "finance", 1800),
    ("Vince D. Monroy", BSKY + "vincedmonroy.bsky.social/rss", "en", "finance", 1800),
    ("VoxEU @ CEPR", BSKY + "voxeu.org/rss", "en", "finance", 1800),
#     ("Walter Bloomberg", TG + "walterbloomberg", "en", "finance", 600),
#     ("Watcher.Guru", TG + "WatcherGuru", "en", "finance", 900),
    ("Wolf Street", "https://wolfstreet.com/feed/", "en", "finance", 1800),
#     ("Wu Blockchain", TG + "wublockchainenglish", "en", "finance", 900),
#     ("金十数据", TG + "jin10data", "zh", "finance", 600),
    ("Alex Hern", BSKY + "hern.bsky.social/rss", "en", "corp", 1800),
    ("alex williams", BSKY + "atwilliams.bsky.social/rss", "en", "corp", 1800),
    ("Amazon", "https://www.aboutamazon.com/news/rss", "en", "corp", 1800),
    ("Apple Newsroom", "https://www.apple.com/newsroom/rss-feed.rss", "en", "corp", 1800),
    ("Benj Edwards", BSKY + "benjedwards.com/rss", "en", "corp", 1800),
    ("Big Technology", "https://www.bigtechnology.com/feed", "en", "corp", 3600),
    ("Brittney Ball", BSKY + "briitoeknee.substack.com/rss", "en", "corp", 1800),
    ("Catrina, CEO of Ventress", BSKY + "ohcatrina.bsky.social/rss", "en", "corp", 1800),
    ("Charly Salonius-Pasternak", BSKY + "charlyjsp.bsky.social/rss", "en", "corp", 1800),
    ("Chris Stokel-Walker", BSKY + "stokel.bsky.social/rss", "en", "corp", 1800),
    ("Dr. Chinasa T. Okolo", BSKY + "chinasa.bsky.social/rss", "en", "corp", 1800),
    ("Ed Bott", BSKY + "edbott.com/rss", "en", "corp", 1800),
    ("Edward Harrison", BSKY + "edwardnh.bsky.social/rss", "de", "corp", 1800),
    ("Exponential View", "https://www.exponentialview.co/feed", "en", "corp", 3600),
    ("Google", "https://blog.google/rss/", "en", "corp", 1800),
    ("Hacker News", "https://hnrss.org/frontpage", "en", "corp", 1800),
    ("Hans Tino Hansen", BSKY + "hanstino.bsky.social/rss", "da", "corp", 1800),
    ("Harry McCracken", BSKY + "harrymccracken.com/rss", "en", "corp", 1800),
    ("Import AI", "https://importai.substack.com/feed", "en", "corp", 3600),
    ("Jon Keegan", BSKY + "jonkeegan.com/rss", "en", "corp", 1800),
    ("Jordan Novet", BSKY + "jordannovet.cnbc.com/rss", "en", "corp", 1800),
    ("Julia Coronado", BSKY + "jc-econ.bsky.social/rss", "en", "corp", 1800),
    ("Linda Yueh", BSKY + "lindayueh.bsky.social/rss", "en", "corp", 1800),
    ("Mary Branscombe", BSKY + "marypcbuk.bsky.social/rss", "en", "corp", 900),
    ("Meta Newsroom", "https://about.fb.com/feed/", "en", "corp", 1800),
    ("Microsoft", "https://blogs.microsoft.com/feed/", "en", "corp", 1800),
    ("Not Boring", "https://www.notboring.co/feed", "en", "corp", 3600),
    ("NVIDIA Blog", "https://blogs.nvidia.com/feed/", "en", "corp", 1800),
    ("NVIDIA Newsroom", "https://nvidianews.nvidia.com/releases.xml", "en", "corp", 1800),
    ("Olivier Simard-Casanova", BSKY + "o.simardcasanova.net/rss", "en", "corp", 1800),
    ("One Useful Thing", "https://www.oneusefulthing.org/feed", "en", "corp", 3600),
    ("OpenAI", "https://openai.com/news/rss.xml", "en", "corp", 1800),
    ("Platformer", "https://www.platformer.news/feed", "en", "corp", 3600),
    ("Rob Pegoraro", BSKY + "robpegoraro.com/rss", "en", "corp", 1800),
    ("Roberto Baldwin", BSKY + "strngwys.bsky.social/rss", "en", "corp", 1800),
    ("Samsung Newsroom", "https://news.samsung.com/global/feed", "en", "corp", 1800),
    ("shanley", BSKY + "shanley.com/rss", "en", "corp", 1800),
    ("Slashdot", "https://rss.slashdot.org/Slashdot/slashdotMain", "en", "corp", 1800),
    ("Stratechery", "https://stratechery.com/feed/", "en", "corp", 3600),
    ("Tim Carmody", BSKY + "tcarmody.bsky.social/rss", "en", "corp", 900),
    ("Travis", BSKY + "coloradotravis.bsky.social/rss", "en", "corp", 1800),
    ("Wes Davis", BSKY + "blunderchief.blather.ing/rss", "en", "corp", 1800),
    ("🎃 🧙🏻‍♀️Yell 👻 Growler💀🎃", BSKY + "yaelwrites.com/rss", "en", "corp", 1800),
    ("+972 Magazine", BSKY + "972mag.com/rss", "en", "media", 1800),
    ("AFP", BSKY + "afp.com/rss", "fr", "media", 600),
    ("AFP Fact Check", BSKY + "factcheck.afp.com/rss", "en", "media", 1800),
    ("AFP News Agency", BSKY + "en.afp.com/rss", "en", "media", 900),
#     ("Agentstvo", TG + "agentstvonews", "ru", "media", 1800),
    ("Al Jazeera", BSKY + "aljazeera.com/rss", "en", "media", 900),
#     ("Al Jazeera English (텔레그램)", TG + "AJENews_Official", "en", "media", 900),
    ("Alaska Beacon", BSKY + "alaskabeacon.com/rss", "en", "media", 1800),
    ("Alex Ip 葉清霖", BSKY + "alexip718.com/rss", "en", "media", 900),
    ("AP", BSKY + "apnews.com/rss", "en", "media", 600),
    ("Arizona Mirror", BSKY + "azmirror.com/rss", "en", "media", 1800),
    ("Assigned Media", BSKY + "assignedmedia.org/rss", "en", "media", 1800),
#     ("ASTRA", TG + "astrapress", "ru", "media", 900),
#     ("Baza", TG + "bazabazon", "ru", "media", 900),
    ("Bloomberg", BSKY + "bloomberg.com/rss", "en", "media", 900),
    ("Bylines Cymru", BSKY + "bylines.cymru/rss", "en", "media", 1800),
    ("Bylines Network", BSKY + "bylinesnetwork.co.uk/rss", "en", "media", 900),
    ("Bylines Scotland", BSKY + "bylines.scot/rss", "en", "media", 1800),
    ("Canary Media Inc.", BSKY + "canarymedia.com/rss", "en", "media", 1800),
    ("Central Bylines", BSKY + "centralbylines.co.uk/rss", "en", "media", 1800),
    ("Chicago Reader", BSKY + "chicagoreader.com/rss", "en", "media", 1800),
    ("Chicago Tribune", BSKY + "chicagotribune.com/rss", "en", "media", 900),
    ("COYOTE", BSKY + "coyotemedia.org/rss", "en", "media", 1800),
    ("Der Spiegel", BSKY + "spiegel.de/rss", "de", "media", 1800),
    ("Devex", BSKY + "devex.com/rss", "en", "media", 1800),
    ("East Anglia Bylines", BSKY + "eastangliabylines.co.uk/rss", "en", "media", 900),
    ("Endpoints News", BSKY + "endpts.com/rss", "en", "media", 1800),
#     ("Exilenova+", TG + "exilenova_plus", "uk", "media", 900),
    ("Financial Times", BSKY + "financialtimes.com/rss", "en", "media", 900),
    ("Fox News - Breaking News Updates | Latest News Headlines | P", BSKY + "foxnews.com.web.brid.gy/rss", "en", "media", 900),
    ("France 24", BSKY + "france24.com/rss", "fr", "media", 1800),
    ("Georgia Recorder", BSKY + "georgiarecorder.com/rss", "en", "media", 1800),
    ("Global Investigative Journalism Network", BSKY + "gijn.org/rss", "en", "media", 1800),
    ("Global Voices", BSKY + "globalvoices.org/rss", "en", "media", 1800),
    ("Grist", BSKY + "grist.org/rss", "en", "media", 1800),
    ("Halifax Examiner", BSKY + "halifaxexaminer.ca/rss", "en", "media", 1800),
    ("Hell Gate *subscribe today!*", BSKY + "hellgatenyc.com/rss", "en", "media", 1800),
    ("HELL Kennedy", BSKY + "helenkennedy.com/rss", "en", "media", 900),
    ("High Country News", BSKY + "highcountrynews.org/rss", "en", "media", 1800),
    ("Hong Kong Free Press HKFP", BSKY + "hongkongfp.com/rss", "en", "media", 900),
    ("Indiana Capital Chronicle", BSKY + "indianacapitalchronicle.com/rss", "en", "media", 1800),
    ("InRangeTV", BSKY + "inrange.tv/rss", "en", "media", 1800),
    ("Jack Jenkins", BSKY + "jackjenkins.me/rss", "en", "media", 1800),
    ("John Voorhees", BSKY + "johnvoorhees.macstories.net/rss", "en", "media", 1800),
    ("Kentucky Lantern", BSKY + "kentuckylantern.com/rss", "en", "media", 1800),
    ("KFF Health News", BSKY + "kffhealthnews.org/rss", "en", "media", 1800),
    ("Kyiv Independent", BSKY + "kyivindependent.com/rss", "en", "media", 600),
    ("Le Monde", BSKY + "lemonde.fr/rss", "fr", "media", 1800),
    ("Le Monde in English", BSKY + "english.lemonde.fr/rss", "en", "media", 900),
    ("Louisiana Illuminator", BSKY + "lailluminator.com/rss", "en", "media", 1800),
#     ("Mash", TG + "breakingmash", "ru", "media", 900),
    ("Mediazona English", BSKY + "en.zona.media/rss", "en", "media", 1800),
    ("Meduza", BSKY + "meduza.io/rss", "en", "media", 900),
#     ("Meduza (텔레그램)", TG + "meduzalive", "ru", "media", 900),
    ("Minnesota Reformer", BSKY + "minnesotareformer.com/rss", "en", "media", 1800),
    ("Mississippi Free Press", BSKY + "mississippifreepress.org/rss", "en", "media", 900),
    ("NC Newsline", BSKY + "ncnewsline.com/rss", "en", "media", 1800),
    ("Nebraska Examiner", BSKY + "nebraskaexaminer.com/rss", "en", "media", 1800),
    ("Nevada Current", BSKY + "nevadacurrent.com/rss", "en", "media", 1800),
    ("New Hampshire Bulletin", BSKY + "newhampshirebulletin.com/rss", "en", "media", 1800),
    ("New York Times", BSKY + "nytimes.com/rss", "en", "media", 900),
    ("Nieman Lab", BSKY + "niemanlab.org/rss", "en", "media", 1800),
    ("Noema Magazine", BSKY + "noemamag.com/rss", "en", "media", 1800),
    ("North East Bylines", BSKY + "northeastbylines.co.uk/rss", "en", "media", 1800),
    ("North West Bylines", BSKY + "northwestbylines.co.uk/rss", "en", "media", 1800),
    ("Oregon Capital Chronicle", BSKY + "oregoncapitalchronicle.com/rss", "en", "media", 1800),
    ("Pennsylvania Capital-Star", BSKY + "penncapital-star.com/rss", "en", "media", 1800),
    ("Peter Aldhous", BSKY + "peteraldhous.com/rss", "en", "media", 1800),
    ("Philadelphia Inquirer", BSKY + "inquirer.com/rss", "en", "media", 900),
    ("Planet Detroit", BSKY + "planetdetroit.org/rss", "en", "media", 1800),
    ("Politico", BSKY + "politico.com/rss", "en", "media", 1800),
    ("Prism", BSKY + "prismreports.org/rss", "en", "media", 1800),
    ("ProPublica", BSKY + "propublica.org/rss", "en", "media", 1800),
#     ("Quds News Network (텔레그램)", TG + "QudsNen", "en", "media", 900),
    ("Red Sox", BSKY + "redsox.com/rss", "en", "media", 1800),
    ("Reuters", BSKY + "reuters.com/rss", "en", "media", 600),
    ("Rhode Island Current", BSKY + "rhodeislandcurrent.com/rss", "en", "media", 1800),
#     ("RIA Novosti (텔레그램)", TG + "rian_ru", "ru", "media", 900),
    ("San Francisco Chronicle", BSKY + "sfchronicle.com/rss", "en", "media", 900),
    ("SC Daily Gazette", BSKY + "scdailygazette.com/rss", "en", "media", 1800),
    ("Sea of Thieves", BSKY + "seaofthieves.com/rss", "en", "media", 1800),
    ("Source New Mexico", BSKY + "sourcenm.com/rss", "en", "media", 1800),
    ("South Dakota Searchlight", BSKY + "southdakotasearchlight.com/rss", "en", "media", 1800),
    ("South Florida Sun Sentinel", BSKY + "sun-sentinel.com/rss", "en", "media", 1800),
    ("Stateline", BSKY + "stateline.org/rss", "en", "media", 1800),
    ("States Newsroom", BSKY + "statesnewsroom.com/rss", "en", "media", 1800),
#     ("Supernova+", TG + "supernova_plus", "ru", "media", 900),
#     ("Suspilne (텔레그램)", TG + "suspilnenews", "uk", "media", 900),
    ("Sussex Bylines", BSKY + "sussexbylines.co.uk/rss", "en", "media", 1800),
#     ("TASS (텔레그램)", TG + "tass_agency", "ru", "media", 900),
    ("Texas Observer", BSKY + "texasobserver.org/rss", "en", "media", 1800),
    ("Texas Tribune", BSKY + "texastribune.org/rss", "en", "media", 1800),
    ("The 51st", BSKY + "51st.news/rss", "en", "media", 1800),
    ("The Barents Observer", BSKY + "thebarentsobserver.com/rss", "en", "media", 1800),
    ("The Boston Globe", BSKY + "bostonglobe.com/rss", "en", "media", 1800),
    ("The City Reporter", BSKY + "thecityreporter.nyc/rss", "en", "media", 1800),
    ("The Colorado Sun ☀️", BSKY + "coloradosun.com/rss", "en", "media", 1800),
    ("The Conversation AUNZ", BSKY + "aunz.theconversation.com/rss", "en", "media", 1800),
    ("The Conversation UK", BSKY + "uk.theconversation.com/rss", "en", "media", 1800),
    ("The Economist", BSKY + "economist.com/rss", "en", "media", 1800),
    ("The Flytrap", BSKY + "theflytrapmedia.com/rss", "en", "media", 1800),
    ("The Guardian", BSKY + "theguardian.com/rss", "en", "media", 900),
    ("The Independent", BSKY + "the-independent.com/rss", "en", "media", 1800),
    ("The Insider", BSKY + "theins.press/rss", "en", "media", 1800),
    ("The Intercept", BSKY + "theintercept.com/rss", "en", "media", 1800),
    ("The Moscow Times", BSKY + "themoscowtimes.com/rss", "en", "media", 1800),
    ("The New York Times - Breaking News, US News, World News and ", BSKY + "nytimes.com.web.brid.gy/rss", "en", "media", 1800),
    ("The Saturday Paper", BSKY + "thesaturdaypaper.com.au/rss", "en", "media", 900),
    ("The Stranger", BSKY + "thestranger.com/rss", "en", "media", 1800),
    ("The Times and Sunday Times", BSKY + "thetimes.com/rss", "en", "media", 900),
    ("The Times of Israel", BSKY + "timesofisrael.com/rss", "en", "media", 1800),
    ("The Trace", BSKY + "thetrace.org/rss", "en", "media", 1800),
    ("The Tyee", BSKY + "thetyee.ca/rss", "en", "media", 1800),
    ("The Urbanist", BSKY + "theurbanist.org/rss", "en", "media", 1800),
    ("The Virginian-Pilot", BSKY + "pilotonline.com/rss", "en", "media", 900),
    ("The Xylom", BSKY + "thexylom.com/rss", "en", "media", 1800),
    ("U.S. Consumer Product Safety Commission", BSKY + "cpsc.gov/rss", "en", "media", 1800),
#     ("Ukrainska Pravda (텔레그램)", TG + "ukrpravda_news", "uk", "media", 900),
    ("UN Environment Programme", BSKY + "unep.org/rss", "en", "media", 1800),
#     ("UNIAN (텔레그램)", TG + "uniannet", "uk", "media", 900),
    ("Votebeat", BSKY + "votebeat.org/rss", "en", "media", 1800),
    ("Washington Post", BSKY + "washingtonpost.com/rss", "en", "media", 900),
    ("WBEZ", BSKY + "wbez.org/rss", "en", "media", 1800),
    ("WBUR", BSKY + "wbur.org/rss", "en", "media", 1800),
    ("West England Bylines", BSKY + "westenglandbylines.co.uk/rss", "en", "media", 1800),
    ("West Virginia Watch", BSKY + "westvirginiawatch.com/rss", "en", "media", 1800),
    ("What The Trans?! 🏳️‍⚧️", BSKY + "whatthetrans.com/rss", "en", "media", 1800),
    ("Wisconsin Examiner", BSKY + "wisconsinexaminer.com/rss", "en", "media", 1800),
    ("WyoFile", BSKY + "wyofile.com/rss", "en", "media", 1800),
    ("Yorkshire Bylines", BSKY + "yorkshirebylines.co.uk/rss", "en", "media", 1800),
#     ("Александр Шуваев", TG + "aleksandr_shuvaev", "ru", "media", 900),
#     ("Гусев", TG + "gusev_36", "ru", "media", 900),
#     ("Медуза — все новости", TG + "meduza_news", "ru", "media", 900),
#     ("ANNA NEWS", TG + "anna_news", "ru", "partisan", 900),
#     ("Colonelcassad", TG + "boris_rozhin", "ru", "partisan", 900),
#     ("Directorate 4", TG + "directorate4", "ru", "partisan", 900),
#     ("Intel Slava", TG + "IntelSlava", "en", "partisan", 900),
    ("Iran News Update", "https://irannewsupdate.com/feed/", "en", "partisan", 1800),
#     ("Military Informant", TG + "milinfolive", "ru", "partisan", 900),
#     ("ParsToday Russian 🇮🇷", TG + "parstodayrussian", "ru", "partisan", 900),
#     ("Press TV (텔레그램)", TG + "presstv", "en", "partisan", 1800),
#     ("Readovka", TG + "readovkanews", "ru", "partisan", 900),
#     ("Rybar", TG + "rybar", "ru", "partisan", 900),
#     ("Two Majors", TG + "dva_majors", "ru", "partisan", 900),
#     ("Tynu40k Goblina (oper.ru)", TG + "oper_goblin", "ru", "partisan", 900),
#     ("U_G_M", TG + "ukr_g_m", "uk", "partisan", 900),
#     ("WarGonzo", TG + "wargonzo", "ru", "partisan", 1800),
#     ("АЗИАТАРЬ", TG + "rybar_pacific", "ru", "partisan", 900),
#     ("АМЕРИКАРЬ", TG + "rybar_america", "ru", "partisan", 900),
#     ("АФРИКАРЬ", TG + "rybar_africa", "ru", "partisan", 900),
#     ("Балканская сплетница", TG + "balkanossiper", "ru", "partisan", 900),
#     ("БелВПО", TG + "belarus_vpo", "ru", "partisan", 900),
#     ("Буданбай — Казахстан и Центральная Азия", TG + "grpatkz", "uk", "partisan", 900),
#     ("ГАСПАРЯН", TG + "asgasparyan", "ru", "partisan", 900),
#     ("ГРИГОРЬЕВ", TG + "maximgrigoryev", "ru", "partisan", 900),
#     ("ЕВРОПАРЬ", TG + "evropar", "ru", "partisan", 900),
#     ("Игорь Коротченко", TG + "igor_korotchenko", "ru", "partisan", 900),
#     ("КАВКАЗАРЬ", TG + "caucasar", "ru", "partisan", 900),
#     ("ЛАТИНАРЬ", TG + "rybar_latam", "ru", "partisan", 900),
#     ("Мир Михаила Онуфриенко", TG + "mikle1on", "ru", "partisan", 900),
#     ("Новости сегодня", TG + "listnewsru", "ru", "partisan", 900),
#     ("Общественная палата РФ | ОП РФ", TG + "oprf_official", "ru", "partisan", 900),
#     ("ОРИЕНТАРЬ", TG + "rybar_mena", "ru", "partisan", 900),
#     ("Скурлатов live", TG + "skurlatovlive", "ru", "partisan", 900),
#     ("СЛУЦКИЙ", TG + "slutsky_l", "ru", "partisan", 900),
#     ("СОЛОВЬЁВ", TG + "solovievlive", "ru", "partisan", 900),
#     ("ТУРАНАРЬ", TG + "rybar_stan", "ru", "partisan", 900),
]
SOCIAL_STATE = {}  # 주소 -> {items, next, cond, error}
SOCIAL_MAX_AGE = 48 * 3600  # 글이 뜸한 분석가 계정도 보이게 이틀치
RE_ONLY_LINKS = re.compile(r"(?:https?://\S+\s*)+")
# RE_TG_BLOCK = re.compile(r'<div class="tgme_widget_message_wrap.*?(?=<div class="tgme_widget_message_wrap|\Z)', re.S)
# RE_TG_TEXT = re.compile(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', re.S)
# RE_TG_TIME = re.compile(r'<time[^>]*datetime="([^"]+)"')
# RE_TG_POST = re.compile(r'data-post="([^"]+)"')
social_plat = lambda url: "tg" if url.startswith(TG) else "truth" if url.startswith(TRUTH) else "bsky" if url.startswith(BSKY) else "rss"
# 블루스카이는 웹 RSS 대신 공식 공개 API 로 받는다 (10-28 사용자 승인). 웹 RSS 는 bsky.app/profile/<이름>/rss → 302 → /profile/did:…/rss 로 계정 하나에 두 번 부르고,
# 재시작 때 1초 간격(실제 초당 2번)으로도 약 4분·500번 뒤 429 로 막혔다(오류 계정 215). 공개 API 는 다른 서버이고 계정 하나에 한 번이다.
# 웹 RSS 와 같게: 답글 빼고(filter=posts_no_replies) 최근 30개, 다시 올린 글(reason)은 뺀다. 글 주소는 RSS 때와 같은 꼴(지금 이름 + 글 번호)이라 id·번역 기억이 그대로 맞는다.
BSKY_API = "https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed"
BSKY_DID_FILE = os.path.join(DATA_DIR, "bsky_did.json")  # 목록의 이름 -> did. 한 번 받은 계정은 did 로 부른다(이름을 바꿔도 끊기지 않게 — 소셜 창 제안)
BSKY_DID, BSKY_DID_LOCK = {}, threading.Lock()
try:
    with open(BSKY_DID_FILE, encoding="utf-8") as _f: BSKY_DID.update(json.load(_f))
except Exception:
    pass
# 계정 주인이 '로그인한 사람에게만 보이기'로 해 둔 계정(작성자 라벨 !no-unauthenticated — 웹 RSS 는 403 을 주던 31곳)은 그 뜻대로 글을 쓰지 않고 하루 뒤 다시 본다(설정을 바꿨을 수 있어 목록에서 빼지는 않는다)
SOCIAL_NOAUTH_REST = 86400
SOCIAL_BSKY_GONE_REST = 6 * 3600  # 공개 API 가 400(계정을 못 찾음)을 주면 쉬는 시간


class SocialNoAuth(Exception):
    pass


def _bsky_handle(url):
    return url[len(BSKY):].split("/")[0]


def _bsky_text(rec):
    """글 본문을 웹 RSS 와 똑같이 만든다 — 같아야 번역 기억(본문으로 맞춤)이 그대로 쓰인다(10-28 계정 20곳 글 490개로 견줌):
    ① 본문 속 링크(facets, UTF-8 바이트 자리) 가운데 '...'로 줄여 표시한 것은 전체 주소로 ② 링크 카드 주소는 본문에 없을 때만 뒤에 붙이고
    ③ 다른 글을 인용한 글에는 RSS 가 붙이던 꼬리 문구를 붙인다"""
    raw, last = (rec.get("text") or "").encode("utf-8"), None
    spans = []
    for f in rec.get("facets") or []:
        uri = next((ft.get("uri") for ft in f.get("features") or [] if str(ft.get("$type", "")).endswith("#link") and ft.get("uri")), "")
        ix = f.get("index") or {}
        s, e = ix.get("byteStart"), ix.get("byteEnd")
        if uri and isinstance(s, int) and isinstance(e, int) and 0 <= s < e <= len(raw) and raw[s:e].rstrip().endswith((b"...", "…".encode("utf-8"))):
            spans.append((s, e, uri))  # 줄여 표시한 링크만 (온전히 보인 'golang.org/x/net' 같은 것은 RSS 도 그대로 뒀다)
    for s, e, uri in sorted(spans, reverse=True):
        if last is not None and e > last: continue  # 겹치는 자리는 건너뛴다
        raw, last = raw[:s] + uri.encode("utf-8") + raw[e:], s
    text, emb = raw.decode("utf-8", "replace"), rec.get("embed") or {}
    card = (emb.get("external") or {}).get("uri") if emb.get("$type") == "app.bsky.embed.external" else ""
    if card and card not in text: text += "\n" + card
    if emb.get("$type") in ("app.bsky.embed.record", "app.bsky.embed.recordWithMedia"): text += "\n\n[contains quote post or other embedded content]"
    return text


def _bsky_did_keep(handle, did):
    if not did or BSKY_DID.get(handle) == did: return
    with BSKY_DID_LOCK:
        BSKY_DID[handle] = did
        try:
            with open(BSKY_DID_FILE + ".tmp", "w", encoding="utf-8") as f: json.dump(BSKY_DID, f, ensure_ascii=False)
            os.replace(BSKY_DID_FILE + ".tmp", BSKY_DID_FILE)
        except Exception as e:
            print("[market] 블루스카이 did 저장 실패:", e)


def _social_text(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(re.sub(r"<br\s*/?>", " ", s or "")))).strip()


def _social_posts(url, res):
    """(본문, 링크, 시각 글) 목록. 트루스소셜·블루스카이(10-28 공개 API)는 JSON, 나머지는 RSS·Atom(제목이 있으면 제목, 없으면 본문 — Mastodon 글은 제목이 없다)"""
    if url.startswith(BSKY):
        out = []
        for x in res.json().get("feed") or []:
            p = x.get("post") or {}
            a, uri = p.get("author") or {}, p.get("uri") or ""
            if x.get("reason") or "/app.bsky.feed.post/" not in uri: continue  # 다시 올린 글은 뺀다(웹 RSS 도 뺐다) — 남의 글이라 아래 라벨 보기보다 먼저
            if any(lb.get("val") == "!no-unauthenticated" for lb in a.get("labels") or []): raise SocialNoAuth()
            _bsky_did_keep(_bsky_handle(url), a.get("did"))
            rec = p.get("record") or {}
            out.append((_social_text(_bsky_text(rec)), BSKY + (a.get("handle") or _bsky_handle(url)) + "/post/" + uri.rsplit("/", 1)[-1], rec.get("createdAt") or p.get("indexedAt") or ""))
        return out
#     if url.startswith(TG):
#         out = []
#         for blk in RE_TG_BLOCK.findall(res.text):
#             m_text, m_time, m_post = RE_TG_TEXT.search(blk), RE_TG_TIME.search(blk), RE_TG_POST.search(blk)
#             if m_text and m_time and m_post: out.append((_social_text(m_text.group(1)), "https://t.me/" + m_post.group(1), m_time.group(1)))
#         return out
    if url.startswith(TRUTH):
        out = []
        for s in res.json():
            src = s.get("reblog") or s
            text = _social_text(src.get("content")) or ("(사진·영상)" if src.get("media_attachments") else "")
            if s.get("reblog") and text: text = "↻ " + text  # 다른 계정 글을 다시 올린 것
            out.append((text, s.get("url") or src.get("url") or "", s.get("created_at") or ""))
        return out
    out = []
    for node in ET.fromstring(res.content).iter():
        if node.tag.split("}")[-1] not in ("item", "entry"): continue
        f = {}
        for c in node: f.setdefault(c.tag.split("}")[-1], (c.text or "").strip() or c.get("href", ""))
        text = _social_text(f.get("title")) or _social_text(f.get("description") or f.get("content") or f.get("summary"))
        out.append((text, html.unescape(f.get("link", "")), f.get("pubDate") or f.get("published") or f.get("updated") or ""))
    return out


def _fetch_social(feed):
    name, url, lang, grp, every = feed
    if url.startswith(TG): return  # 텔레그램 미리보기는 요청하지 않는다.
    state, now = SOCIAL_STATE[url], time.time()
    try:
        if url.startswith(BSKY):  # 블루스카이는 공개 API (위 BSKY_API) — 한 번 받은 계정은 did 로. ETag 가 없어 조건부 요청은 하지 않는다
            handle = _bsky_handle(url)
            res = SESSION.get(BSKY_API, params={"actor": BSKY_DID.get(handle, handle), "limit": 30, "filter": "posts_no_replies"}, timeout=8)
        else:
            res = SESSION.get(url, headers=state["cond"], timeout=8)
        if res.status_code == 304:  # 바뀐 게 없음 — 계정이 살아 있으니 앞서 실패한 표시를 지운다 (안 지우면 새 글이 올라와 200 을 받을 때까지 오류 계정으로 센다)
            state.update(next=now + every, error=None)
            return
        if res.status_code == 429:  # 너무 잦다: 이 계정만 30분 쉬던 것을 사이트 전체를 잠깐 멈추고 간격을 넓히는 것으로 (10-28 — 몰림 한 번에 블루스카이 192곳이 30분씩 빠졌다)
            state["next"], state["error"] = _social_throttle(url, res.headers.get("Retry-After")), "HTTP 429 (사이트 전체 잠깐 쉼)"
            return
        if res.status_code == 400 and url.startswith(BSKY):  # 공개 API 가 계정을 못 찾음(이름이 바뀌었는데 did 를 아직 모름 · 지워진·정지된 계정) — 5분마다 헛요청하지 않게 쉰다 (소셜 창 제안)
            state["next"], state["error"] = now + SOCIAL_BSKY_GONE_REST, "HTTP 400 (계정을 못 찾음 — 6시간 쉼)"
            return
        if res.status_code in (401, 403):  # 막는다는 뜻: 30분 쉰다
            state["next"], state["error"] = now + 1800, "HTTP " + str(res.status_code) + " (30분 쉬는 중)"
            return
        res.raise_for_status()
        posts = _social_posts(url, res)
    except SocialNoAuth:  # 로그인한 사람에게만 보이게 해 둔 계정 — 글을 쓰지 않고 하루 뒤 다시 본다
        state.update(items=[], next=now + SOCIAL_NOAUTH_REST, error="로그인해야 보이는 계정 (하루 쉼)")
        return
    except Exception as e:
        state["next"], state["error"] = now + 300, (type(e).__name__ + ": " + str(e))[:200]
        return
    items, plat = [], social_plat(url)
    for text, link, when in posts:
        ts = _parse_date(when, lang)
        if not text or not ts or not link.startswith(("http://", "https://")): continue
        if ts < now - SOCIAL_MAX_AGE or ts > now + 600: continue
        if text.startswith("@") or RE_ONLY_LINKS.fullmatch(text): continue  # 남의 글에 단 답글 · 주소만 있는 글
        title = text[:400]
        items.append({"id": hashlib.md5(link.encode()).hexdigest()[:10], "title": title, "link": link, "src": name, "lang": lang, "grp": grp, "plat": plat,
                      "cat": _classify(title, "general"), "ts": int(min(ts, now))})
    cond = {"If-None-Match": res.headers.get("ETag"), "If-Modified-Since": res.headers.get("Last-Modified")}
    state.update(items=items, cond={k: v for k, v in cond.items() if v}, error=None, next=now + every * random.uniform(0.85, 1.15))


SOCIAL_POOL = ThreadPoolExecutor(max_workers=8)  # 소셜 전용 일꾼 (10-28: 뉴스 피드 1,500개와 FEED_POOL 을 같이 쓰면 재시작 직후 소셜이 뒤로 밀렸다)
SOCIAL_HOST_PAR = {"bsky.app": 2}  # 한 곳에 동시에 보내는 요청 수 (그 밖의 곳은 2) — 10-28 09:43 재빌드 때 블루스카이 4개씩이면 첫 회차에 막혀(오류 계정 31→151, 블루스카이 글 3,660→2,081) 2로
SOCIAL_FIRST_GAP = {"bsky.app": 1.0}  # 초: 재시작 첫 회차에 한 곳의 계정들을 이 간격으로 차례로 받는다 (블루스카이 447곳 약 7분 — 평소 돌 때와 비슷한 빠르기)
SOCIAL_FIRST_GRPS = ("figures", "alert", "osint", "monitor", "finance", "corp")  # 첫 회차에 먼저 받는 묶음 (소셜 화면에 기본으로 보이는 것들)
SOCIAL_SEND_GAP = dict(SOCIAL_FIRST_GAP)  # 초: 한 곳에 요청을 보내는 최소 간격 — load_social 은 1분마다 돌아 차례가 온 계정이 한꺼번에 줄에 오르므로(블루스카이 약 60곳) 보낼 때도 띄운다 (소셜 창 지적)
SOCIAL_SEM, SOCIAL_SEM_LOCK, SOCIAL_NEXT_AT = {}, threading.Lock(), {}
# 429 가 오면 (10-28 사용자 승인 권고안): 그 사이트 전체를 SOCIAL_429_PAUSE 초 멈추고(10분 안에 거듭되면 두 배씩, SOCIAL_429_PAUSE_MAX 까지 · Retry-After 가 더 길면 그만큼)
# 보내는 간격을 1.5배로 넓힌다(기본 간격의 SOCIAL_GAP_MAX_X 배까지). 받기가 잘 될 때마다 간격을 SOCIAL_GAP_EASE 배씩 기본 간격까지 되돌린다(블루스카이 4초→1초 약 140번).
SOCIAL_429_PAUSE, SOCIAL_429_PAUSE_MAX, SOCIAL_GAP_MAX_X, SOCIAL_GAP_EASE = 60, 900, 4, 0.99
SOCIAL_PAUSE, SOCIAL_GAP_NOW, SOCIAL_429 = {}, {}, {}  # 사이트 -> 멈춤이 끝나는 시각 · 지금 간격 · (10분 안에 거듭 막힌 횟수, 마지막 시각)
# 사이트 키는 목록 주소의 호스트다 — 블루스카이는 'bsky.app'(counts.throttle 에도 그렇게 보임)이지만 실제 요청은 public.api.bsky.app 로 간다(BSKY_API). 줄 세우기·간격·멈춤 모두 같은 키라 서로 맞는다


def _social_host(url):
    return (urlparse(url).hostname or "").lower()


def _host_val(table, host, default):
    return next((v for h, v in table.items() if host == h or host.endswith("." + h)), default)


def _social_throttle(url, retry_after=None):
    """429 를 받은 사이트를 멈춘다. 멈춤이 끝나는 시각을 돌려준다(그 계정은 그때 다시 차례)."""
    host, now = _social_host(url), time.time()
    with SOCIAL_SEM_LOCK:
        if SOCIAL_PAUSE.get(host, 0.0) > now: return SOCIAL_PAUSE[host]  # 이미 멈춘 중 — 같이 나갔던 요청들의 429 는 한 번으로 친다
        n, last = SOCIAL_429.get(host, (0, 0.0))
        n = n + 1 if now - last < 600 else 1
        SOCIAL_429[host] = (n, now)
        pause = min(SOCIAL_429_PAUSE * 2 ** (n - 1), SOCIAL_429_PAUSE_MAX)
        try: pause = max(pause, min(float(retry_after), 3600.0))
        except (TypeError, ValueError): pass
        SOCIAL_PAUSE[host] = now + pause
        SOCIAL_NEXT_AT[host] = max(SOCIAL_NEXT_AT.get(host, 0.0), now + pause)
        base = _host_val(SOCIAL_SEND_GAP, host, 0)
        if base: SOCIAL_GAP_NOW[host] = min(max(SOCIAL_GAP_NOW.get(host, base), base) * 1.5, base * SOCIAL_GAP_MAX_X)
        print(f"[market] 소셜 {host} 429 — {int(pause)}초 멈춤(10분 안 {n}번째), 간격 {SOCIAL_GAP_NOW.get(host, base):.1f}초", flush=True)
        return SOCIAL_PAUSE[host]


def _fetch_social_paced(feed):
    host = _social_host(feed[1])
    base = _host_val(SOCIAL_SEND_GAP, host, 0)
    state = SOCIAL_STATE[feed[1]]
    with SOCIAL_SEM_LOCK:
        sem = SOCIAL_SEM.setdefault(host, threading.Semaphore(_host_val(SOCIAL_HOST_PAR, host, 2)))
        if SOCIAL_PAUSE.get(host, 0.0) > time.time():  # 429 로 사이트가 멈춘 중: 일꾼을 붙잡고 기다리지 않고 멈춤이 끝나면 다시 차례
            state["next"] = SOCIAL_PAUSE[host]
            return
        gap = max(base, SOCIAL_GAP_NOW.get(host, 0.0))
        at = max(time.time(), SOCIAL_NEXT_AT.get(host, 0.0)) if gap else 0.0  # 이 요청을 보낼 시각을 잡아 두고 다음 자리는 간격만큼 뒤로
        if gap: SOCIAL_NEXT_AT[host] = at + gap
    if at: time.sleep(max(0.0, at - time.time()))
    if SOCIAL_PAUSE.get(host, 0.0) > time.time():  # 기다리는 사이 멈춤이 걸렸으면 보내지 않는다
        state["next"] = SOCIAL_PAUSE[host]
        return
    with sem: _fetch_social(feed)
    if base and not state.get("error"):
        with SOCIAL_SEM_LOCK:
            g = SOCIAL_GAP_NOW.get(host, 0.0)
            if g > base: SOCIAL_GAP_NOW[host] = max(base, g * SOCIAL_GAP_EASE)


def load_social():
    now, due = time.time(), []
    cold = not any(s["items"] for s in SOCIAL_STATE.values())
    # 재시작하면 모든 계정을 바로 받기 시작한다 (10-28 사용자 "재시작때마다 소셜 바로받게끔 바꿔" — 전엔 주요 인물만 바로, 나머지는 20분 안에서 흩어 받아 트루스소셜만 보였다).
    # 다만 한 사이트에 한꺼번에 몰면 막히므로(09:43 재빌드: 블루스카이 447곳을 4개씩 → 오류 계정 151) 처음 받는 계정은 사이트마다 SOCIAL_FIRST_GAP 간격으로 차례를 정한다
    # — 화면에 기본으로 보이는 묶음(SOCIAL_FIRST_GRPS) 먼저. 동시 요청 수도 사이트마다 묶고(_fetch_social_paced), 막히면(401·403·429) _fetch_social 이 그 계정만 30분 쉰다
    turn = {}
    for feed in sorted((f for f in FEEDS_SOCIAL if f[1] not in SOCIAL_STATE), key=lambda f: f[3] not in SOCIAL_FIRST_GRPS):
        host = (urlparse(feed[1]).hostname or "").lower()
        gap = next((g for h, g in SOCIAL_FIRST_GAP.items() if host == h or host.endswith("." + h)), 0)
        k = turn.get(host, 0); turn[host] = k + 1
        SOCIAL_STATE[feed[1]] = {"items": [], "next": now + k * gap, "cond": {}, "error": None}
    for feed in FEEDS_SOCIAL:
        state = SOCIAL_STATE[feed[1]]
        if state["next"] <= now:
            state["next"] = now + 600  # 받는 중에 다시 걸리지 않게 (10-28 60→600초: 재시작 때 블루스카이 447곳을 4개씩 받으면 1분이 넘어, 다음 회차가 아직 차례를 기다리는 계정을 또 올려 두 번 받았다 — 소셜 창 지적. 받고 나면 _fetch_social 이 next 를 다시 정한다)
            due.append(feed)
    # 줄 세우기: 보낼 시각(사이트마다 k번째 × 간격) 순으로 넣어, 간격을 기다리는 블루스카이 일꾼들 뒤에 트루스소셜·블로그가 오래 묶이지 않게
    # (30분 쉰 계정 151곳이 한꺼번에 풀리면 블루스카이만 2분 넘게 줄을 선다)
    turn, keyed = {}, []
    for feed in due:
        host = (urlparse(feed[1]).hostname or "").lower()
        gap = next((g for h, g in SOCIAL_SEND_GAP.items() if host == h or host.endswith("." + h)), 0)
        k = turn.get(host, 0); turn[host] = k + 1
        keyed.append((k * gap, len(keyed), feed))
    due = [f for _, _, f in sorted(keyed)]
    wait([SOCIAL_POOL.submit(_fetch_social_paced, feed) for feed in due], timeout=30 if cold else 10)  # 처음 한 번은 30초까지 기다려 첫 화면부터 채운다
    seen, items = set(), []
    for it in sorted((i for s in list(SOCIAL_STATE.values()) for i in s["items"]), key=lambda i: -i["ts"]):
        if it["id"] in seen: continue
        seen.add(it["id"])
        items.append(it)
    return items

# ---------------------------------------------------------------- 엔드포인트

QUOTES = Cache("시세", load_quotes, quote_ttl)
SERIES = {"1d": Cache("일봉", load_daily, 900), "1wk": Cache("주봉", load_weekly, 3600)}
SECTOR = Cache("섹터", load_sectors, 30)
CONSTITUENTS = Cache("구성종목", load_constituents, 86400)
MAP = Cache("시장지도", load_map, map_ttl)
TAPE = Cache("체결예비", load_tape, lambda: 4 if TAPE_STATE["source"] == "google" else 15)  # Yahoo 조회는 요청 수가 많아 느리게
TAPE_KR = Cache("국내체결기준", load_tape_kr, 30)  # 국내 테이프의 전일 종가·오늘 장 열림 (네이버 한 번에 40종목, 30초)
INDICATOR =Cache("경제지표", load_indicators, 3600, keep="fred_indicators.json")  # FRED 넷은 마지막 값을 디스크에 (재시작·FRED 장애 때 그 값으로)
FOMC_DATES = Cache("FOMC일정", load_fomc_dates, 7 * 86400)
FOMC = Cache("금리전망", load_fomc, 600)
GAUGES = Cache("계량기", load_gauges, lambda: 300 if map_ttl() == 120 else 1800)
CURVE = Cache("금리곡선", load_curve, 3600, keep="fred_curve.json")
LIQUIDITY = Cache("유동성", load_liquidity, 6 * 3600, keep="fred_liquidity.json")
RECESSION = Cache("침체신호", load_recession, 6 * 3600, keep="fred_recession.json")
FEARGREED = Cache("공포탐욕", load_feargreed, 1800)
ASSETS = Cache("자산군", load_assets, lambda: 300 if map_ttl() == 120 else 1800)
NAMES = Cache("한글종목명", load_names, 86400)
CALENDAR = Cache("경제일정", load_calendar, 3600)
NEWS = Cache("뉴스", load_news, 30)
SOCIAL = Cache("소셜", load_social, 60)  # 뉴스 탭 '소셜·OSINT' (10-27)
threading.Thread(target=SOCIAL.get, daemon=True).start()  # 첫 화면 요청이 계정을 다 받을 때까지 기다리지 않게 미리

# 한국어 종목명, 뉴스(피드 100개), 달력(날짜별 조회)은 첫 수집이 오래 걸린다. 서버가 뜰 때 한 번 미리 받기 시작한다
threading.Thread(target=lambda: (NAMES.get(), calendar_data(), NEWS.get()), daemon=True).start()


@router.get("/quotes")
def get_quotes(tf: str = "5m"):
    quotes = QUOTES.get() or {}
    series = (SERIES[tf].get() or {}) if tf in SERIES else None
    groups = []
    for title, items in MARKETS:
        rows = []
        for sym, name, kind in items:
            q = quotes.get(sym)
            if not q or q["price"] is None: continue
            spark = q["spark"] if series is None else series.get(sym, [])
            rows.append({"sym": sym, "name": name, "kind": kind, "price": q["price"], "prev": q["prev"], "spark": spark})
        groups.append({"title": title, "rows": rows})
    return {"ts": QUOTES.ts, "groups": groups}


@router.get("/sectors")
def get_sectors():
    return {"ts": SECTOR.ts, "rows": SECTOR.get() or []}


@router.get("/map")
def get_map():
    return {"ts": MAP.ts, "rows": with_korean(MAP.get() or [])}


@router.get("/tape")
def get_tape(mkt: str = ""):
    if mkt == "kr": return dict(TAPE_KR.get() or {"source": None, "rows": [], "open_today": None, "ts": None}, stale=TAPE_KR.stale())  # 국내 체결 테이프의 기준값 (10-28). 화면은 open_today·rows 만 쓴다 — ts(셈한 시각)·stale(마지막 받기가 실패했으면 {error, saved: 옛 값을 받은 시각 — 한 번도 못 받았으면 None}, 아니면 None)은 더한 칸
    return TAPE.get() or {"source": None, "rows": []}


@router.get("/earnings")
def get_earnings():
    data, today = calendar_data(), datetime.now(timezone.utc).date().isoformat()
    rows = [e for e in data["earnings"] if e["cap"] >= EARNINGS_MIN_CAP and e["date"] >= today]
    return {"rows": sorted(rows, key=lambda r: (r["date"], -r["cap"])), "loading": data["loading"]}


@router.get("/macro")
def get_macro():
    # 소스가 여럿이라 차례로 받으면 첫 로딩이 30초 가까이 걸린다. 한꺼번에 받는다
    parts = [INDICATOR, FOMC, GAUGES, MAP, CURVE, LIQUIDITY, RECESSION, FEARGREED, ASSETS, SECTOR]
    with ThreadPoolExecutor(max_workers=len(parts)) as pool:
        indicators, fomc, gauges, stocks, curve, liquidity, recession, feargreed, assets, sectors = pool.map(lambda cache: cache.get(), parts)
    breadth = None
    if stocks:
        d1 = [s["d1"] for s in stocks if s["d1"] is not None]
        d20 = [s["d20"] for s in stocks if s["d20"] is not None]
        breadth = {"adv": sum(v > 0 for v in d1), "dec": sum(v < 0 for v in d1), "total": len(d1),
                   "above20": round(sum(v > 0 for v in d20) / max(len(d20), 1) * 100, 1)}
    score = {period: _diagnose(fomc, gauges, breadth, indicators, period) for period in ("d1", "d20")}
    record_score(score, gauges, breadth, fomc, indicators)
    return {"indicators": indicators, "fomc": fomc, "gauges": gauges, "breadth": breadth, "score": score,
            "curve": curve, "liquidity": liquidity, "recession": recession, "feargreed": feargreed,
            "assets": (assets or {}).get("assets"), "vol": (assets or {}).get("vol"), "sectors": sectors, "history": score_history(),
            # 새로 받지 못하는 칸: {칸: {error, saved}} — 화면이 '○○ 중 · ○월 ○일 ○시에 받아 둔 값'(값이 있으면) 또는 까닭(값이 없으면)을 띄운다
            "stale": {k: s for k, c in (("indicators", INDICATOR), ("curve", CURVE), ("liquidity", LIQUIDITY), ("recession", RECESSION)) for s in [c.stale()] if s}}


def _record_daily():
    """화면을 보는 사람이 없는 날에도 진단 점수가 남게 한다. 미국 장이 끝난 뒤(UTC 21~22시대, 평일)에만 30분 간격으로 계산한다."""
    while True:
        time.sleep(1800)
        utc = datetime.now(timezone.utc)
        if utc.weekday() < 5 and utc.hour in (21, 22):
            try: get_macro()
            except Exception as e: print(f"[market] 진단 점수 자동 기록 실패: {e}")


threading.Thread(target=_record_daily, daemon=True).start()


# ---- 상시 번역 (2026-10-05 사용자 요청): 화면을 보는 사람이 없어도 뉴스를 받아 영어 제목을 번역해 둔다
# data/settings.json의 translate_always가 true일 때만 돈다. 값을 매번 다시 읽으므로 false로 바꾸면 재시작 없이 1분 안에 멈추고,
# 그러면 예전처럼 화면이 뉴스를 받을 때만 번역한다 (되돌리는 방법).
# 번역 호출 수를 줄이려고 새 제목은 모아서 보낸다: 20건이 모이거나, 가장 오래 기다린 제목이 5분을 넘겼을 때
TR_ALWAYS = {"on": False, "last": 0.0, "sent": 0, "waiting": 0}
TR_ALWAYS_EVERY, TR_ALWAYS_MIN, TR_ALWAYS_WAIT = 15, 20, 300  # 10-28 60→15초: 한 회차가 끝나면 곧바로 다음 회차 (밀린 것이 있으면 1분씩 놀지 않게)


def _always_tick(seen, now):
    """한 번 돌 때 할 일. seen: 아직 번역 안 된 제목 -> 처음 본 시각.
    10-28 사용자 "상시번역으로 하도록해": 뉴스 하루치 전부(시장 탭·뉴스 탭·속보 — 예전엔 최신 3,000건만이라 붐빌 때 밀려난 기사가 번역되지 않았다) + 소셜·OSINT 전부(예전엔 화면에 띄운 것만). 새것부터"""
    conf = settings()
    TR_ALWAYS["on"] = bool(conf.get("translate_always"))
    if not TR_ALWAYS["on"]:
        seen.clear()
        return
    cache = _tr_cache()
    news = NEWS.get() or []  # 뉴스를 새로 받게 한다 (하루치는 NEWS_ALL 에 쌓인다)
    soc = globals().get("SOCIAL")
    posts = (soc.get() if soc else None) or []  # 소셜도 화면을 안 열어도 받는다 (계정마다 받을 차례가 따로라 화면을 열어 둔 것과 같은 부담)
    giveup = TR.get("giveup", {})
    # 차례 (10-28 사용자 "소셜쪽에 번역속도가 못따라잡는거같다"): ① 소셜 글 + 화면 목록 뉴스(시장 탭·뉴스 탭 최신 3,000건·속보)를 새것부터 → ② 하루치의 나머지 뉴스를 새것부터
    first = sorted(list(posts) + list(news), key=lambda i: -(i.get("ts") or 0))
    pool = first + list(NEWS_ALL["items"] or [])
    no = TR.get("claude_no", {}) if _haiku_only(conf) else {}
    missing = list(dict.fromkeys(i["title"] for i in pool if i.get("lang") != "ko" and i["title"] not in cache
                                 and giveup.get(i["title"], 0) <= now and no.get(i["title"], 0) <= now - TR_CLAUDE_NO_SEC))
    miss = set(missing)
    for title in [t for t in seen if t not in miss]: del seen[title]
    for title in missing: seen.setdefault(title, now)
    TR_ALWAYS["last"], TR_ALWAYS["waiting"] = now, len(missing)
    if missing and not TR["busy"] and (len(missing) >= TR_ALWAYS_MIN or now - min(seen.values()) >= TR_ALWAYS_WAIT):
        translations_for(missing)
        TR_ALWAYS["sent"] += 1


def _translate_always():
    seen = {}
    while True:
        time.sleep(TR_ALWAYS_EVERY)
        try: _always_tick(seen, time.time())
        except Exception as e: print(f"[market] 상시 번역 실패: {type(e).__name__}")


threading.Thread(target=_translate_always, daemon=True).start()


@router.get("/feargreed")
def get_feargreed():
    return FEARGREED.get() or {"stock": None, "crypto": None}


@router.get("/calendar")
def get_calendar():
    return {"events": CALENDAR.get() or []}


@router.get("/calmonth")
def get_calmonth():
    return calendar_data()


@router.get("/news")
def get_news(scope: str = "market", q: str = "", limit: int = 0):
    """scope=market(기본): 시장 탭용. scope=all: '뉴스' 탭용, 연예·스포츠와 국내 일반 기사까지 주제와 관계없이 전부.
    q: 제목(번역 포함)·매체 이름에서 찾을 낱말, |로 여러 개, 대소문자 무시 (화면의 낱말 감시가 1분마다 부른다 — 걸린 것만 주므로 가볍다).
    limit: 돌려줄 최대 건수. scope=all에서 3,000을 넘기면 서버가 모아 둔 하루치 전부에서 준다 (최대 15,000)"""
    items = NEWS.get() or []
    if scope != "all": items = [i for i in items if i["id"] in NEWS_SCOPE["core"]]
    elif q or limit > 3000: items = NEWS_ALL["items"] or items
    words = [w.strip().lower() for w in q.split("|") if len(w.strip()) >= 2][:30]
    if words:
        ko = _tr_cache()  # 번역된 제목에서도 찾는다 (번역 파일을 읽어 둔 사전)
        hit = lambda i: any(w in f"{i['title']} {ko.get(i['title'], '') if i['lang'] != 'ko' else ''} {i['src']}".lower() for w in words)
        items = [i for i in items if hit(i)]
    if limit > 0: items = items[:min(limit, 15000)]
    conf = settings()
    if not _tr_configured(conf): return {"ts": NEWS.ts, "items": items, "translating": False}
    done = translations_for([i["title"] for i in items if i["lang"] != "ko"])
    working = TR["busy"] or bool(_tr_ready(conf))  # 번역이 돌고 있거나 바로 돌 수 있는 상태
    missing = {i["title"] for i in items if i["lang"] != "ko" and i["title"] not in done}
    for title in [t for t in TR_FIRST if t not in missing]: del TR_FIRST[title]
    # 새로 들어온 영어 제목은 잠깐 붙잡았다가 번역된 채로 내보낸다 (영어로 떴다가 바뀌지 않게).
    # 밀린 게 많거나(서버를 막 켰을 때) 번역이 멈춰 있으면 붙잡지 않고 영어로 먼저 보여준다
    hold, now, out = working and len(missing) <= TR_BATCH, time.time(), []
    for i in items:
        title = i["title"]
        if i["lang"] == "ko": out.append(i)
        elif title in done: out.append({**i, "ko": done[title]})
        elif hold and now - TR_FIRST.setdefault(title, now) < TR_HOLD: continue
        else:
            TR_FIRST[title] = 0  # 한 번 영어로 내보낸 제목은 다시 붙잡지 않는다 (목록에서 사라졌다 나타나지 않게)
            out.append(i)
    return {"ts": NEWS.ts, "items": out, "translating": working and bool(missing)}


@router.get("/news/social")
def get_social(grp: str = "", plat: str = "", q: str = "", limit: int = 1000, tr: int = 150):
    """뉴스 탭 '소셜·OSINT'(10-27): 소셜 계정 글만(최근 48시간). 계정이 수천 곳이라 서버에서 거른다 —
    grp: 묶음(쉼표로 여러 개, 비면 전부) · plat: bsky·truth·rss(비면 전부) · q: 낱말(글·번역·계정 이름, |로 여러 개) · limit: 최신 몇 건(최대 1,000).
    tr: 번역할 글 수 — 화면에 띄워진 위쪽 글만 번역한다(사용자 "화면에 띄워지는건들만 하도록해"). 화면이 내려 볼수록 늘려서 다시 묻는다.
    counts: 계정 수·글 있는 계정·오류 계정·전체 글·조건에 맞는 글·묶음별·출처별 글 수"""
    items = SOCIAL.get() or []
    grps = {g for g in grp.split(",") if g}
    words = [w.strip().lower() for w in q.split("|") if len(w.strip()) >= 2][:10]
    ko = _tr_cache() if words else {}

    def keep(i):
        if grps and i["grp"] not in grps: return False
        if plat and i.get("plat") != plat: return False
        return not words or any(w in (i["title"] + " " + ko.get(i["title"], "") + " " + i["src"]).lower() for w in words)

    matched = [i for i in items if keep(i)]
    picked = matched[:max(1, min(limit, 1000))]
    by_grp, by_plat = {}, {}
    for i in items:
        by_grp[i["grp"]] = by_grp.get(i["grp"], 0) + 1
        by_plat[i.get("plat", "")] = by_plat.get(i.get("plat", ""), 0) + 1
    states = [SOCIAL_STATE.get(f[1], {}) for f in FEEDS_SOCIAL]
    kinds = {}  # 오류 종류별 계정 수 (10-28: 오류 수만 보여 원인을 짐작해야 했다) — 'HTTP 429 (30분 쉬는 중)'·'ReadTimeout' 처럼 앞부분만, 플랫폼별로
    for f, s in zip(FEEDS_SOCIAL, states):
        if s.get("error"): k = f"{social_plat(f[1])} {s['error'].split(':')[0][:40]}"; kinds[k] = kinds.get(k, 0) + 1
    counts = {"accounts": len(FEEDS_SOCIAL), "with_posts": sum(1 for s in states if s.get("items")), "errors": sum(1 for s in states if s.get("error")),
              "error_kinds": kinds, "total": len(items), "matched": len(matched), "by_grp": by_grp, "by_plat": by_plat,
              "throttle": {h: {"gap": round(max(_host_val(SOCIAL_SEND_GAP, h, 0), SOCIAL_GAP_NOW.get(h, 0.0)), 2), "paused_sec": int(max(0.0, SOCIAL_PAUSE.get(h, 0.0) - time.time())),
                               "429_in_10min": SOCIAL_429.get(h, (0, 0.0))[0] if time.time() - SOCIAL_429.get(h, (0, 0.0))[1] < 600 else 0}
                           for h in sorted(set(SOCIAL_GAP_NOW) | set(SOCIAL_PAUSE))}}  # 10-28: 429 로 멈춘 사이트·지금 간격
    conf = settings()
    if not _tr_configured(conf): return {"ts": SOCIAL.ts, "items": picked, "counts": counts, "translating": False}
    shown = picked[:max(0, min(tr, len(picked)))]  # 화면에 띄워진 만큼만 번역 (그 아래는 이미 번역돼 있으면 붙이고, 아니면 원문)
    done = translations_for([i["title"] for i in shown if i["lang"] != "ko"])
    missing = any(i["lang"] != "ko" and i["title"] not in done for i in shown)
    out = [dict(i, ko=done[i["title"]]) if i["lang"] != "ko" and i["title"] in done else i for i in picked]
    return {"ts": SOCIAL.ts, "items": out, "counts": counts, "translating": (TR["busy"] or bool(_tr_ready(conf))) and missing}


def _untranslated():
    cache = _tr_cache()
    return [t for t in dict.fromkeys(i["title"] for i in (NEWS.get() or []) if i["lang"] != "ko") if t not in cache]


@router.post("/translate")
def request_translation():
    """자동 번역이 안 된 제목만 골라 지금 다시 번역한다. 쉬고 있던 엔진·모델도 깨워서 시도한다 (화면의 번역 버튼)."""
    conf = settings()
    if not _tr_configured(conf):
        return {"ok": False, "message": "번역 엔진이 설정되지 않았습니다 (암호화 볼트)"}
    todo = _untranslated()
    if todo and not TR["busy"]:
        TR["busy"] = True
        TR["skip"].clear(); TR["model_skip"].clear()
        threading.Thread(target=_translate_pending, args=(todo, len(todo)), daemon=True).start()
    return {"ok": True, "busy": TR["busy"], "pending": len(todo)}


@router.get("/translate")
def translation_progress():
    return {"busy": TR["busy"], "pending": len(_untranslated()), "errors": dict(TR["errors"]), "engine": TR["engine"]}


@router.get("/status")
def get_status():
    """소스별 마지막 갱신 시각과 오류. NAS에서 외부 접속이 되는지 확인할 때 쓴다."""
    now = time.time()
    caches = [QUOTES, *SERIES.values(), SECTOR, CONSTITUENTS, MAP, TAPE, TAPE_KR, INDICATOR, FOMC_DATES, FOMC, GAUGES, CURVE, LIQUIDITY, RECESSION, FEARGREED, ASSETS, NAMES, CALENDAR, NEWS]
    conf = settings()
    engines = [name + (" (쉬는 중)" if TR["skip"].get(name, 0) > now else "") for name in _tr_configured(conf)]
    status ={c.name: {"age_sec": round(now - c.ts) if c.ts else None, "ttl_sec": c.ttl(), "error": c.error, **({"saved_age_sec": round(now - c.saved)} if c.saved else {})} for c in caches}
    status["달력"] = {"age_sec": round(now - CAL["ts"]) if CAL["ts"] else None, "loading": CAL["busy"],
                    "days": {kind: len(CAL[kind]) for kind in ("econ", "earn", "div")}, "splits": len(CAL["splits"]), "massive": _extra_status(now)}
    status["번역"] = {"engines": engines or "번역 꺼짐 (선택한 모드에서 사용할 엔진 키 없음)", "last_engine": TR["engine"],
                    "calls": {name: {"calls": v["calls"], "titles": v["titles"], "last_ok_sec": round(now - v["last_ok"]), "counting_for_min": round((now - v["since"]) / 60)} for name, v in TR.get("stats", {}).items()}, "gemini_model": next(iter(TR["model"].values()), None), "cached": len(_tr_cache()), "error": dict(TR["errors"]) or None}
    status["번역"].update({"busy": TR["busy"], "gave_up_1h": sum(1 for until in TR.get("giveup", {}).values() if until > now),  # 엔진을 다 거쳐도 안 돼 한 시간 쉬는 제목 (10-28)
                          "gemini_numbers_off": TR.get("gemini_num_off", 0), "cache_max": TR_CACHE_MAX, "full_save_age_min": round((now - TR.get("saved_at", now)) / 60)})
    if claude_tr:
        status["번역"]["claude"] = claude_tr.status(conf)  # Claude 엔진 이달 사용량·어림 비용 (claude_tr.py, 10-27)
        status["번역"]["claude"]["skip_48h"] = sum(1 for at in list(TR.get("claude_no", {}).values()) if at > now - TR_CLAUDE_NO_SEC)  # Claude 가 못 해 48시간 건너뛰는 제목 (12-03)
    status["상시번역"] = {"enabled": bool(conf.get("translate_always")), "last_run_sec": round(now - TR_ALWAYS["last"]) if TR_ALWAYS["last"] else None,
                      "waiting": TR_ALWAYS["waiting"], "batches_sent": TR_ALWAYS["sent"]}  # 켜고 끄기: data/settings.json의 translate_always
    status["점수기록"] = {"file": SCORE_FILE, "rows": len(score_history())}
    backup = globals().get("news_backup")
    status["뉴스백업"] = {k: (round(v, 1) if isinstance(v, float) else v) for k, v in backup.STATE.items()} if backup else "게시본에서 원문 수집 중지"  # 국내 뉴스 백업 (news_backup.py). today 뒤의 수는 오늘 치
    status["실시간시세"] = {"last_request_sec": round(now - FH["seen"]) if FH["seen"] else None, "queued": FH["seq"],  # 여러 출처의 새 값을 모아 화면에 넘기는 줄 (/trades)
                       "finnhub": {"key_set": secret_vault.has_secret("finnhub_key"), "state": FH["state"], "received": FH["count"], "dropped": FH.get("dropped", 0), "connected": bool(FH["thread"]), "symbols": len(_fh_wanted()),
                                   "codes": dict(sorted(FH_CODES.items(), key=lambda kv: -kv[1])[:12])},  # codes: 체결 조건 번호별로 받은 수
                       "google": {k: POLL["google"][k] for k in ("state", "count", "polls", "fails")}, "naver": {k: POLL["naver"][k] for k in ("state", "count", "polls", "fails")}}
    status["TipRanks"] = {"site_last_ok_sec": round(now - TR_SITE["ok"]) if TR_SITE["ok"] else None, "site_resting": TR_SITE["skip"] > now, "site_error": TR_SITE["error"],
                          "key_set": bool(tipranks_key()), "cached_symbols": len(TIPRANKS["cache"]), "usage": TIPRANKS["usage"], "error": TIPRANKS["error"]}
    status["SEC"] = {"contact_set": secret_vault.has_secret("sec_contact"), "last_ok_sec": round(now - SEC["ok"]) if SEC["ok"] else None,
                     "resting_min": max(0, round((SEC["skip"] - now) / 60)), "refused": SEC["fails"], "error": SEC["error"]}  # 공시 직접 조회. 연락처가 없거나 실패하면 나스닥 경유
    status["보안볼트"] = secret_vault.status()
    status["피드"] = {"total": len(FEEDS), "with_items": sum(1 for s in FEED_STATE.values() if s["items"]),
                    "filtered_out": sum(s.get("dropped", 0) for s in FEED_STATE.values()),  # 지금 피드에 있는 기사 중 아예 버린 수 (안내·홍보·외국어판)
                    "news_tab_only": sum(1 for i in NEWS.data or [] if i.get("wide")), "market_tab": len(NEWS_SCOPE["core"]),  # '뉴스' 탭에만 나가는 기사 수(연예·스포츠, 국내 일반), 시장 탭 기사 수
                    "failing": {url: s["error"] for url, s in FEED_STATE.items() if s["error"]}}
    return status


# ================================================================ 종목 상세 (종목 탭)
# 종목 하나의 시세·애널리스트·공매도·내부자·공시·뉴스·장중 거래량·옵션 체인. 화면이 종목을 열 때만 받고, 종목별로 잠깐씩 기억해 둔다.

RE_SYMBOL = re.compile(r"^[A-Z^][A-Z0-9.\-]{0,9}$")
RE_OCC = re.compile(r"^([A-Z]+)(\d{2})(\d{2})(\d{2})([CP])(\d{8})$")  # 옵션 종목 코드: 기초자산 + 만기(YYMMDD) + 콜/풋 + 행사가×1000
NASDAQ_API = "https://api.nasdaq.com/api"
YAHOO = {"session": None, "crumb": None, "lock": threading.Lock()}
STOCK_CACHE = {}  # (종류, 종목) -> Cache
FINRA_DAYS, FINRA_LOCK = {}, threading.Lock()  # 'YYYYMMDD' -> 그날 파일 내용 (없으면 None과 확인 시각)
STOCK_POOL = ThreadPoolExecutor(max_workers=12)
US_EXCHANGES = {"NMS", "NYQ", "NGM", "NCM", "ASE", "PCX", "BTS", "NAS", "NYS"}
live_ttl = lambda: 60 if map_ttl() == 120 else 900  # 장중에는 1분, 장이 닫혀 있으면 15분


def clean_symbol(sym):
    sym = (sym or "").strip().upper().replace("/", "-")
    if not RE_SYMBOL.match(sym): raise HTTPException(status_code=400, detail="종목 코드 형식이 아닙니다")
    return sym


def load_kr_basic(code):
    res = SESSION.get(f"https://m.stock.naver.com/api/stock/{code}/basic", timeout=6)
    res.raise_for_status()
    data = res.json()
    board = (data.get("stockExchangeType") or {}).get("code")
    if data.get("itemCode") != code or board not in ("KS", "KQ"):
        raise ValueError("코스피·코스닥 종목을 찾지 못했습니다")
    return data


def research_symbol(sym):
    sym = sym.strip().upper()
    if re.fullmatch(r"[0-9]{6}", sym) or RE_KR_TICKER.fullmatch(sym):
        code = sym[:6]
        data = stock_cached("국내 시세", code, load_kr_basic, 30)
        listed = code + "." + data["stockExchangeType"]["code"]
        if sym != code and sym != listed:
            raise HTTPException(status_code=404, detail="해당 거래소에서 종목을 찾지 못했습니다")
        return listed
    return clean_symbol(sym)


def stock_cached(kind, sym, loader, ttl):
    key = (kind, sym)
    cache = STOCK_CACHE.get(key)
    if cache is None:
        if len(STOCK_CACHE) >= 600:  # 오래 안 본 종목부터 버린다
            for old in sorted(STOCK_CACHE, key=lambda k: STOCK_CACHE[k].ts)[:200]: STOCK_CACHE.pop(old, None)
        cache = STOCK_CACHE[key] = Cache(f"{kind}:{sym}", lambda: loader(sym), ttl)
    data = cache.get()
    if data is None: raise HTTPException(status_code=502, detail=f"{sym} {kind} 자료를 받지 못했습니다")
    return data


def _num(text):
    """'$1,234.5', '12,345', '(1,200)' 같은 표기를 숫자로. 못 읽으면 None."""
    try: return float(re.sub(r"[,$%\s]", "", str(text)).replace("(", "-").replace(")", ""))
    except ValueError: return None


def _us_date(text):
    """'9/30/2026' -> '2026-09-30', 못 읽으면 '' (종목 상세용 — 달력의 배당·분할은 못 읽으면 ValueError 를 내는 _cal_us_date)"""
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", text or "")
    return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}" if m else ""


def _raw(block, key):
    v = (block or {}).get(key)
    return v.get("raw") if isinstance(v, dict) else v


def _yahoo_session(renew=False):
    """Yahoo 종목 요약은 쿠키와 인증값(crumb)이 있어야 열린다. 한 번 받아 두고 막히면 다시 받는다."""
    with YAHOO["lock"]:
        if renew or YAHOO["crumb"] is None:
            s = requests.Session()
            s.headers.update(HEADERS)
            s.get("https://fc.yahoo.com", timeout=10)  # 쿠키만 받으면 된다 (응답 자체는 404)
            crumb = s.get("https://query1.finance.yahoo.com/v1/test/getcrumb", timeout=10).text.strip()
            if not crumb or "<" in crumb or len(crumb) > 40: raise RuntimeError("Yahoo 인증값을 받지 못함")
            YAHOO.update(session=s, crumb=crumb)
        return YAHOO["session"], YAHOO["crumb"]


def yahoo_summary(sym, modules):
    for attempt in (0, 1):
        s, crumb = _yahoo_session(renew=attempt == 1)
        res = s.get(f"https://query1.finance.yahoo.com/v10/finance/quoteSummary/{quote(sym)}", params={"modules": modules, "crumb": crumb}, timeout=15)
        if res.status_code in (401, 403) and attempt == 0: continue  # 인증값이 만료됐으면 새로 받아 한 번 더
        if res.status_code == 404: raise RuntimeError("Yahoo에 없는 종목")
        res.raise_for_status()
        result = (res.json().get("quoteSummary") or {}).get("result")
        if not result: raise RuntimeError("Yahoo에 없는 종목")
        return result[0]


def nasdaq_api(path):
    res = SESSION.get(f"{NASDAQ_API}/{path}", headers={"Accept": "application/json, text/plain, */*"}, timeout=15)
    res.raise_for_status()
    return res.json().get("data")


nasdaq_symbol = lambda sym: sym.replace("-", ".")


def load_stock_summary(sym):
    kr = RE_KR_TICKER.fullmatch(sym)
    basic = {}
    if kr:
        basic = stock_cached("국내 시세", sym[:6], load_kr_basic, 30)
    try:
        d = yahoo_summary(sym, "price,summaryDetail,defaultKeyStatistics,financialData,assetProfile,calendarEvents,earnings")
    except (requests.RequestException, RuntimeError, ValueError):
        if not kr: raise
        d = {}  # 재무 자료가 없어도 국내 현재가는 표시한다
    price, detail, stats, fin, prof = (d.get(k) or {} for k in ("price", "summaryDetail", "defaultKeyStatistics", "financialData", "assetProfile"))
    chart = (d.get("earnings") or {}).get("financialsChart") or {}
    quarters, years = ([{"q": str(q.get("date")), "revenue": _raw(q, "revenue"), "earnings": _raw(q, "earnings")} for q in chart.get(key) or []] for key in ("quarterly", "yearly"))
    dates = ((d.get("calendarEvents") or {}).get("earnings") or {}).get("earningsDate") or []
    state = price.get("marketState") or ""
    ext = "pre" if state.startswith("PRE") else "post" if state.startswith("POST") or state == "CLOSED" else ""
    if kr:
        price = dict(price)
        px, diff = _num(basic.get("closePrice")), _num(basic.get("compareToPreviousClosePrice"))
        if px is not None:
            price.update(regularMarketPrice=px, regularMarketChange=diff,
                         regularMarketPreviousClose=px - diff if diff is not None else None,
                         regularMarketChangePercent=None)
            percent = _num(basic.get("fluctuationsRatio"))
            if percent is not None: price["regularMarketChangePercent"] = percent / 100
            state = {"OPEN": "REGULAR", "CLOSE": "CLOSED"}.get(basic.get("marketStatus"), state)
        if _raw(price, "regularMarketPrice") is None:
            raise ValueError("국내 시세를 받지 못했습니다")
        price.update(exchangeName=basic.get("stockExchangeName"), currency="KRW")
    return {
        "sym": sym, "name": price.get("longName") or price.get("shortName") or sym, "ko": basic.get("stockName") if kr else (NAMES.get() or {}).get(ticker_key(sym), ""),
        "exchange": price.get("exchangeName"), "type": price.get("quoteType"), "currency": price.get("currency"), "state": state,
        "sector": prof.get("sector"), "industry": prof.get("industry"),
        "price": _raw(price, "regularMarketPrice"), "prev": _raw(price, "regularMarketPreviousClose"), "change": _raw(price, "regularMarketChange"),
        "pct": (_raw(price, "regularMarketChangePercent") or 0) * 100,
        "extPrice": _raw(price, ext + "MarketPrice") if ext else None, "extPct": (_raw(price, ext + "MarketChangePercent") or 0) * 100 if ext else None, "extKind": ext,
        "dayLow": _raw(price, "regularMarketDayLow"), "dayHigh": _raw(price, "regularMarketDayHigh"), "lo52": _raw(detail, "fiftyTwoWeekLow"), "hi52": _raw(detail, "fiftyTwoWeekHigh"),
        "volume": _raw(price, "regularMarketVolume"), "avgVolume": _raw(detail, "averageVolume"), "marketCap": _raw(price, "marketCap"),
        "pe": _raw(detail, "trailingPE"), "forwardPe": _raw(detail, "forwardPE"), "eps": _raw(stats, "trailingEps"), "epsGrowth": _raw(fin, "earningsGrowth"),
        "revenue": _raw(fin, "totalRevenue"), "revenueGrowth": _raw(fin, "revenueGrowth"), "dividendYield": _raw(detail, "dividendYield"), "dividendRate": _raw(detail, "dividendRate"),
        "beta": _raw(detail, "beta"), "floatShares": _raw(stats, "floatShares"),
        "short": {"pctFloat": _raw(stats, "shortPercentOfFloat"), "shares": _raw(stats, "sharesShort"), "prior": _raw(stats, "sharesShortPriorMonth"),
                  "days": _raw(stats, "shortRatio"), "date": _raw(stats, "dateShortInterest")},
        "quarters": quarters, "years": years, "earningsDate": _raw({"d": dates[0]}, "d") if dates else None,
    }


def load_stock_analyst(sym):
    try: d = yahoo_summary(sym, "financialData,recommendationTrend,upgradeDowngradeHistory")
    except RuntimeError: d = {}  # ETF·지수처럼 애널리스트 자료가 없는 종목
    fin = d.get("financialData") or {}
    trend = ((d.get("recommendationTrend") or {}).get("trend") or [{}])[0]
    history = ((d.get("upgradeDowngradeHistory") or {}).get("history") or [])[:80]  # 화면은 증권사마다 최근 것 하나씩만 쓴다
    out = {
        "count": _raw(fin, "numberOfAnalystOpinions") or 0, "mean": _raw(fin, "targetMeanPrice"), "median": _raw(fin, "targetMedianPrice"),
        "low": _raw(fin, "targetLowPrice"), "high": _raw(fin, "targetHighPrice"), "rating": fin.get("recommendationKey"), "score": _raw(fin, "recommendationMean"),
        "buy": (trend.get("strongBuy") or 0) + (trend.get("buy") or 0), "hold": trend.get("hold") or 0, "sell": (trend.get("sell") or 0) + (trend.get("strongSell") or 0),
        "recent": [{"ts": h.get("epochGradeDate"), "firm": h.get("firm"), "action": h.get("action"), "to": h.get("toGrade"), "from": h.get("fromGrade"),
                    "pt": h.get("currentPriceTarget") or None, "ptPrior": h.get("priorPriceTarget") or None} for h in history],
        "basis": "all", "source": "yahoo",  # 위 합의치는 Yahoo의 것: 오래된 의견까지 포함한 전체 애널리스트 기준
    }
    if RE_KR_TICKER.fullmatch(sym): return out
    whole = {"count": out["count"], "mean": out["mean"]} if out["count"] and out["mean"] else None
    # 게시용에서 웹 자동 수집 중지
    # # 1순위: TipRanks 종목 화면의 자료 (최근 3개월 합의치 + 애널리스트별 최근 의견)
    # try:
    #     out.update(load_tipranks_site(sym), all=whole)
    #     return out
    # except LookupError: pass
    # except Exception as e:
    #     TR_SITE["error"] = f"{type(e).__name__}: {e}"[:160]
    # 2순위: 합의치만 나스닥의 것으로 (같은 3개월 기준 수치). 증권사별 목록은 Yahoo 것 그대로. 이것도 없으면 위의 Yahoo 값 그대로
    try:
        nq = nasdaq_api(f"analyst/{nasdaq_symbol(sym)}/targetprice") or {}
        c = nq.get("consensusOverview") or {}
        buy, hold, sell = (int(c.get(k) or 0) for k in ("buy", "hold", "sell"))
        if c.get("priceTarget") and buy + hold + sell:
            score = (buy + hold * 3 + sell * 5) / (buy + hold + sell)  # 1(매수)~5(매도)
            out.update(all=whole, source="nasdaq", count=buy + hold + sell, mean=c["priceTarget"], median=None, low=c.get("lowPriceTarget"), high=c.get("highPriceTarget"), buy=buy, hold=hold, sell=sell,
                       score=round(score, 2), rating="strong_buy" if score <= 1.5 else "buy" if score <= 2.5 else "hold" if score <= 3.5 else "underperform" if score <= 4.5 else "sell", basis="3m",
                       trend=[{"ts": h.get("x"), "mean": h.get("y"), "buy": (h.get("z") or {}).get("buy"), "hold": (h.get("z") or {}).get("hold"), "sell": (h.get("z") or {}).get("sell")}
                              for h in nq.get("historicalConsensus") or [] if h.get("y")])
    except Exception as e:
        print(f"[market] 나스닥 목표가 합의치 조회 실패 ({sym}): {type(e).__name__}")
    return out


def load_stock_insider(sym):
    d = nasdaq_api(f"company/{nasdaq_symbol(sym)}/insider-trades?limit=40&type=ALL&sortColumn=lastDate&sortOrder=DESC") or {}
    rows = []
    for r in ((d.get("transactionTable") or {}).get("table") or {}).get("rows") or []:
        kind, shares, price = r.get("transactionType") or "", _num(r.get("sharesTraded")), _num(r.get("lastPrice"))
        side = "buy" if "Buy" in kind else "sell" if "Sell" in kind else "acquire" if "Acquisition" in kind else "dispose" if "Disposition" in kind else "other"
        rows.append({"name": (r.get("insider") or "").title(), "role": r.get("relation"), "date": _us_date(r.get("lastDate")), "kind": kind, "side": side,
                     "shares": shares, "price": price, "value": shares * price if shares and price else None, "held": _num(r.get("sharesHeld"))})
    counts = {}
    for r in (d.get("numberOfTrades") or {}).get("rows") or []:
        label = r.get("insiderTrade") or ""
        key = "buys" if "Buys" in label else "sells" if "Sells" in label else None
        if key: counts[key] = {"m3": _num(r.get("months3")), "m12": _num(r.get("months12"))}
    return {"rows": rows, "counts": counts}


# ---- TipRanks 공식 MCP (mcp.tipranks.com): 애널리스트별 의견 목록
# data/settings.json의 tipranks_api_key가 있어야 켜진다. 무료 등급은 한 달 50회라서 자동으로 부르지 않는다:
# 화면에서 버튼을 눌렀을 때만 종목당 1회 부르고, 받은 결과는 하루 동안 메모리에만 둔다 (약관이 허용하는 것은 운영에 필요한 일시 보관까지).
# 약관: 자기 앱에서 쓰는 것은 되지만 남에게 다시 배포하면 안 되고, 화면에 'Data by TipRanks'를 밝혀야 한다
TIPRANKS_URL = "https://mcp.tipranks.com/mcp/"
TIPRANKS = {"cache": {}, "usage": None, "usage_ts": 0.0, "error": None, "lock": threading.Lock()}
TIPRANKS_TTL = 24 * 3600


def tipranks_tool(name, args, key):
    """MCP 도구 한 번 호출. get_my_usage와 연결 절차 말고는 전부 월 한도에서 1회씩 빠진다"""
    res = requests.post(TIPRANKS_URL, timeout=30, headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "Authorization": f"Bearer {key}"},
                        json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args}})
    if res.status_code == 429: raise RuntimeError("TipRanks 호출 한도를 다 썼습니다")
    if res.status_code in (401, 403): raise RuntimeError("TipRanks 열쇠가 받아들여지지 않았습니다")
    res.raise_for_status()
    text = res.content.decode("utf-8", "replace")
    if "event-stream" in res.headers.get("content-type", ""):  # 응답이 이벤트 줄(data: {...})로 온다. 요청 번호가 맞는 것을 고른다
        lines = [line[5:].strip() for line in text.splitlines() if line.startswith("data:")]
        text = next((line for line in lines if '"id":1' in line.replace(" ", "")), lines[-1] if lines else "")
    msg = json.loads(text)
    if msg.get("error"): raise RuntimeError(str(msg["error"].get("message") or msg["error"])[:200])
    result = msg.get("result") or {}
    data = result.get("structuredContent")
    if data is None:
        body = "".join(c.get("text", "") for c in result.get("content") or [] if c.get("type") == "text")
        try: data = json.loads(body)
        except ValueError: data = body
    if result.get("isError"): raise RuntimeError(str(data)[:200])
    return data["result"] if isinstance(data, dict) and list(data) == ["result"] else data  # 목록은 {"result": [...]}로 싸여 온다


def tipranks_key(): return secret_vault.get_secret("tipranks_api_key")


# ---- TipRanks 종목 화면의 자료 파일 (열쇠 없이). 목표가 합의치와 애널리스트별 최근 의견의 1순위 경로
# 사용자 결정으로 쓴다 (2026-10-05): TipRanks 사이트 약관은 자동 수집을 금지하지만, 개인용·비공개로만 쓴다는 전제로 사용자가 지시했다.
# 그래서 로그인이나 차단을 돌아가는 짓은 하지 않고, 종목당 3시간에 한 번만, 요청 사이에 간격을 두고 받는다. 거부되면 30분 쉬고 나스닥·Yahoo로 넘어간다
TR_SITE = {"lock": threading.Lock(), "last": 0.0, "skip": 0.0, "error": None, "ok": 0.0}
TR_SITE_GAP = 2.0
TR_SITE_ACTION = {"reiterated": "reit", "maintained": "main", "upgraded": "up", "downgraded": "down", "initiated": "init", "assigned": "init", "resumed": "init"}  # 화면의 RS_ACTION 표기로
TR_SITE_RATING = {"strongBuy": "strong_buy", "moderateBuy": "buy", "hold": "hold", "moderateSell": "underperform", "strongSell": "sell"}


def load_tipranks_site(sym):
    # 게시용에서 웹 자동 수집 중지
    # ticker = nasdaq_symbol(sym)
    # if TR_SITE["skip"] > time.time(): raise RuntimeError("TipRanks 접속을 잠시 쉬는 중")
    # with TR_SITE["lock"]:
    #     gap = TR_SITE["last"] + TR_SITE_GAP - time.time()
    #     if gap > 0: time.sleep(gap)
    #     try: res = SESSION.get(f"https://www.tipranks.com/stocks/{ticker.lower()}/stock-forecast/payload.json", timeout=15)
    #     finally: TR_SITE["last"] = time.time()
    # if res.status_code in (403, 429): TR_SITE["skip"] = time.time() + 1800
    # if res.status_code in (400, 404): raise LookupError("TipRanks에 없는 종목")  # ETF 등. 오류로 치지 않는다
    # res.raise_for_status()
    # models = res.json().get("models") or {}
    # stock = next((s for s in models.get("stocks") or [] if str(s.get("_id", "")).upper() == ticker), {})
    # con = (stock.get("analystRatings") or {}).get("all") or {}
    # mean = (con.get("priceTarget") or {}).get("value")
    # if not con.get("total") or not mean: raise RuntimeError("TipRanks 합의치 없음")  # ETF나 애널리스트가 안 다루는 종목
    # experts = {e.get("_id"): e for e in models.get("experts") or []}
    # rows = []
    # # TipRanks 화면에 나오는 순서 그대로 (최신순이고, 같은 날짜 안의 순서도 그쪽이 정해 준 대로). 그 순서표에 없는 것은 날짜순으로 뒤에 붙인다
    # extra = next((s for s in models.get("stocks_extra") or [] if str(s.get("_id", "")).upper() == ticker), {})
    # shown = {key: n for n, key in enumerate((extra.get("analysts") or {}).get("ratings") or [])}
    # ratings = sorted(models.get("ratings") or [], key=lambda r: r.get("date") or "", reverse=True)
    # for r in sorted(ratings, key=lambda r: shown.get(r.get("_id"), len(shown))):
    #     who = experts.get((r.get("expert") or {}).get("uid")) or {}
    #     if who.get("aiModel") or not who.get("firm"): continue  # AI 모델 이름으로 올라온 의견은 뺀다 (합의치에도 들어가지 않는다)
    #     try: ts = int(datetime.fromisoformat(r["date"].replace("Z", "+00:00")).timestamp())
    #     except (KeyError, ValueError, AttributeError): continue
    #     rank = (who.get("rank") or {}).get("rank")
    #     rows.append({"ts": ts, "firm": who["firm"], "name": who.get("name"), "stars": round(rank * 5, 1) if isinstance(rank, (int, float)) else None,
    #                  "action": TR_SITE_ACTION.get(r.get("action"), r.get("action")), "to": r.get("position"), "from": "",
    #                  "pt": (r.get("priceTarget") or {}).get("value") or None, "ptPrior": r.get("oldPriceTarget") or None})
    # buy, hold, sell = (int(con.get(k) or 0) for k in ("buy", "hold", "sell"))
    # TR_SITE["ok"], TR_SITE["error"] = time.time(), None
    # return {"count": int(con["total"]), "mean": round(mean, 2), "median": None, "low": con.get("lowPriceTarget"), "high": con.get("highPriceTarget"), "buy": buy, "hold": hold, "sell": sell,
    #         "rating": TR_SITE_RATING.get(con.get("id")), "score": round((buy + hold * 3 + sell * 5) / max(1, buy + hold + sell), 2), "recent": rows, "basis": "3m", "source": "tipranks"}
    raise LookupError("게시용은 TipRanks 공식 API만 사용합니다")


@router.get("/tipranks")
def tipranks_status():
    """열쇠가 있는지와 이번 달 호출 현황. 이 조회는 한도에 들지 않는다"""
    key, now = tipranks_key(), time.time()
    if not key: return {"enabled": False}
    if now - TIPRANKS["usage_ts"] > 60:
        TIPRANKS["usage_ts"] = now
        try: TIPRANKS["usage"], TIPRANKS["error"] = tipranks_tool("get_my_usage", {}, key), None
        except Exception as e: TIPRANKS["error"] = f"{type(e).__name__}: {e}"[:200]
    return {"enabled": True, "usage": TIPRANKS["usage"], "error": TIPRANKS["error"]}


@router.get("/stock/{sym}/tipranks")
def get_tipranks_ratings(sym: str):
    """이미 받아 둔 목록만 돌려준다 (TipRanks를 부르지 않는다)"""
    hit = TIPRANKS["cache"].get(clean_symbol(sym))
    if hit and time.time() - hit["ts"] < TIPRANKS_TTL: return {"rows": hit["rows"], "ts": hit["ts"]}
    return {"rows": None}


@router.post("/stock/{sym}/tipranks")
def fetch_tipranks_ratings(sym: str):
    """화면의 버튼. 받아 둔 것이 없을 때만 TipRanks를 1회 부른다"""
    sym, key = clean_symbol(sym), tipranks_key()
    if not key: raise HTTPException(status_code=400, detail="TipRanks 열쇠가 설정되지 않았습니다 (data/settings.json의 tipranks_api_key)")
    with TIPRANKS["lock"]:  # 버튼을 연달아 눌러도 한 번만 부른다
        hit = TIPRANKS["cache"].get(sym)
        if not hit or time.time() - hit["ts"] >= TIPRANKS_TTL:
            try: rows = tipranks_tool("get_recent_analyst_ratings", {"ticker": nasdaq_symbol(sym)}, key)
            except Exception as e: raise HTTPException(status_code=502, detail=str(e)[:200])
            hit = TIPRANKS["cache"][sym] = {"rows": rows if isinstance(rows, list) else [], "ts": int(time.time())}
            TIPRANKS["usage_ts"] = 0.0  # 남은 횟수를 다시 읽게 한다
            for old in [s for s, h in TIPRANKS["cache"].items() if time.time() - h["ts"] >= TIPRANKS_TTL]: del TIPRANKS["cache"][old]
    return {"rows": hit["rows"], "ts": hit["ts"]}


# ---- SEC EDGAR 직접 조회 (공시의 1순위 경로)
# SEC는 자동 조회에 연락처를 밝힌 User-Agent를 요구한다. data/settings.json의 sec_contact(이메일)가 있어야 켜지고, 없으면 나스닥 경유만 쓴다.
# 허용 한도는 초당 10회이고 넘으면 그 IP의 접속이 잠시 제한된다. 여기서는 한 번에 하나씩, 간격을 두고 보낸다
SEC = {"lock": threading.Lock(), "last": 0.0, "skip": 0.0, "fails": 0, "ciks": None, "ciks_ts": 0.0, "error": None, "ok": 0.0}
SEC_GAP = 0.25  # 초. SEC 요청 사이의 최소 간격
SEC_ITEMS = {"1.01": "중요 계약 체결", "1.02": "중요 계약 해지", "1.03": "파산·법정관리", "1.05": "사이버보안 사고", "2.01": "자산 인수·처분 완료", "2.02": "실적 발표", "2.03": "채무 발생",
             "2.04": "채무 조기상환 사유", "2.05": "구조조정 비용", "2.06": "자산 손상", "3.01": "상장 유지 요건 미달", "3.02": "미등록 주식 발행", "3.03": "주주 권리 변경", "4.01": "감사인 변경",
             "4.02": "재무제표 신뢰 불가", "5.01": "지배권 변동", "5.02": "임원·이사 변동", "5.03": "정관 변경", "5.07": "주주총회 표결 결과", "7.01": "공정공시", "8.01": "기타 주요 사항"}  # 8-K 항목 번호


class SecResting(RuntimeError): pass  # 거부된 뒤 쉬는 동안. 이때는 SEC를 부르지 않는다


def sec_get(url):
    contact = secret_vault.get_secret("sec_contact")
    if not contact: raise RuntimeError("sec_contact 미설정")
    if SEC["skip"] > time.time(): raise SecResting("SEC 접속을 쉬는 중")
    with SEC["lock"]:
        gap = SEC["last"] + SEC_GAP - time.time()
        if gap > 0: time.sleep(gap)
        try: res = requests.get(url, headers={"User-Agent": f"AISiLa Terminal {contact}", "Accept-Encoding": "gzip, deflate"}, timeout=15)
        finally: SEC["last"] = time.time()
    if res.status_code in (403, 429):
        # 거부당하면 쉬는 시간을 늘려 간다 (15분 → 1시간 → 4시간 → 6시간). 거부된 상태에서 자꾸 부르면 풀리지 않는다
        SEC["fails"] += 1
        SEC["skip"] = time.time() + min(6 * 3600, 900 * 4 ** (SEC["fails"] - 1))
        reason = re.search(r"<title>([^<]*)</title>", res.text or "")
        raise RuntimeError(f"HTTP {res.status_code} {reason.group(1).strip() if reason else ''} (거부 {SEC['fails']}회째)")
    res.raise_for_status()
    SEC["fails"] = 0
    return res.json()


def sec_cik(sym):
    now = time.time()
    if not SEC["ciks"] or now - SEC["ciks_ts"] > 86400:  # 종목 코드 -> SEC 회사 번호(CIK) 목록. 하루에 한 번 받는다
        rows = sec_get("https://www.sec.gov/files/company_tickers.json").values()
        SEC["ciks"], SEC["ciks_ts"] = {str(r["ticker"]).upper(): int(r["cik_str"]) for r in rows}, now
    return SEC["ciks"].get(sym.replace(".", "-"))


def load_sec_filings(sym, count=60):
    cik = sec_cik(sym)
    if not cik: raise RuntimeError("SEC 종목 목록에 없음")
    recent = (sec_get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json").get("filings") or {}).get("recent") or {}
    column = lambda key, i: (recent.get(key) or [])[i] if i < len(recent.get(key) or []) else ""
    rows = []
    for i, form in enumerate((recent.get("form") or [])[:count]):
        number, doc = column("accessionNumber", i), column("primaryDocument", i)
        folder = f"https://www.sec.gov/Archives/edgar/data/{cik}/{number.replace('-', '')}"
        items = [x.strip() for x in (column("items", i) or "").split(",") if x.strip() and x.strip() != "9.01"]  # 9.01(첨부)은 거의 모든 8-K에 붙어 있어 뺀다
        rows.append({"form": form, "filed": column("filingDate", i), "period": column("reportDate", i) or None, "by": "",
                     "note": " · ".join(SEC_ITEMS.get(x, x) for x in items), "link": f"{folder}/{doc}" if doc else f"{folder}/{number}-index.htm"})
    SEC["ok"], SEC["error"] = time.time(), None
    return rows


FILING_ITEMS = {}  # 나스닥 경유 8-K 문서의 주소 -> 항목 번호들. 낸 공시는 바뀌지 않으므로 한 번 읽으면 기억한다
FILING_ITEMS_MAX, FILING_ITEMS_PER = 3000, 8  # 기억하는 문서 수 · 한 종목에서 여는 8-K 수 (앞의 것부터)


def filing_items(link):
    # 게시용에서 웹 자동 수집 중지
    # """나스닥 경유의 8-K: 나스닥이 잇는 문서(quotemedia의 원문)를 열어 'Item 2.02' 같은 항목 번호를 읽는다 (SEC 직접 조회가 막혔을 때 항목 설명을 채우려고).
    # 9.01(첨부)은 거의 모든 8-K에 붙어 있어 뺀다. 못 읽으면 빈 목록 — 기억하지 않고 다음에 다시 연다"""
    # hit = FILING_ITEMS.get(link)
    # if hit is not None: return hit
    # try:
    #     res = SESSION.get(link, timeout=10)
    #     res.raise_for_status()
    #     text = html.unescape(re.sub(r"<[^>]+>", " ", res.text[:800_000]))  # '&#160;'처럼 적힌 띄어쓰기도 풀어야 'Item 2.02'가 읽힌다
    # except Exception: return []
    # items = sorted({x for x in re.findall(r"Item\s*([1-8]\.0\d)", text, re.I)})
    # if len(FILING_ITEMS) >= FILING_ITEMS_MAX: FILING_ITEMS.clear()
    # FILING_ITEMS[link] = items
    # return items
    return []


def nasdaq_filings(sym):
    """나스닥의 공시 목록. 종류주(BRK.B 등)는 나스닥이 공시를 한 종류에만 달아 두어 0건이 나온다 — 같은 회사의 다른 종류(A↔B)로 다시 묻는다"""
    ask = lambda code: (nasdaq_api(f"company/{code}/sec-filings?limit=40&sortColumn=filed&sortOrder=desc&IsQuoteMedia=true") or {}).get("rows") or []
    code = nasdaq_symbol(sym)
    rows = ask(code)
    if not rows and re.fullmatch(r"[A-Z]+\.[AB]", code):
        try: rows = ask(code[:-1] + ("A" if code.endswith("B") else "B"))
        except Exception: pass
    return rows


def dart_request(resource, *, stream=False, **params):
    key = secret_vault.get_secret("DART_API_KEY")
    if not key: raise RuntimeError("OpenDART 인증키를 사용할 수 없습니다")
    try:
        res = requests.get("https://opendart.fss.or.kr/api/" + resource, params={**params, "crtfc_key": key},
                           timeout=(5, 25), allow_redirects=False, stream=stream)
    except requests.RequestException:
        # 요청 URL에는 인증키가 있으므로 예외 문자열을 캐시·로그에 남기지 않는다.
        raise RuntimeError("OpenDART 연결 실패") from None
    if res.status_code != 200:
        res.close()
        raise RuntimeError(f"OpenDART HTTP {res.status_code}")
    return res


def load_dart_codes():
    content = dart_request("corpCode.xml").content
    codes = {}
    with zipfile.ZipFile(io.BytesIO(content)) as archive, archive.open("CORPCODE.xml") as xml:
        for _, row in ET.iterparse(xml, events=("end",)):
            if row.tag != "list": continue
            stock, corp = row.findtext("stock_code", "").strip(), row.findtext("corp_code", "").strip()
            if re.fullmatch(r"[0-9]{6}", stock) and re.fullmatch(r"[0-9]{8}", corp):
                codes[stock] = corp
            row.clear()
    if not codes: raise ValueError("OpenDART 상장회사 코드 목록이 비어 있습니다")
    return codes


DART_CODES = Cache("OpenDART 고유번호", load_dart_codes, 86400)


def load_dart_filings(sym, page, *, ownership=False):
    codes = DART_CODES.get()
    if not codes: raise RuntimeError("OpenDART 고유번호 조회 실패")
    corp = codes.get(sym[:6])
    if not corp: return {"source": "dart", "unmapped": True, "rows": [], "pages": 0}
    today = datetime.now(KST).date()
    filters = {"pblntf_detail_ty": "D002", "last_reprt_at": "Y"} if ownership else {}
    data = dart_request("list.json", **filters, corp_code=corp, bgn_de=(today - timedelta(days=364)).strftime("%Y%m%d"),
                        end_de=today.strftime("%Y%m%d"), sort="date", sort_mth="desc", page_no=page, page_count=40).json()
    status = data.get("status")
    if status == "013": return {"source": "dart", "rows": [], "pages": 0}
    if status != "000": raise RuntimeError("OpenDART 공시 목록 조회 실패")
    rows = []
    for item in data["list"]:
        receipt, date = item["rcept_no"], item["rcept_dt"]
        if not re.fullmatch(r"[0-9]{14}", receipt) or not re.fullmatch(r"[0-9]{8}", date): continue
        rows.append({"filed": f"{date[:4]}-{date[4:6]}-{date[6:]}", "title": item["report_nm"], "by": item["flr_nm"],
                     "link": f"https://dart.fss.or.kr/dsaf001/main.do?rcpNo={receipt}"})
        if ownership: rows[-1]["receipt"] = receipt
    return {"source": "dart", "rows": rows, "pages": int(data["total_page"])}


def dart_ownership_changes(receipt):
    content = bytearray()
    with dart_request("document.xml", rcept_no=receipt, stream=True) as response:
        try:
            for chunk in response.iter_content(65536):
                content.extend(chunk)
                if len(content) > 4 * 1024 * 1024: return {"rows": []}
        except requests.RequestException:
            raise RuntimeError("OpenDART 원문 수신 실패") from None
    if not content.startswith(b"PK"):
        if ET.fromstring(content).findtext("status") == "014": return {"rows": []}
        raise RuntimeError("OpenDART 보고서 원문 조회 실패")
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        xml = archive.getinfo(receipt + ".xml")
        if xml.file_size > 12 * 1024 * 1024: return {"rows": []}
        root = ET.fromstring(archive.read(xml))
    doc = root.find(".//DOCUMENT-NAME")
    code = root.findtext(".//BODY//*[@ACODE='CRP_CD']", "").strip()
    if doc is None or doc.get("ACODE") != "00634" or not re.fullmatch(r"[0-9]{6}", code):
        return {"rows": []}
    rows = []
    for row in root.findall(".//BODY//TABLE-GROUP[@ACLASS='RPT_RSN']/TABLE/TBODY/TR"):
        cells = {cell.get("ACODE") or cell.get("AUNIT"): " ".join("".join(cell.itertext()).split()) for cell in row}
        if not cells.get("RPT_RSN") or "MDF_STK_CNT" not in cells: continue
        price = cells.get("ACI_AMT2", "")
        rows.append({"reason": cells["RPT_RSN"], "date": cells.get("MDF_DM"), "security": cells.get("STR_KND"),
                     "change": cells["MDF_STK_CNT"], "price": price if re.search(r"[^\s()\-]", price) else None})
    return {"stock": code, "rows": rows}


def load_stock_filings(sym):
    try: return {"rows": load_sec_filings(sym), "source": "sec"}
    except SecResting: pass  # 아래 나스닥 경유로 넘어간다. 마지막 실제 오류는 그대로 남겨 둔다
    except Exception as e: SEC["error"] = f"{type(e).__name__}: {e}"[:160]
    rows = []
    for r in nasdaq_filings(sym):
        view = r.get("view") or {}
        link = view.get("htmlLink") or view.get("docLink") or view.get("pdfLink") or ""
        rows.append({"form": r.get("formType"), "filed": _us_date(r.get("filed")), "period": _us_date(r.get("period")), "by": r.get("reportingOwner") or "", "note": "", "link": link if link.startswith("https://") else ""})
    # 게시용에서 웹 자동 수집 중지
    # eights = [r for r in rows if str(r["form"] or "").upper().startswith("8-K") and r["link"]][:FILING_ITEMS_PER]
    # if eights:  # 8-K 항목 설명 (SEC 직접 조회 때와 같은 꼴로)
    #     with ThreadPoolExecutor(max_workers=4) as pool:
    #         for r, items in zip(eights, pool.map(lambda r: filing_items(r["link"]), eights)):
    #             r["note"] = " · ".join(SEC_ITEMS.get(x, x) for x in items if x != "9.01")
    return {"rows": rows, "source": "nasdaq"}


def _finra_text(day):
    """FINRA가 매일 저녁 올리는 공매도 거래량 파일(전 종목). 지난 날짜 파일은 바뀌지 않으므로 기억해 둔다."""
    with FINRA_LOCK:
        hit = FINRA_DAYS.get(day)
        if hit and (hit[0] is not None or time.time() - hit[1] < 3600): return hit[0]
    try:
        res = SESSION.get(f"https://cdn.finra.org/equity/regsho/daily/CNMSshvol{day}.txt", timeout=20)
        text = res.text if res.status_code == 200 and res.text.startswith("Date|") else None
    except requests.RequestException:
        text = None
    with FINRA_LOCK:
        FINRA_DAYS[day] = (text, time.time())
        for old in sorted(FINRA_DAYS)[:-30]: FINRA_DAYS.pop(old, None)  # 30일치만 둔다
    return text


def finra_short_volume(sym, count=15):
    today = datetime.now(timezone(timedelta(hours=-4))).date()
    days = [d for d in (today - timedelta(days=i) for i in range(0, 30)) if d.weekday() < 5][:count + 3]
    texts = list(STOCK_POOL.map(lambda d: _finra_text(d.strftime("%Y%m%d")), days))
    out, needle = [], f"|{sym.replace('-', '/')}|"
    for d, text in zip(days, texts):
        at = text.find(needle) if text else -1
        if at < 0: continue
        line = text[text.rfind("\n", 0, at) + 1:text.find("\n", at) if text.find("\n", at) > 0 else None].strip().split("|")
        try: out.append({"date": d.isoformat(), "short": float(line[2]), "total": float(line[4])})
        except (IndexError, ValueError): continue
    return list(reversed(out[:count]))


def load_stock_short(sym):
    table = []
    try:
        d = nasdaq_api(f"quote/{nasdaq_symbol(sym)}/short-interest?assetClass=stocks") or {}
        for r in ((d.get("shortInterestTable") or {}).get("rows") or [])[:12]:
            table.append({"date": _us_date(r.get("settlementDate")), "shares": _num(r.get("interest")), "avgVolume": _num(r.get("avgDailyShareVolume")), "days": _num(r.get("daysToCover"))})
    except Exception as e:
        print(f"[market] {sym} 공매도 잔고 추이 실패: {type(e).__name__}")
    return {"table": list(reversed(table)), "daily": finra_short_volume(sym)}


# ---- 국내 종목 공매도 (12-08 사용자 「한국종목 공매도 자료도 … 리서치탭에서 못붙이나?」 → 「그럼 붙여봐 근데 토스 호출한도는 괜찮은지 붙이기전에 확인해봐」)
# 토스증권 Open API 두 갈래: 공매도 동향(그날 공매도 거래량·거래대금·전체 거래 대비 비중) · 대차거래 동향(체결·상환·잔고).
#  - KRX 정보데이터시스템은 로그인 뒤에만 준다(11-11 'LOGOUT'). 토스 묶음 STOCK_TRADING_TREND(초당 10회 — 시세 묶음과 한도가 따로)는 여기서만 쓴다.
#  - 화면이 국내 종목을 열 때만 두 번 부르고 _kr_short_ttl 동안 기억한다. 부르는 빠르기·429 쉬기·토큰은 toss.get 이 맡는다(토큰을 새로 받지 않는다).
#  - 토스에 없는 것: KRX 공매도 순보유잔고(이틀 늦게 공개). 대차잔고는 헤지 등 공매도가 아닌 목적으로 빌린 주식도 들어 있어 그 값과 다르다.
#  - 비중의 분모는 시간외종가·애프터마켓까지 넣은 그날 전체 거래다(토스 문서) — KRX 화면 숫자와 조금 다를 수 있다.
KR_SHORT_DAYS = 60  # 받는 거래일 수(약 석 달) — 토스는 한 번에 100까지 주고, 몇 개를 받든 한 번 부르는 것은 같다
KR_SHORT_GONE = ("unsupported-market", "stock-not-found", "invalid-request")  # 그 종목엔 없는 자료라는 토스 오류 — 다시 불러도 같다


def _kr_short_ttl():
    """그날 값은 저녁에 들어온다(토스 문서 '일별 확정치는 해당 일자 저녁' · KRX 화면은 26-09-14부터 밤 10시 뒤).
    평일 15:30~24:00 은 30분, 그 밖엔 6시간 기억한다 — 들어오는 때를 놓치지 않으면서 토스를 아낀다"""
    now = datetime.now(KST)
    return 1800 if now.weekday() < 5 and now.hour * 60 + now.minute >= 15 * 60 + 30 else 6 * 3600


def _dec(v):
    """토스의 소수 글('512300', '0.0318') → 숫자. 없거나 못 읽으면 None"""
    if v is None or v == "": return None
    try: return float(v)
    except (TypeError, ValueError): return None


def _kr_short_part(path):
    """한 갈래(최신순 기록) 받기 → (기록, 못 받은 까닭). 그 종목엔 없는 자료면 빈 목록과 까닭,
    연결·한도·토큰·권한 문제는 그대로 올려 Cache 가 잠시 뒤 다시 부르게 한다"""
    import toss  # 늦게 불러온다 — toss 를 못 불러와도 market 은 뜬다(main.py 가 모듈마다 따로 불러오는 것과 같은 뜻)
    try:
        res = toss.get(path, {"count": KR_SHORT_DAYS}) or {}
    except toss.TossError as e:
        if e.code in KR_SHORT_GONE: return [], e.message
        raise
    return [r for r in (res.get("records") or []) if isinstance(r, dict) and r.get("date")], ""


def load_kr_short(sym):
    code = sym[:6]
    shorts, why_short = _kr_short_part(f"/api/v1/stocks/{code}/short-selling")
    loans, why_lend = _kr_short_part(f"/api/v1/stocks/{code}/securities-lending")
    daily = sorted(({"date": r["date"], "vol": _dec(r.get("shortSellingVolume")), "amt": _dec(r.get("shortSellingAmount")),
                     "volRate": _dec(r.get("shortSellingVolumeRate")), "amtRate": _dec(r.get("shortSellingAmountRate"))} for r in shorts), key=lambda r: r["date"])
    lend = sorted(({"date": r["date"], "exec": _dec(r.get("executionQuantity")), "repay": _dec(r.get("repaymentQuantity")),
                    "bal": _dec(r.get("balanceQuantity")), "balAmt": _dec(r.get("balanceAmount"))} for r in loans), key=lambda r: r["date"])
    newest = max(shorts, key=lambda r: r["date"]) if shorts else {}
    return {"kr": True, "src": "toss", "daily": daily, "lend": lend, "updated": str(newest.get("updatedAt") or ""),
            "why": {"short": why_short, "lend": why_lend}}


def _rss_items(url, source):
    res = SESSION.get(url, timeout=10)
    res.raise_for_status()
    out, now = [], time.time()
    for node in ET.fromstring(res.content).iter("item"):
        f = {c.tag.split("}")[-1]: (c.text or "").strip() for c in node}
        title = re.sub(r"\s+", " ", html.unescape(f.get("title", ""))).strip()
        name = source or f.get("source", "")
        if not source and name and title.endswith(" - " + name): title = title[:-len(name) - 3]
        ts = _parse_date(f.get("pubDate"), "en")
        link = f.get("link", "")
        if title and ts and link.startswith("https://") and ts > now - 14 * 86400: out.append({"title": title, "link": link, "src": name, "ts": int(min(ts, now))})
    return out


def load_stock_news(sym):
    if RE_KR_TICKER.fullmatch(sym):
        res = SESSION.get(f"https://m.stock.naver.com/api/news/stock/{sym[:6]}", params={"page": 1, "pageSize": 20}, timeout=8)
        res.raise_for_status()
        items = []
        for group in res.json():
            for row in group.get("items") or []:
                office, article = row.get("officeId") or "", row.get("articleId") or ""
                if not (office.isdigit() and article.isdigit() and row.get("title")): continue
                try: published = datetime.strptime(row["datetime"], "%Y%m%d%H%M").replace(tzinfo=KST)
                except (KeyError, TypeError, ValueError): continue
                items.append({"title": html.unescape(row["title"]), "lang": "ko", "src": row.get("officeName") or "네이버 뉴스",
                              "link": f"https://n.news.naver.com/mnews/article/{office}/{article}", "ts": int(published.timestamp())})
        return items[:40]
    feeds = [(f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={quote(sym)}&region=US&lang=en-US", "Yahoo Finance"),
             (f"{GN}/search?q={quote(sym + ' stock when:7d')}&{GN_TAIL}", None)]
    items, seen = [], set()
    for batch in STOCK_POOL.map(lambda feed: _safe(lambda: _rss_items(*feed), []), feeds):
        for it in batch:
            key = re.sub(r"\W+", "", it["title"]).lower()
            if key in seen or (it["src"] in GN_BLOCK) or RE_OTHER_SCRIPT.search(it["title"]): continue
            seen.add(key)
            items.append({**it, "lang": "ko" if RE_HANGUL.search(it["title"]) else "en"})
    if not items: raise RuntimeError("종목 뉴스 없음")
    return sorted(items, key=lambda i: -i["ts"])[:40]


def _safe(fn, fallback):
    try: return fn()
    except Exception as e:
        print(f"[market] 종목 자료 일부 실패: {type(e).__name__}: {str(e)[:120]}")
        return fallback


def load_stock_intraday(sym):
    """오늘(가장 최근 거래일)의 5분 단위 누적 거래량을 지난 20거래일 같은 시각 평균과 견준다."""
    res = SESSION.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(sym)}", params={"range": "1mo", "interval": "5m", "includePrePost": "false"}, timeout=20)
    res.raise_for_status()
    r = res.json()["chart"]["result"][0]
    offset, q = r["meta"]["gmtoffset"], r["indicators"]["quote"][0]
    opening = 540 if RE_KR_TICKER.fullmatch(sym) else 570
    days = {}  # 날짜(현지) -> {장 시작 뒤 몇 번째 5분: (거래량, 종가)}
    for t, vol, close in zip(r["timestamp"], q["volume"], q["close"]):
        local = t + offset
        slot = (local % 86400 - opening * 60) // 300
        if 0 <= slot < 78: days.setdefault(local // 86400, {})[slot] = (vol or 0, close)
    order = sorted(days)
    if len(order) < 2: raise RuntimeError("장중 자료 부족")
    today, past = days[order[-1]], [days[d] for d in order[-21:-1]]
    last = max(today)

    def cumulative(day, upto=77):
        total, out = 0, []
        for slot in range(78):
            total += day.get(slot, (0, None))[0]
            out.append(total if slot <= upto else None)
        return out
    past_cum = [cumulative(d) for d in past]
    avg = [sum(c[slot] for c in past_cum) / len(past_cum) for slot in range(78)]
    mine = cumulative(today, last)
    price = [today[slot][1] if slot in today else None for slot in range(78)]
    return {"date": datetime.fromtimestamp(order[-1] * 86400, timezone.utc).date().isoformat(), "days": len(past), "last": last,
            "opening": opening, "today": mine, "avg": [round(v) for v in avg], "price": price, "prev": r["meta"].get("chartPreviousClose")}


# ---- 옵션 체인: 무료 출처 넷을 서로 받쳐 쓴다 (2026-12-08)
# 예전 출처 CBOE 지연 시세(cdn.cboe.com …/delayed_quotes/options)는 12-08 부터 Cloudflare 403 이고, 그쪽 안내도 자동 수집을 막아 버렸다.
# 사용자 「직전거래일이라도 괜찮으니 전부 복구가 가능한곳으로해 … 저거 4개를 각각 서로간 보간 백업으로 겹치는건 두는구조가 좋은거같은데」.
#  marketdata  MarketData.app — 열쇠 marketdata_token(무료 가입). 무료는 하루 100크레딧(미 동부 9:30 초기화)이고 '다 닫힌 장'만 준다:
#              그날 자료는 다음 거래일 9:30:01 ET 에 열린다. 날짜를 주면 계약 1,000개당 1크레딧, expiration=all 이어야 만기 전부(안 주면 가까운 월물 하나).
#              호가·거래량·미결제·IV·그릭스 전부. 열쇠 없이도 AAPL 은 열린다(그쪽 견본)
#  alpaca      Alpaca 모의계좌 — 열쇠 alpaca_key_id·alpaca_secret(무료). 분당 200번, 하루 한도 없음. 스냅숏(참고 호가 indicative · 15분 지연 체결 · 그날 거래량 ·
#              IV·그릭스 — 당일 만기는 IV·그릭스 없음) + 계약 목록의 미결제약정 + 기초자산 IEX 값. 주식·ETF 옵션만(지수 옵션 없음)
#  tradytics   Tradytics — 열쇠 tradytics_key(무료). 분당 5번·하루 50번(00:00 UTC 초기화), 한 번에 1,000계약. 무료는 직전 장 마감의 호가·거래량·미결제·IV·그릭스
#  occ         OCC series-search — 열쇠 없음. 만기·행사가별 콜·풋 미결제약정만
# 차례(settings.json 의 options_order 로 바꿀 수 있다)대로 부르다 체인 전체를 준 곳 하나를 바탕으로 쓰고 빈 칸만 채운다(바탕 값은 고치지 않는다):
# 미결제약정이 비면 OCC 값 · IV 와 감마가 함께 비면(Alpaca 당일 만기 등) 호가 중간값으로 블랙-숄즈(화면과 같은 금리 4%·배당 없음) IV, 그 IV 로 그릭스.
# 체인을 주는 곳이 하나도 없으면 OCC 미결제약정만으로 낸다(맥스 페인·미결제 그림은 되고 호가·IV·감마는 빈다).
# 화면이 열 때만 받고 다음 자료가 나올 때까지 종목별로 기억한다 — 크레딧을 아끼려고 미리 받아 두는 정기 수집은 두지 않는다.
OPT_KEYS = {"marketdata_token": "marketdata", "alpaca_key_id": "alpaca", "alpaca_secret": "alpaca", "tradytics_key": "tradytics"}  # 열쇠 이름 → 출처 (암호화 볼트)
OPT_ORDER = ("marketdata", "alpaca", "tradytics")  # 기본 차례: 사용자가 고른 MarketData.app → 하루 한도 없는 Alpaca → 하루 50번뿐인 Tradytics (OCC 는 늘 마지막에 미결제약정만)
OPT_NAMES = {"marketdata": "MarketData.app", "alpaca": "Alpaca", "tradytics": "Tradytics", "occ": "OCC"}
# 지수 옵션의 표준 뿌리 — OCC 의 2SPX·4SPX·2AAPL 처럼 숫자가 붙은 뿌리(FLEX·조정 계약)와 SPXO 는 뺀다 (예전 CBOE 체인도 표준 뿌리만이었다)
OPT_ROOTS = {"SPX": ("SPX", "SPXW"), "NDX": ("NDX", "NDXP"), "RUT": ("RUT", "RUTW"), "VIX": ("VIX", "VIXW"), "XSP": ("XSP",), "DJX": ("DJX",), "OEX": ("OEX",), "XEO": ("XEO",)}
OPT_SRC = {k: {"calls": 0, "ok": 0.0, "error": "", "pause": 0.0, "last": ""} for k in OPT_NAMES}  # 출처별 상태 (/options/status — 열쇠 값은 담지 않는다)
OPT_SRC["marketdata"].update(limit=None, remaining=None, reset=None, consumed=0, last_cost=None)
OPT_SRC["tradytics"].update(day_left=None, day_reset="")
OPT_FIELDS = ["strike", "bid", "ask", "last", "vol", "oi", "iv", "delta", "gamma", "theta", "vega"]
OPT_RATE = 0.04  # 화면 블랙-숄즈와 같은 금리 (배당 없음)
OPT_YEAR = 365 * 86400
NY_OPEN, NY_CLOSE = 9 * 3600 + 30 * 60, 16 * 3600  # 뉴욕 정규장 (그날 0시부터 초)
ALPACA_DATA, ALPACA_TRADE = "https://data.alpaca.markets", "https://paper-api.alpaca.markets"
TRADY = {"lock": threading.Lock(), "last": 0.0}
TRADY_SESSION = requests.Session()  # Tradytics 는 열쇠가 주소(apiKey)에 들어간다 — 다시 시도 없는 따로 된 연결이라 urllib3 의 'Retrying … 주소' 경고 글이 기록에 남지 않는다
TRADY_SESSION.headers.update(HEADERS)
RE_OPT_KEY = re.compile(r"^[!-~]{0,512}$")  # 보이는 아스키만 (띄어쓰기·줄바꿈 없음)
_US_HOLI = {}


class OptSkip(Exception):
    """이 출처는 건너뜀 — 열쇠 없음·쉬는 중·그 종목을 안 다룸 (실패로 세지 않는다)"""


def _opt_err(e):
    """바깥에 내보낼 오류 글. requests 오류는 요청 주소(Tradytics 는 열쇠가 든 주소)를 담으므로 종류 이름만"""
    return type(e).__name__ if isinstance(e, requests.RequestException) else str(e)[:160]


def _f(v):
    try:
        x = float(v)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError): return None


def _i(v):
    x = _f(v)
    return int(x) if x is not None else None


def _easter(y):
    """그레고리력 부활절 (익명 알고리즘) — 성금요일 휴장을 셀 때"""
    a, b, c = y % 19, y // 100, y % 100
    d, e, f = b // 4, b % 4, (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    n = h + l - 7 * m + 114
    return datetime(y, n // 31, n % 31 + 1).date()


def _us_holidays(year):
    """뉴욕증권거래소 휴장일을 규칙으로 센다 (조기 마감일은 거래일). 그때그때 정하는 휴장(국장 등)은 MarketData 가 'Market closed' 로 답하면 하루 더 물러나 묻는다"""
    if year in _US_HOLI: return _US_HOLI[year]

    def nth(month, wd, n):  # 그달 n번째 그 요일(월=0) · n=-1 은 마지막
        if n > 0:
            first = datetime(year, month, 1)
            return (first + timedelta(days=(wd - first.weekday()) % 7 + 7 * (n - 1))).date()
        last = datetime(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)
        return (last - timedelta(days=(last.weekday() - wd) % 7)).date()

    def fixed(month, day, sat=True):  # 토요일이면 금요일에 쉼(sat=False 면 안 쉼 — 새해 첫날) · 일요일이면 월요일에 쉼
        x = datetime(year, month, day).date()
        if x.weekday() == 5: return x - timedelta(days=1) if sat else None
        return x + timedelta(days=1) if x.weekday() == 6 else x
    days = {fixed(1, 1, sat=False), nth(1, 0, 3), nth(2, 0, 3), _easter(year) - timedelta(days=2), nth(5, 0, -1),
            fixed(6, 19), fixed(7, 4), nth(9, 0, 1), nth(11, 3, 4), fixed(12, 25)}
    days.discard(None)
    _US_HOLI[year] = days
    return days


def _us_open(day): return day.weekday() < 5 and day not in _us_holidays(day.year)


def _us_step(day, step):
    """day 의 앞(step=-1)·뒤(+1) 거래일"""
    day += timedelta(days=step)
    while not _us_open(day): day += timedelta(days=step)
    return day


def _ny_dst(y, m, d):
    """뉴욕 서머타임인 날인가 (3월 둘째 일요일 ~ 11월 첫째 일요일, 그날 새벽 2시 뒤 기준) — 컨테이너에 시간대 자료가 없을 수 있어 직접 센다(yahoo_relay.ny_regular 와 같은 규칙)"""
    def sunday(month, nth): return 1 + (6 - datetime(y, month, 1).weekday()) % 7 + 7 * (nth - 1)
    return (3, sunday(3, 2)) <= (m, d) < (11, sunday(11, 1))


def _ny_now(ts=None):
    """뉴욕 벽시계 (시간대 없는 datetime). 서머타임이 바뀌는 새벽의 한두 시간은 근사 — 거래일 셈에는 상관없다"""
    t = datetime.fromtimestamp(time.time() if ts is None else ts, timezone.utc).replace(tzinfo=None)
    guess = t - timedelta(hours=5)
    return t - timedelta(hours=4) if _ny_dst(guess.year, guess.month, guess.day) else guess


def _ny_ts(day, sec):
    """뉴욕 그날 0시에서 sec 초 뒤의 유닉스 시각"""
    off = 4 if _ny_dst(day.year, day.month, day.day) else 5
    return datetime(day.year, day.month, day.day, tzinfo=timezone.utc).timestamp() + sec + off * 3600


def _md_session(ts=None):
    """MarketData.app 무료가 지금 줄 수 있는 가장 새 거래일과, 그다음 자료가 열리는 때(유닉스 초).
    무료는 '다 닫힌 장'만 준다 — 그날 자료는 다음 거래일 9:30:01 ET 에 열린다(12-08 07:50 ET 에 12-07 을 물으니 402 'the latest available is 2026-12-04').
    그래서 9:30:01 이 지난 가장 최근 거래일(last)의 앞 거래일이 가장 새 것이고, last 다음 거래일 9:30:01 에 last 의 자료가 열린다"""
    now = _ny_now(ts)
    day, sec = now.date(), now.hour * 3600 + now.minute * 60 + now.second
    last = day if _us_open(day) and sec > NY_OPEN else _us_step(day, -1)
    return _us_step(last, -1), _ny_ts(_us_step(last, 1), NY_OPEN + 1)


def _live_session(ts=None):
    """장중에 바뀌는 출처(Alpaca)의 거래일 · 장이 열려 있는가 · 다음에 다시 받을 때.
    오늘 9:30 이 지났으면 오늘(장중엔 15분마다, 마감 뒤엔 다음 거래일 개장까지), 아니면 앞 거래일(오늘·다음 거래일 개장까지)"""
    now = _ny_now(ts)
    day, sec = now.date(), now.hour * 3600 + now.minute * 60 + now.second
    if _us_open(day) and sec >= NY_OPEN:
        live = sec < NY_CLOSE
        return day, live, ((time.time() if ts is None else ts) + 900) if live else _ny_ts(_us_step(day, 1), NY_OPEN + 1)
    return _us_step(day, -1), False, _ny_ts(day if _us_open(day) else _us_step(day, 1), NY_OPEN + 1)


def _ncdf(x): return 0.5 * math.erfc(-x / math.sqrt(2))


def _npdf(x): return math.exp(-x * x / 2) / math.sqrt(2 * math.pi)


def _bs_price(kind, S, K, T, iv):
    if T <= 0 or iv <= 0: return max(0.0, S - K if kind == "C" else K - S)
    sd = iv * math.sqrt(T)
    d1 = (math.log(S / K) + (OPT_RATE + iv * iv / 2) * T) / sd
    d2, disc = d1 - sd, math.exp(-OPT_RATE * T)
    return S * _ncdf(d1) - K * disc * _ncdf(d2) if kind == "C" else K * disc * _ncdf(-d2) - S * _ncdf(-d1)


def _bs_iv(kind, S, K, T, price):
    """가격 → IV (이분법, 1%~500%). 시간가치가 없거나 범위 밖이면 None"""
    if T <= 0 or price <= 0 or S <= 0 or K <= 0: return None
    lo, hi = 0.01, 5.0
    if not _bs_price(kind, S, K, T, lo) < price < _bs_price(kind, S, K, T, hi): return None
    for _ in range(60):
        mid = (lo + hi) / 2
        if _bs_price(kind, S, K, T, mid) < price: lo = mid
        else: hi = mid
    return round((lo + hi) / 2, 4)


def _bs_greeks(kind, S, K, T, iv):
    """델타·감마·세타(하루당)·베가(IV 1%p 당) — 출처들과 같은 단위"""
    sd = iv * math.sqrt(T)
    d1 = (math.log(S / K) + (OPT_RATE + iv * iv / 2) * T) / sd
    d2, pdf, disc = d1 - sd, _npdf(d1), math.exp(-OPT_RATE * T)
    common = -S * pdf * iv / (2 * math.sqrt(T))
    theta = common - OPT_RATE * K * disc * _ncdf(d2) if kind == "C" else common + OPT_RATE * K * disc * _ncdf(-d2)
    return (round(_ncdf(d1) if kind == "C" else _ncdf(d1) - 1, 4), round(pdf / (S * sd), 5), round(theta / 365, 4), round(S * pdf * math.sqrt(T) / 100, 4))


def _opt_key(root, yy, mm, dd, side, strike):
    """계약 열쇠 (뿌리, 만기 YYYY-MM-DD, C/P, 행사가) — 출처끼리 맞춰 볼 때 쓴다. 행사가는 소수 셋째 자리로 맞춘다"""
    return (root, "20" + yy + "-" + mm + "-" + dd, side, round(strike, 3))


def _opt_parse_occ_symbol(text):
    """'AAPL261218C00345000' · 'O:AAPL261218C00345000' · 'AAPL  261218C00345000' → 계약 열쇠 (못 읽으면 None)"""
    m = RE_OCC.match(str(text or "").replace("O:", "", 1).replace(" ", ""))
    return _opt_key(m.group(1), m.group(2), m.group(3), m.group(4), m.group(5), int(m.group(6)) / 1000) if m else None


def _md_budget(res):
    """MarketData.app 응답 머리의 크레딧을 적고 이번에 쓴 크레딧을 돌려준다 (열쇠 없이 부르면 모두 0 — 그때는 적지 않는다)"""
    st, h = OPT_SRC["marketdata"], res.headers
    lim, left, reset, used = (_i(h.get("X-Api-Ratelimit-" + k)) for k in ("Limit", "Remaining", "Reset", "Consumed"))
    if lim: st.update(limit=lim, remaining=left, reset=reset)
    if used: st.update(consumed=st["consumed"] + used, last_cost=used)
    return used


def _opt_marketdata(code, roots):
    tok = secret_vault.get_secret("marketdata_token")
    if not tok and code != "AAPL": raise OptSkip("열쇠 없음")
    st = OPT_SRC["marketdata"]
    if time.time() < st["pause"]: raise OptSkip(st["error"] or "쉬는 중")
    session, nxt = _md_session()
    head = {"Authorization": "Bearer " + tok} if tok else {}
    asked = set()
    for _ in range(6):
        asked.add(session)
        st["calls"] += 1
        res = SESSION.get("https://api.marketdata.app/v1/options/chain/" + quote(code) + "/", params={"date": session.isoformat(), "expiration": "all"}, headers=head, timeout=90)
        used = _md_budget(res) if tok else None
        try: body = res.json()
        except ValueError: body = None
        body = body if isinstance(body, dict) else {}
        msg = str(body.get("errmsg") or "")[:160]
        if res.status_code in (200, 203) and body.get("s") == "ok":  # 203 = 그쪽 캐시가 준 것(200 과 같다)
            got = _md_parse(body, roots)
            n = len(body.get("optionSymbol") or [])
            if used and used > max(10, 3 * (n // 1000 + 1)):  # 문서(계약 1,000개당 1크레딧)보다 훨씬 많이 들면 초기화까지 쉰다 — 몇 번 만에 하루치를 다 쓰지 않게
                st["pause"] = (st.get("reset") or nxt) if (st.get("reset") or 0) > time.time() else nxt
                st["error"] = "크레딧이 문서보다 많이 듦 (계약 " + str(n) + "개에 " + str(used) + ") — 초기화까지 쉼"
            got.update(session=session, live=False, next=nxt, note="직전 장 마감 · 미결제약정은 그 전 거래일 정산")
            return got
        if res.status_code == 402 and "latest available is" in msg:  # 아직 안 열린 날 — 그쪽이 알려 준 가장 새 날로 (오류 응답은 크레딧을 안 쓴다)
            m = re.search(r"latest available is (\d{4})-(\d{2})-(\d{2})", msg)
            day = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3))).date() if m else None
            if day and day not in asked: session = day; continue
        if body.get("s") == "no_data" and "closed" in msg.lower():  # 미리 셀 수 없는 휴장일 — 하루 더 물러난다
            session = _us_step(session, -1)
            continue
        if res.status_code == 429:
            st["pause"] = st["reset"] if (st.get("reset") or 0) > time.time() else nxt
            raise RuntimeError("오늘 크레딧을 다 씀 — 미 동부 9:30(한국 " + datetime.fromtimestamp(st["pause"], KST).strftime("%H:%M") + ")에 다시")
        if res.status_code in (401, 403):
            st["pause"] = time.time() + 1800
            raise RuntimeError("열쇠가 맞지 않음 (HTTP " + str(res.status_code) + ") " + msg)
        if body.get("s") == "no_data" or res.status_code == 404: raise OptSkip("그 종목 옵션 없음 " + msg)
        raise RuntimeError(("HTTP " + str(res.status_code) + " " + msg).strip())
    raise RuntimeError("열린 날짜를 찾지 못함")


def _md_parse(body, roots):
    """MarketData.app 체인(칸마다 배열) → {계약 열쇠: 11칸(빈 값은 None)} · 기초자산 값 · 자료 시각"""
    syms = body.get("optionSymbol") or []

    def at(k, i):
        v = body.get(k)
        return v[i] if isinstance(v, list) and i < len(v) else None
    chain, spot, when = {}, None, None
    for i, osym in enumerate(syms):
        key = _opt_parse_occ_symbol(osym)
        if not key or key[0] not in roots: continue
        chain[key] = [key[3], _f(at("bid", i)) or 0.0, _f(at("ask", i)) or 0.0, _f(at("last", i)) or 0.0, _i(at("volume", i)), _i(at("openInterest", i)),
                      _f(at("iv", i)), _f(at("delta", i)), _f(at("gamma", i)), _f(at("theta", i)), _f(at("vega", i))]
        spot = spot or _f(at("underlyingPrice", i))
        u = _f(at("updated", i))
        if u and (when is None or u > when): when = u
    return {"chain": chain, "spot": spot, "when": when}


def _alpaca_get(url, params, head):
    st = OPT_SRC["alpaca"]
    st["calls"] += 1
    res = SESSION.get(url, params=params, headers=head, timeout=40)
    if res.status_code == 429:
        st["pause"] = time.time() + 60
        raise RuntimeError("분당 한도 (429)")
    if res.status_code in (401, 403):
        st["pause"] = time.time() + 1800
        raise RuntimeError("열쇠가 맞지 않음 (HTTP " + str(res.status_code) + ")")
    if res.status_code in (404, 422): raise OptSkip("그 종목을 안 다룸 (HTTP " + str(res.status_code) + ")")
    res.raise_for_status()
    body = res.json()
    return body if isinstance(body, dict) else {}


def _opt_alpaca(code, roots):
    kid, sec = secret_vault.get_secret("alpaca_key_id"), secret_vault.get_secret("alpaca_secret")
    if not (kid and sec): raise OptSkip("열쇠 없음")
    st = OPT_SRC["alpaca"]
    if time.time() < st["pause"]: raise OptSkip(st["error"] or "쉬는 중")
    if code in OPT_ROOTS: raise OptSkip("지수 옵션은 안 다룸")
    head = {"APCA-API-KEY-ID": kid, "APCA-API-SECRET-KEY": sec}
    session, live, nxt = _live_session()
    snaps, token = {}, None
    for _ in range(200):  # 한 번에 1,000계약 — 큰 체인(SPY 1만여 계약)도 수십 번이면 끝난다
        params = {"feed": "indicative", "limit": 1000}
        if token: params["page_token"] = token
        body = _alpaca_get(ALPACA_DATA + "/v1beta1/options/snapshots/" + quote(code), params, head)
        snaps.update(body.get("snapshots") or {})
        token = body.get("next_page_token")
        if not token: break
    if not snaps: raise OptSkip("그 종목 옵션 없음")
    today = _ny_now().date()
    oi, token = {}, None
    for _ in range(50):  # 미결제약정은 계약 목록에만 있다 — 날짜를 안 주면 이번 주 만기만 오므로 앞뒤를 준다
        params = {"underlying_symbols": code, "status": "active", "expiration_date_gte": today.isoformat(), "expiration_date_lte": (today + timedelta(days=1500)).isoformat(), "limit": 10000}
        if token: params["page_token"] = token
        body = _alpaca_get(ALPACA_TRADE + "/v2/options/contracts", params, head)
        for c in body.get("option_contracts") or []:
            if isinstance(c, dict): oi[str(c.get("symbol") or "")] = (_i(c.get("open_interest")), str(c.get("open_interest_date") or ""))
        token = body.get("next_page_token")
        if not token: break
    spot = None
    try:
        s = _alpaca_get(ALPACA_DATA + "/v2/stocks/" + quote(code) + "/snapshot", {"feed": "iex"}, head)
        spot = _f((s.get("latestTrade") or {}).get("p")) or _f((s.get("dailyBar") or {}).get("c"))
    except Exception as e: print("[market] Alpaca 기초자산 값 실패: " + _opt_err(e))
    chain, days, day = {}, set(), session.isoformat()
    for osym, snap in snaps.items():
        key = _opt_parse_occ_symbol(osym)
        if not key or key[0] not in roots or not isinstance(snap, dict): continue
        q, t, bar, g = (snap.get(k) or {} for k in ("latestQuote", "latestTrade", "dailyBar", "greeks"))
        o = oi.get(osym)
        if o and o[1]: days.add(o[1])
        chain[key] = [key[3], _f(q.get("bp")) or 0.0, _f(q.get("ap")) or 0.0, _f(t.get("p")) or 0.0, (_i(bar.get("v")) or 0) if str(bar.get("t") or "")[:10] == day else 0,
                      o[0] if o else None, _f(snap.get("impliedVolatility")), _f(g.get("delta")), _f(g.get("gamma")), _f(g.get("theta")), _f(g.get("vega"))]
    note = "참고 호가(indicative) · 15분 지연 체결" + (" · 미결제약정 " + max(days) + " 기준" if days else "")
    return {"chain": chain, "spot": spot, "when": time.time() if live else _ny_ts(session, NY_CLOSE), "session": session, "live": live, "next": nxt, "note": note}


def _trady_get(params):
    """Tradytics 한 번. 무료는 분당 5번이라 부르는 사이 12.5초 — 여러 종목이 겹쳐도 한 줄로 세운다"""
    st = OPT_SRC["tradytics"]
    with TRADY["lock"]:
        wait = TRADY["last"] + 12.5 - time.time()
        if wait > 0: time.sleep(wait)
        TRADY["last"] = time.time()
        st["calls"] += 1
        try: res = TRADY_SESSION.get("https://tradytics.com/api/public/v1/options/chain", params=params, timeout=40)
        except requests.RequestException as e: raise RuntimeError(type(e).__name__) from None  # 오류 글에 열쇠가 든 주소가 들어가지 않게
    if res.headers.get("X-RateLimit-Remaining-Day") is not None:
        st.update(day_left=_i(res.headers.get("X-RateLimit-Remaining-Day")), day_reset=str(res.headers.get("X-RateLimit-Reset-Day") or "")[:40])
    try: body = res.json()
    except ValueError: body = None
    body = body if isinstance(body, dict) else {}
    err = body.get("error") if isinstance(body.get("error"), dict) else {}
    if res.status_code == 429:
        if err.get("code") == "quota_exceeded" or st.get("day_left") == 0:
            st["pause"] = (time.time() // 86400 + 1) * 86400  # 다음 00:00 UTC
            raise RuntimeError("오늘 50번을 다 씀 — 00:00 UTC(한국 09:00)에 다시")
        raise RuntimeError("분당 한도 (429)")
    if res.status_code in (401, 403):
        st["pause"] = time.time() + 1800
        raise RuntimeError(("열쇠·권한 문제 (HTTP " + str(res.status_code) + " " + str(err.get("code") or "") + ")").replace(" )", ")"))
    if res.status_code == 404: raise OptSkip("그 종목을 안 다룸 (HTTP 404)")
    if res.status_code != 200: raise RuntimeError("HTTP " + str(res.status_code))
    return body


def _opt_tradytics(code, roots):
    key = secret_vault.get_secret("tradytics_key")
    if not key: raise OptSkip("열쇠 없음")
    st = OPT_SRC["tradytics"]
    if time.time() < st["pause"]: raise OptSkip(st["error"] or "쉬는 중")
    if st.get("day_left") is not None and st["day_left"] < 2: raise OptSkip("오늘 남은 횟수 " + str(st["day_left"]))
    rows, cursor, cut, as_of = [], None, "", ""
    for _ in range(80):  # 한 번에 1,000계약 · 부르는 사이 12.5초 — 큰 체인은 몇 분 걸린다
        params = {"symbol": code, "limit": 1000, "apiKey": key}
        if cursor: params["cursor"] = cursor
        try: body = _trady_get(params)
        except RuntimeError as e:
            if not rows: raise
            cut = str(e)  # 받은 데까지는 쓴다 (만기 앞쪽부터 온다)
            break
        data, meta = body.get("data"), body.get("meta") if isinstance(body.get("meta"), dict) else {}
        items = data if isinstance(data, list) else ((data.get("contracts") or data.get("rows") or []) if isinstance(data, dict) else [])
        rows += [r for r in items if isinstance(r, dict)]
        as_of = str(meta.get("as_of") or as_of)
        page = body.get("pagination") if isinstance(body.get("pagination"), dict) else {}
        cursor = body.get("next_cursor") or meta.get("next_cursor") or page.get("next_cursor") or (data.get("next_cursor") if isinstance(data, dict) else None)
        if not cursor or not items: break
    ivs = sorted(v for v in (_f(r.get("iv")) for r in rows) if v)
    pct = bool(ivs) and ivs[len(ivs) // 2] > 3  # IV 를 %로 주면(중간값이 300 을 넘으면) 소수로 바꾼다
    chain, spot, last = {}, None, ""
    for r in rows:
        key = _opt_parse_occ_symbol(r.get("contract"))
        if not key:  # 계약 코드가 없거나 다른 꼴이면 만기·종류·행사가로
            try:
                y, mo, d = str(r.get("expiry") or "")[:10].split("-")
                side, strike = str(r.get("type") or "")[:1].upper(), _f(r.get("strike"))
                if side in ("C", "P") and strike and len(y) == 4: key = _opt_key(code, y[2:], mo.zfill(2), d.zfill(2), side, strike)
            except ValueError: key = None
        if not key or key[0] not in roots: continue
        iv = _f(r.get("iv"))
        chain[key] = [key[3], _f(r.get("bid")) or 0.0, _f(r.get("ask")) or 0.0, _f(r.get("last")) or 0.0, _i(r.get("volume")), _i(r.get("open_interest")),
                      iv / 100 if iv is not None and pct else iv, _f(r.get("delta")), _f(r.get("gamma")), _f(r.get("theta")), _f(r.get("vega"))]
        spot = spot or _f(r.get("underlying_price"))
        last = max(last, str(r.get("updated_at") or "")[:10])
    day = (as_of or last)[:10]
    try: session = datetime.strptime(day, "%Y-%m-%d").date()
    except ValueError: session = _us_step(_ny_now().date(), -1)
    note = "직전 장 마감" + (" · 하루 한도로 만기 일부만 (" + cut + ")" if cut else "")
    return {"chain": chain, "spot": spot, "when": _ny_ts(session, NY_CLOSE), "session": session, "live": False, "next": _md_session()[1], "note": note}


def _opt_occ(code, roots):
    """OCC series-search — 만기·행사가별 콜·풋 미결제약정 (열쇠 없음, 탭으로 나뉜 글: 뿌리·빈칸·년·월·일·행사가 정수·소수·C/P·콜 OI·풋 OI·포지션 한도)"""
    OPT_SRC["occ"]["calls"] += 1
    res = SESSION.get("https://marketdata.theocc.com/series-search", params={"symbolType": "U", "symbol": code}, timeout=60)
    res.raise_for_status()
    out = {}
    for line in res.content.decode("utf-8", "replace").splitlines():
        p = [x.strip() for x in line.split("\t")]
        if len(p) < 10 or p[0] not in roots or not all(x.isdigit() for x in p[2:7]): continue
        strike = int(p[5]) + int(p[6]) / 10 ** len(p[6])
        for side, i in (("C", 8), ("P", 9)):
            if side in p[7] and p[i].replace(",", "").isdigit(): out[_opt_key(p[0], p[2][2:], p[3].zfill(2), p[4].zfill(2), side, strike)] = int(p[i].replace(",", ""))
    if not out: raise OptSkip("그 종목 옵션 없음")
    return out


def _opt_spot(sym, code):
    """기초자산 값이 출처에 없을 때(OCC 만일 때 등) — Yahoo 일봉 차트의 마지막 값. 지수는 ^SPX 처럼"""
    for name in dict.fromkeys((["^" + code] if code in OPT_ROOTS else []) + [sym]):
        try:
            res = SESSION.get("https://query1.finance.yahoo.com/v8/finance/chart/" + quote(name), params={"range": "5d", "interval": "1d"}, timeout=15)
            if res.status_code != 200: continue
            v = _f(res.json()["chart"]["result"][0]["meta"].get("regularMarketPrice"))
            if v: return v
        except Exception as e: print("[market] 옵션 기초자산 값 실패 " + name + ": " + _opt_err(e))
    return None


def _opt_fill(chain, occ, spot, when):
    """빈 칸만 채운다(바탕 출처 값은 그대로): 미결제약정 → OCC · IV 와 감마가 함께 빔 → 호가 중간값으로 IV, 그 IV 로 그릭스 · IV 만 있음 → 그릭스.
    MarketData 는 IV 를 못 구한 깊은 내가격·외가격에도 델타 ±1·감마 0 을 채워 보낸다 — 감마가 있으면 비운 것이 아니라 못 구한 것으로 보고 두다"""
    n, years = {"oi": 0, "iv": 0, "greeks": 0}, {}
    for key, r in chain.items():
        if r[5] is None and occ and key in occ:
            r[5] = occ[key]
            n["oi"] += 1
        if r[8] is not None or not spot: continue
        if key[1] not in years: years[key[1]] = (_ny_ts(datetime.strptime(key[1], "%Y-%m-%d").date(), NY_CLOSE) - when) / OPT_YEAR  # 만기마다 한 번
        T = years[key[1]]
        if T <= 0: continue
        if r[6] is None and r[1] > 0 and r[2] > 0:
            r[6] = _bs_iv(key[2], spot, key[3], T, (r[1] + r[2]) / 2)
            if r[6]: n["iv"] += 1
        if r[6]:
            g = _bs_greeks(key[2], spot, key[3], T, r[6])
            r[7], r[8], r[9], r[10] = (r[7] if r[7] is not None else g[0]), g[1], (r[9] if r[9] is not None else g[2]), (r[10] if r[10] is not None else g[3])
            n["greeks"] += 1
    return n


def _opt_iv30(expiries, spot, when):
    """30일 IV(%): 만기마다 현재가에 가장 가까운 행사가의 콜·풋 IV 평균을 분산(IV²×T)으로 30일에 맞춰 잇는다 (CBOE 가 주던 iv30 대신)"""
    pts = []
    for e in expiries:
        T = (_ny_ts(datetime.strptime(e["date"], "%Y-%m-%d").date(), NY_CLOSE) - when) / OPT_YEAR
        calls, puts = {r[0]: r[6] for r in e["calls"]}, {r[0]: r[6] for r in e["puts"]}
        both = [k for k in calls if k in puts]
        if T < 2 / 365 or not both: continue
        k = min(both, key=lambda s: abs(s - spot))
        ivs = [v for v in (calls[k], puts[k]) if v and v > 0]
        if ivs: pts.append((T, sum(ivs) / len(ivs)))
    if not pts: return None
    want, lower, upper = 30 / 365, [p for p in pts if p[0] <= 30 / 365], [p for p in pts if p[0] >= 30 / 365]
    if lower and upper:
        (t1, v1), (t2, v2) = max(lower), min(upper)
        if t2 <= t1: return round(v1 * 100, 2)
        w = v1 * v1 * t1 + (v2 * v2 * t2 - v1 * v1 * t1) * (want - t1) / (t2 - t1)
        return round(math.sqrt(max(w, 0) / want) * 100, 2)
    return round(min(pts, key=lambda p: abs(p[0] - want))[1] * 100, 2)


OPT_FETCH = {"marketdata": _opt_marketdata, "alpaca": _opt_alpaca, "tradytics": _opt_tradytics}


def _opt_order():
    """부를 차례 — settings.json 의 options_order(예: ["alpaca", "marketdata"])가 있으면 그것, 빠진 출처는 뒤에 붙인다"""
    want = settings().get("options_order")
    want = [s for s in want if s in OPT_FETCH] if isinstance(want, list) else []
    return list(dict.fromkeys(want + list(OPT_ORDER)))


def load_stock_options(sym):
    """옵션 체인 전체 (출처 넷을 차례대로 · 빈 칸은 서로 채움 — 맨 위 설명). 지표 계산은 화면이 한다"""
    code = sym.replace("-", "").replace(".", "").lstrip("^")
    roots = OPT_ROOTS.get(code, (code,))
    tried, base, used = [], None, ""
    for src in _opt_order():
        try:
            got = OPT_FETCH[src](code, roots)
            if not got["chain"]: raise OptSkip("그 종목 옵션 없음")
            base, used = got, src
            tried.append({"src": OPT_NAMES[src], "state": "ok", "why": str(len(got["chain"])) + "계약"})
            break
        except OptSkip as e:
            tried.append({"src": OPT_NAMES[src], "state": "skip", "why": str(e)[:160]})
        except Exception as e:
            why = _opt_err(e)
            OPT_SRC[src]["error"] = why
            tried.append({"src": OPT_NAMES[src], "state": "fail", "why": why})
            print("[market] 옵션 " + OPT_NAMES[src] + " " + sym + " 실패: " + why)
    occ = None
    if base is None or any(r[5] is None for r in base["chain"].values()):
        try:
            occ = _opt_occ(code, roots)
            OPT_SRC["occ"].update(ok=time.time(), error="", last=sym + " " + str(len(occ)) + "계약")
            tried.append({"src": "OCC", "state": "ok", "why": "미결제약정 " + str(len(occ)) + "계약"})
        except OptSkip as e: tried.append({"src": "OCC", "state": "skip", "why": str(e)})
        except Exception as e:
            OPT_SRC["occ"]["error"] = _opt_err(e)
            tried.append({"src": "OCC", "state": "fail", "why": _opt_err(e)})
    partial = []
    if base is None:
        if not occ: raise RuntimeError("옵션 자료를 주는 곳이 없음: " + " · ".join(t["src"] + " " + t["why"] for t in tried))
        base, used, partial = {"chain": {k: [k[3], 0.0, 0.0, 0.0, 0, v, None, None, None, None, None] for k, v in occ.items()}, "spot": None, "when": time.time(), "session": None, "live": False,
                               "next": min(time.time() + 3600, _md_session()[1]), "note": "OCC 미결제약정만 — 호가·거래량·IV·그릭스 없음"}, "occ", ["호가", "거래량", "IV", "그릭스"]
    spot = base["spot"] or _opt_spot(sym, code)
    if not spot: raise RuntimeError("기초자산 값을 받지 못함 (" + OPT_NAMES[used] + ")")
    when = base["when"] or time.time()
    fill = _opt_fill(base["chain"], occ, spot, when) if used != "occ" else {"oi": 0, "iv": 0, "greeks": 0}
    now, gone, expiries = time.time(), {}, {}
    for key, r in base["chain"].items():
        if key[1] not in gone: gone[key[1]] = _ny_ts(datetime.strptime(key[1], "%Y-%m-%d").date(), NY_CLOSE) <= now
        if gone[key[1]]: continue  # 끝난 만기(그날 16:00 ET 지남) — 직전 장 자료에는 그날·그 뒤 끝난 만기가 들어 있다 (예전 CBOE 체인도 장이 끝나면 그날 만기를 뺐다)
        row = [r[0], round(r[1], 4), round(r[2], 4), round(r[3], 4), int(r[4] or 0), int(r[5] or 0)] + [round(v or 0, d) for v, d in zip(r[6:], (4, 4, 5, 4, 4))]
        expiries.setdefault(key[1], {"C": [], "P": []})[key[2]].append(row)
    if not expiries: raise RuntimeError("남은 만기가 없음 (" + OPT_NAMES[used] + ")")
    exps = [{"date": day, "calls": sorted(v["C"]), "puts": sorted(v["P"])} for day, v in sorted(expiries.items())]
    OPT_SRC[used].update(ok=time.time(), last=sym + " " + str(len(base["chain"])) + "계약")
    if OPT_SRC[used]["pause"] <= time.time(): OPT_SRC[used]["error"] = ""  # 크레딧 과다로 쉬기로 한 글은 남긴다
    session = base["session"].isoformat() if base["session"] else ""
    return {"sym": sym, "spot": spot, "asof": datetime.fromtimestamp(when, timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), "iv30": None if partial else _opt_iv30(exps, spot, when), "iv30Change": None,
            "fields": OPT_FIELDS, "expiries": exps, "source": OPT_NAMES[used], "session": session, "live": bool(base["live"]), "next": round(base["next"]),
            "note": base["note"], "fill": fill, "partial": partial, "tried": tried}


SEARCH_CACHE = {}


RE_ANY_SYMBOL = re.compile(r"^[A-Z0-9^=.\-]{1,24}$")
SEARCH_TYPES = ("EQUITY", "ETF", "INDEX", "FUTURE", "CURRENCY", "CRYPTOCURRENCY", "MUTUALFUND")


@router.get("/search")
def search_symbols(q: str = "", scope: str = ""):
    """티커나 이름(영어·한국어)으로 종목을 찾는다. 기본은 미국 상장 종목, research는 국내 상장 종목도 포함한다.
    scope=all이면 차트용: 전 세계 주식·펀드·지수·선물·환율·크립토까지, 한글이면 국내 종목(네이버의 종목 이름 찾기)도 찾는다."""
    q, wide, research = q.strip()[:40], scope == "all", scope == "research"
    if not q: return {"rows": []}
    key = ("all:" if wide else "research:" if research else "") + q.lower()
    hit = SEARCH_CACHE.get(key)
    if hit and time.time() - hit[0] < 3600: return {"rows": hit[1]}
    rows, seen = [], set()
    numeric = bool(re.fullmatch(r"[0-9]{6}", q))
    names = {} if numeric else NAMES.get() or {}
    if RE_HANGUL.search(q) or (numeric and research):
        if wide or research:
            try:
                res = SESSION.get("https://ac.stock.naver.com/ac", params={"q": q, "target": "stock,index"}, headers={"Referer": "https://m.stock.naver.com/"}, timeout=6)
                for item in res.json().get("items") or []:
                    code, board = str(item.get("code") or ""), item.get("typeCode")
                    if item.get("nationCode") != "KOR" or board not in ("KOSPI", "KOSDAQ") or not re.match(r"^\d{6}$", code): continue
                    sym = code + (".KS" if board == "KOSPI" else ".KQ")
                    seen.add(sym); rows.append({"sym": sym, "name": "", "ko": item.get("name") or "", "exch": board, "type": "EQUITY"})
                    if len(rows) >= 8: break
            except Exception as e: print(f"[market] 국내 종목 이름 찾기 실패: {e}")
        for sym, ko in names.items():  # 미리 받아 둔 미국 종목의 한글 이름에서 찾는다
            if q in ko and sym not in seen:
                seen.add(sym); rows.append({"sym": sym, "name": "", "ko": ko, "exch": "", "type": ""})
                if len(rows) >= (14 if wide else 10): break
    else:
        res = SESSION.get("https://query1.finance.yahoo.com/v1/finance/search", params={"q": q, "quotesCount": 16 if wide else 10, "newsCount": 0}, timeout=10)
        res.raise_for_status()
        for item in res.json().get("quotes") or []:
            sym, kind = item.get("symbol") or "", item.get("quoteType")
            if sym in seen: continue
            if wide:
                if kind not in SEARCH_TYPES or not RE_ANY_SYMBOL.match(sym): continue
            else:
                if research and kind in ("EQUITY", "ETF") and RE_KR_TICKER.fullmatch(sym):
                    rows.append({"sym": sym, "name": item.get("longname") or item.get("shortname") or "", "ko": "", "exch": sym[-2:], "type": kind})
                    seen.add(sym)
                    continue
                if kind not in ("EQUITY", "ETF", "INDEX") or not RE_SYMBOL.match(sym): continue
                if kind != "INDEX" and item.get("exchange") not in US_EXCHANGES: continue
            seen.add(sym)
            rows.append({"sym": sym, "name": item.get("longname") or item.get("shortname") or "", "ko": names.get(ticker_key(sym), "") if kind in ("EQUITY", "ETF") and RE_SYMBOL.match(sym) and "." not in sym else "", "exch": item.get("exchDisp") or "", "type": kind})
    if len(SEARCH_CACHE) > 500: SEARCH_CACHE.clear()
    SEARCH_CACHE[key] = (time.time(), rows)
    return {"rows": rows}


@router.get("/stock/{sym}")
def get_stock(sym: str):
    return stock_cached("요약", research_symbol(sym), load_stock_summary, 30)


@router.get("/stock/{sym}/analyst")
def get_stock_analyst(sym: str):
    return stock_cached("애널리스트", research_symbol(sym), load_stock_analyst, 3 * 3600)  # TipRanks를 종목당 3시간에 한 번만 부르게


@router.get("/stock/{sym}/insider")
def get_stock_insider(sym: str, page: int = 1, receipt: str = ""):
    sym = research_symbol(sym)
    if RE_KR_TICKER.fullmatch(sym):
        if not 1 <= page <= 10000: raise HTTPException(status_code=400, detail="잘못된 공시 페이지입니다")
        if receipt:
            if not re.fullmatch(r"[0-9]{14}", receipt): raise HTTPException(status_code=400, detail="잘못된 접수번호입니다")
            data = stock_cached("DART 세부변동", receipt, dart_ownership_changes, 900)
            if data.get("stock", sym[:6]) != sym[:6]: raise HTTPException(status_code=404, detail="다른 종목의 보고서입니다")
            return data
        return stock_cached(f"DART 소유보고 {page}", sym, lambda ticker: load_dart_filings(ticker, page, ownership=True), 900)
    return stock_cached("내부자", sym, load_stock_insider, 3600)


@router.get("/stock/{sym}/filings")
def get_stock_filings(sym: str, page: int = 1):
    sym = research_symbol(sym)
    if page < 1 or page > 10000: raise HTTPException(status_code=400, detail="잘못된 공시 페이지입니다")
    if RE_KR_TICKER.fullmatch(sym):
        return stock_cached(f"DART 공시 {page}", sym, lambda ticker: load_dart_filings(ticker, page), 900)
    return stock_cached("공시", sym, load_stock_filings, 900)


@router.get("/stock/{sym}/short")
def get_stock_short(sym: str):
    s = (sym or "").strip().upper()
    if re.fullmatch(r"[0-9]{6}", s) or RE_KR_TICKER.fullmatch(s):  # 국내 종목: 토스 공매도 동향·대차거래 (12-08, load_kr_short)
        s = research_symbol(s)
        try: return stock_cached("국내 공매도", s, load_kr_short, _kr_short_ttl)
        except HTTPException as e:  # 받지 못한 까닭(토스 오류 글 — 열쇠·IP 값은 들어 있지 않다)을 화면에 붙여 준다
            c = STOCK_CACHE.get(("국내 공매도", s))
            why = (c.stale() or {}).get("error", "") if c else ""
            raise HTTPException(status_code=e.status_code, detail=(f"{e.detail} — {why}" if why else e.detail)[:300]) from None
    return stock_cached("공매도", clean_symbol(sym), load_stock_short, 6 * 3600)


@router.get("/stock/{sym}/intraday")
def get_stock_intraday(sym: str):
    sym = research_symbol(sym)
    ttl = (lambda: 60 if _kr_hours() else 900) if RE_KR_TICKER.fullmatch(sym) else live_ttl
    return stock_cached("장중거래량", sym, load_stock_intraday, ttl)


def _opt_ttl(sym):
    """옵션 체인 기억 시간: 받은 자료가 알려 준 '다음 자료가 나오는 때'까지 (MarketData 무료 = 다음 거래일 9:30:01 ET · Alpaca 장중 = 15분)"""
    c = STOCK_CACHE.get(("옵션", sym))
    nxt = (c.data or {}).get("next") if c else None
    return max(60, nxt - c.ts) if nxt and c.ts else 60


@router.get("/stock/{sym}/options")
def get_stock_options(sym: str):
    sym = clean_symbol(sym)
    try: return stock_cached("옵션", sym, load_stock_options, lambda: _opt_ttl(sym))
    except HTTPException as e:  # 처음부터 못 받으면 출처마다 까닭(열쇠 없음·한도·오류 — 열쇠 값은 들어 있지 않다)을 붙여 준다
        c = STOCK_CACHE.get(("옵션", sym))
        why = (c.stale() or {}).get("error", "") if c else ""
        raise HTTPException(status_code=e.status_code, detail=(e.detail + " — " + why if why else e.detail)[:600]) from None


@router.get("/options/status")
def options_status():
    """설정 창 '옵션 자료' 칸: 열쇠가 들어갔는지(값은 안 내보냄) · 출처별 마지막 결과·한도 · 차례 · 기억 중인 종목"""
    session, nxt = _md_session()
    now = time.time()
    keep = ("calls", "ok", "error", "last", "limit", "remaining", "reset", "consumed", "last_cost", "day_left", "day_reset")
    cached = [{"sym": k[1], "source": (c.data or {}).get("source"), "session": (c.data or {}).get("session"), "at": round(c.ts), "next": (c.data or {}).get("next")}
              for k, c in list(STOCK_CACHE.items()) if k[0] == "옵션" and c.data]
    return {"keys": {k: secret_vault.has_secret(k) for k in OPT_KEYS}, "order": _opt_order(), "md_session": session.isoformat(), "md_next": round(nxt),
            "sources": {k: {**{f: v for f, v in st.items() if f in keep}, "name": OPT_NAMES[k], "paused_sec": round(max(0.0, st["pause"] - now))} for k, st in OPT_SRC.items()},
            "cached": sorted(cached, key=lambda x: -x["at"])[:40]}


@router.post("/options/keys")
def options_put_key(body: dict = Body(default={})):
    """설정 창 '옵션 자료' 칸의 열쇠 넣기 — OPT_KEYS 의 이름만 암호화 볼트에 쓴다 (사이트 전체 로그인 뒤에만 닿는다). 넣은 값은 되돌려 주지 않는다. 빈 값 = 지우기"""
    name, value = str(body.get("name") or ""), str(body.get("value") or "").strip()
    if name not in OPT_KEYS: raise HTTPException(status_code=400, detail="모르는 열쇠 이름입니다")
    if not RE_OPT_KEY.match(value): raise HTTPException(status_code=400, detail="열쇠 모양이 이상합니다 (띄어쓰기·한글 없이, 512자 안)")
    try: secret_vault.set_secret(name, value)
    except secret_vault.VaultError as e: raise HTTPException(status_code=503, detail=str(e)) from None
    OPT_SRC[OPT_KEYS[name]].update(pause=0.0, error="")
    for k in [k for k in STOCK_CACHE if k[0] == "옵션"]: STOCK_CACHE.pop(k, None)  # 새 열쇠로 바로 다시 받게
    return {"ok": True, "name": name, "set": bool(value)}


@router.get("/stock/{sym}/news")
def get_stock_news(sym: str):
    items = stock_cached("뉴스", research_symbol(sym), load_stock_news, 300)
    titles = [i["title"] for i in items if i["lang"] == "en"]
    conf = settings()
    on = _tr_configured(conf)
    done = translations_for(titles) if on else {}  # 종목을 열었을 때만 그 종목 뉴스 제목을 번역한다
    working = on and (TR["busy"] or bool(_tr_ready(conf)))
    return {"items": [{**i, "ko": done[i["title"]]} if i["title"] in done else i for i in items],
            "translating": working and any(t not in done for t in titles)}


# 실시간 시세 합류. 여러 무료 출처가 주는 새 값을 한 줄로 모아 화면에 넘긴다 (화면은 /trades를 끊임없이 이어 받는다).
#  - Finnhub 웹소켓(f): 미국주식 건별 체결. 열쇠(finnhub_key)를 브라우저에 내보내지 않으려고 서버가 받는다. 무료 등급은 연결 하나에 50종목
#  - 구글 파이낸스 일괄 조회(g): 미국주식·ETF·지수의 마지막 값을 정규장에는 2초마다, 장외 시간에는 10초마다 (재 보니 장외 시간의 구글 값은 Yahoo보다 1분쯤 늦어 자주 물어도 얻는 것이 없다).
#    비공식 경로 (간격: data/settings.json의 google_poll_sec, 0이면 끈다)
#  - 네이버 국내 현재가(n): 국내 종목과 코스피·코스닥을 2초마다 (간격: naver_poll_sec, 0이면 끈다)
# 화면은 여기에 브라우저가 직접 받는 Yahoo 스트림을 더해, 종목마다 시각이 가장 새로운 값만 쓴다.
# 조회는 그 시장이 열려 있고 보는 화면이 있을 때만 돈다 (마지막 요청 뒤 1분이면 멈춘다. Finnhub 연결은 5분 뒤)
FH = {"thread": None, "seen": 0.0, "state": "열쇠 없음", "seq": 0, "trades": [], "want": {}, "count": 0, "bad": "", "waiting": 0, "key": ("", 0.0)}
FH_COND = threading.Condition()
RE_US_TICKER = re.compile(r"^[A-Z]{1,5}(-[A-Z])?$")
RE_KR_TICKER = re.compile(r"^\d{6}\.(KS|KQ)$")
# 마지막 가격으로 치지 않는 체결의 조건 번호 (Finnhub 문서의 체결 조건표): 평균가·현금·파생 연동·순서 밖 보고·익일·가격 변동·이전 기준가·매도자 조건·취소·정정·사후 보고·조건부.
# 이런 것은 지금 시세와 동떨어진 값으로 찍혀 봉에 가짜 꼬리를 만든다
FH_CODES, FH_RECENT = {}, {}  # 체결 조건 번호 -> 받은 수 (상태에서 본다) / 종목 -> 최근 체결가 15개


def _fh_ok(sym, price):
    """시세와 동떨어진 체결(평균가·순서 밖 보고 같은 것)을 거른다: 최근 체결가들의 가운데 값에서 0.5% 넘게 벗어나면 넘기지 않는다.
    진짜 급변이면 몇 건 뒤 가운데 값이 따라가 다시 넘어간다. (조건 번호 목록으로 거르던 것은 정규장 체결의 3분의 2를 버리고 있어서 그만뒀다)"""
    recent = FH_RECENT.setdefault(sym, [])
    mid = sorted(recent)[len(recent) // 2] if len(recent) >= 5 else None
    recent.append(price)
    if len(recent) > 15: del recent[0]
    return mid is None or abs(price / mid - 1) <= 0.005
POLL = {name: {"thread": None, "state": "쉬는 중", "count": 0, "polls": 0, "fails": 0, "rest": 0.0, "last": {}} for name in ("google", "naver")}
# 게시용에서 웹 자동 수집 중지
# G_URL = "https://www.google.com/finance/_/GoogleFinanceUi/data/batchexecute?rpcids=xh8wxf&hl=en"
G_EXCHANGES = ("NASDAQ", "NYSE", "NYSEARCA", "NYSEAMERICAN", "BATS")
# Yahoo식 종목 -> 구글의 (종목, 거래소). 여기 없는 미국 종목은 처음 볼 때 후보 거래소를 대 보고 기억한다 (못 찾으면 None).
# VIX·달러지수·선물·국내 종목은 구글도 10~20분 늦은 값이라 넣지 않았다
G_IDS = {sym: (sym.replace("-", "."), exchange) for sym, exchange in TAPE_STOCKS.items()}
G_IDS.update({"^GSPC": (".INX", "INDEXSP"), "^NDX": ("NDX", "INDEXNASDAQ"), "^DJI": (".DJI", "INDEXDJX"), "^IXIC": (".IXIC", "INDEXNASDAQ"), "^RUT": ("RUT", "INDEXRUSSELL"), "^SOX": ("SOX", "INDEXNASDAQ")})
N_INDEX = {"^KS11": "KOSPI", "^KQ11": "KOSDAQ"}
RE_NAVER_TIME = re.compile(r"(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)")


def _fh_key():  # 호출 시점에 암호화 볼트에서 복호화 (메모리 평문 캐시 없음)
    return secret_vault.get_secret("finnhub_key")


def _emit(rows):
    """새 값들을 줄에 넣고 기다리는 화면들을 깨운다. rows: (종목, 가격, 시각 ms, 수량, 출처)"""
    if not rows: return
    with FH_COND:
        for row in rows:
            FH["seq"] += 1
            FH["trades"].append((FH["seq"],) + tuple(row))
        if len(FH["trades"]) > 8000: del FH["trades"][:3000]
        FH_COND.notify_all()


def _watched():  # 화면이 보는 종목: 체결 테이프, 주요 시장 목록, 떠 있는 차트
    now = time.time()
    kr = list(TAPE_STOCKS_KR) if now - FH.get("kr_tape", 0.0) < 60 else []  # 국내 테이프는 화면이 볼 때만 (10-28 — 토스 국내 웹소켓 구독·네이버 조회가 그때만 는다)
    return list(dict.fromkeys(list(TAPE_STOCKS) + ALL_SYMBOLS + kr + [sym for sym, at in FH["want"].items() if now - at < 300]))


def _fh_wanted():
    now = time.time()
    extra = sorted((sym for sym, at in FH["want"].items() if now - at < 300 and sym not in TAPE_STOCKS and RE_US_TICKER.match(sym)), key=lambda sym: -FH["want"][sym])
    return set(list(TAPE_STOCKS) + extra[:50 - len(TAPE_STOCKS)])


def _fh_run(key):
    from atlas import WebSocket  # 표준 라이브러리만으로 짠 웹소켓 클라이언트
    wait = 5
    while time.time() - FH["seen"] < 300 and _fh_key() == key:
        ws = None
        try:
            ws = WebSocket(f"wss://ws.finnhub.io?token={key}", timeout=30)
            ws.sock.settimeout(3)  # 조용한 시간에도 3초마다 깨어 화면이 새로 보기 시작한 종목을 구독한다
            FH["state"], on, pinged = "받는 중", set(), time.time()
            while time.time() - FH["seen"] < 300 and _fh_key() == key:
                want = _fh_wanted()
                for sym in want - on: ws.send(json.dumps({"type": "subscribe", "symbol": sym.replace("-", ".")}))
                for sym in on - want: ws.send(json.dumps({"type": "unsubscribe", "symbol": sym.replace("-", ".")}))
                on = want
                try: text = ws.recv()
                except TimeoutError:  # 조용한 것일 뿐. 다만 90초 동안 아무것도 안 오면 죽은 연결로 보고 다시 붙는다
                    if time.time() - ws.at > 90: raise ConnectionError("응답 없음")
                    if time.time() - max(ws.at, pinged) > 30: ws.send(b"", 9); pinged = time.time()
                    continue
                if text is None: break
                m = json.loads(text)
                if m.get("type") == "trade":
                    data = m.get("data") or []
                    FH["count"] += len(data)
                    rows = []
                    for d in data:
                        sym, price = str(d.get("s") or "").replace(".", "-"), d.get("p")
                        for code in d.get("c") or []: FH_CODES[str(code)] = FH_CODES.get(str(code), 0) + 1
                        if price and _fh_ok(sym, price): rows.append((sym, price, d.get("t"), d.get("v") or 0, "f"))
                        else: FH["dropped"] = FH.get("dropped", 0) + 1
                    _emit(rows)
                    wait = 5
                elif m.get("type") == "error": FH["state"] = f"Finnhub: {str(m.get('msg'))[:80]}"
        except ConnectionError as e:
            if "401" in str(e) or "403" in str(e):
                FH["state"], FH["bad"] = "열쇠를 받아 주지 않습니다 — finnhub_key를 확인해 주세요", key
                break
            FH["state"] = "다시 붙는 중"; time.sleep(wait); wait = min(wait * 2, 120)
        except Exception as e:
            FH["state"] = f"다시 붙는 중 ({type(e).__name__})"; time.sleep(wait); wait = min(wait * 2, 120)
        finally:
            if ws: ws.close()
    if FH["state"] == "받는 중": FH["state"] = "쉬는 중 (보는 화면이 없음)"
    FH["thread"] = None


def _poll_gap(name):
    try: gap = float(settings().get(name, 2))
    except (TypeError, ValueError): gap = 2.0
    return 0 if gap <= 0 else max(1.0, gap)


def _us_regular():  # 뉴욕 정규장(09:30~16:00)을 서머타임과 무관하게 덮는 범위
    utc = datetime.now(timezone.utc)
    return utc.weekday() < 5 and 13 * 60 + 30 <= utc.hour * 60 + utc.minute <= 21 * 60


def _us_hours():  # 뉴욕 04~20시(프리마켓~애프터마켓)를 서머타임과 무관하게 덮는 범위
    utc = datetime.now(timezone.utc)
    m = utc.hour * 60 + utc.minute
    return (utc.weekday() < 5 and m >= 8 * 60) or (0 < utc.weekday() < 6 and m <= 60)


def _kr_hours():  # 서울 08~20시 (대체거래소의 장전·장후 시간 포함)
    kst = datetime.now(timezone.utc) + timedelta(hours=9)
    return kst.weekday() < 5 and 8 <= kst.hour < 20


def _g_quotes(pairs):
    # 게시용에서 웹 자동 수집 중지
    # """구글 파이낸스 화면이 쓰는 일괄 조회 (비공식 경로). [((종목, 거래소), 가격, 그 가격의 시각(초))] — 장외 시간에는 장외 가격. 없는 종목은 빠진다"""
    # form = {"f.req": json.dumps([[["xh8wxf", json.dumps([[[None, list(p)] for p in pairs], 1]), None, "generic"]]])}
    # res = SESSION.post(G_URL, data=form, timeout=6)
    # res.raise_for_status()
    # body = json.loads(next(l for l in res.text.splitlines() if l.startswith("[[")))[0][2]
    # out = []
    # for entry in (json.loads(body)[0] if body else []):
    #     item = entry[0] if entry and isinstance(entry[0], list) else entry
    #     if not item or len(item) < 12 or not item[1] or not item[5]: continue
    #     price, at = item[5][0], ((item[17] if len(item) > 17 else None) or item[11] or [0])[0]  # 17: 정규장 가격의 시각 (11은 마지막으로 고쳐진 때라 장외 시간에도 새로워진다)
    #     if len(item) > 18 and item[16] and item[18] and item[18][0] > at: price, at = item[16][0], item[18][0]  # 장외 가격이 더 새로우면 그것
    #     out.append((tuple(item[1][:2]), price, at))
    # return out
    return []


def _google_once(P):
    # 게시용에서 웹 자동 수집 중지
    # syms = [s for s in _watched() if s in G_IDS or RE_US_TICKER.match(s)]
    # unknown = [s for s in syms if s not in G_IDS][:8]
    # if unknown:  # 거래소를 모르는 종목: 후보 거래소를 한꺼번에 물어 맞는 것을 기억한다
    #     found = {ident[0]: ident for ident, _, _ in _g_quotes([(s.replace("-", "."), e) for s in unknown for e in G_EXCHANGES])}
    #     for s in unknown: G_IDS[s] = found.get(s.replace("-", "."))
    # back = {G_IDS[s]: s for s in syms if G_IDS.get(s)}
    # rows = []
    # for ident, price, at in _g_quotes(list(back)):
    #     sym = back.get(ident)
    #     if sym and price and P["last"].get(sym) != (price, at):
    #         P["last"][sym] = (price, at)
    #         rows.append((sym, price, at * 1000, 0, "g"))
    # return rows
    return []


def _naver_once(P):
    syms = [s for s in _watched() if s in N_INDEX or RE_KR_TICKER.match(s)]
    groups = (("stock", {s[:6]: s for s in syms if s not in N_INDEX}), ("index", {N_INDEX[s]: s for s in syms if s in N_INDEX}))
    rows, now = [], time.time()
    for kind, group in groups:
        if not group: continue
        res = SESSION.get(f"https://polling.finance.naver.com/api/realtime/domestic/{kind}/{','.join(group)}", headers={"Referer": "https://m.stock.naver.com/"}, timeout=6)
        res.raise_for_status()
        for row in res.json().get("datas") or []:
            sym = group.get(row.get("itemCode"))
            try: price, vol = float(row.get("closePriceRaw") or 0), float(row.get("accumulatedTradingVolumeRaw") or 0)
            except (TypeError, ValueError): continue
            if not sym or not price: continue
            prev = P["last"].get(sym)
            if prev == (price, vol): continue
            P["last"][sym] = (price, vol)
            m = RE_NAVER_TIME.match(str(row.get("localTradedAt") or ""))
            at = min(now, calendar.timegm(tuple(map(int, m.groups()))) - 9 * 3600) if m else now
            rows.append((sym, price, int(at * 1000), max(0, vol - prev[1]) if prev and kind == "stock" else 0, "n"))
    return rows


def _poll_run(name, once, is_open, closed_note, is_busy):
    """보는 화면이 있는 동안 once를 되풀이해 새 값을 줄에 넣는다. 실패하면 쉬는 시간을 늘려 가며(5분, 10분, ... 30분) 다시 해 본다"""
    P = POLL[name]
    while time.time() - FH["seen"] < 60:
        gap, t0 = _poll_gap(name + "_poll_sec") * (1 if is_busy() else 5), time.time()  # 한산한 시간에는 다섯 배 느리게
        if not gap: P["state"] = "꺼 둠"; time.sleep(5); continue
        if t0 < P["rest"]: time.sleep(2); continue
        if not is_open(): P["state"] = closed_note; time.sleep(5); continue
        try:
            rows = once(P)
            _emit(rows)
            P["count"] += len(rows); P["polls"] += 1; P["fails"] = 0; P["state"] = "받는 중"
        except Exception as e:
            P["fails"] += 1
            P["rest"] = time.time() + min(300 * P["fails"], 1800)
            P["state"] = f"쉬는 중 ({type(e).__name__}: {str(e)[:60]})"
            print(f"[market] {name} 시세 조회 실패, {min(5 * P['fails'], 30)}분 쉼: {e}")
        time.sleep(max(0.3, gap - (time.time() - t0)))
    if P["state"] == "받는 중": P["state"] = "쉬는 중 (보는 화면이 없음)"
    P["thread"] = None


POLL["google"]["state"] = "게시용에서 꺼짐"
POLLERS = {"naver": (_naver_once, _kr_hours, "국내 장이 닫혀 쉬는 중", lambda: True)}


@router.get("/trades")
def get_trades(after: int = 0, syms: str = "", tape: str = ""):
    """여러 출처에서 모은 새 값을 이어 받는다. after 뒤의 값이 생기면 곧바로 돌려주고, 없으면 20초까지 기다렸다가 빈 목록을 준다 (화면은 받자마자 다시 요청한다).
    syms: 화면이 차트로 보고 있는 종목들(쉼표). rows: [종목, 가격, 시각(ms), 수량, 출처] — 출처 f: Finnhub 건별 체결, g: 구글, n: 네이버"""
    key, now = _fh_key(), time.time()
    if tape == "kr": FH["kr_tape"] = now  # 시장 탭이 국내 체결 테이프를 보는 중 (10-28) — _watched 가 국내 40종목을 넣는다
    for sym in syms.upper().split(",")[:30]:
        sym = sym.strip()
        if RE_US_TICKER.match(sym) or RE_KR_TICKER.match(sym) or sym in G_IDS or sym in N_INDEX: FH["want"][sym] = now
    with FH_COND:
        FH["seen"] = now
        if len(FH["want"]) > 300:
            for sym in [s for s, at in FH["want"].items() if now - at > 300]: FH["want"].pop(sym, None)
        if not key: FH["state"] = "열쇠 없음"
        elif key != FH["bad"] and not FH["thread"]:
            FH["thread"] = threading.Thread(target=_fh_run, args=(key,), daemon=True)
            FH["thread"].start()
        for name, args in POLLERS.items():
            if not POLL[name]["thread"]:
                POLL[name]["thread"] = threading.Thread(target=_poll_run, args=(name,) + args, daemon=True)
                POLL[name]["thread"].start()
        if after <= 0 or after > FH["seq"] or FH["seq"] - after > 2000: after = FH["seq"]  # 처음이거나, 서버가 다시 켜졌거나, 너무 밀렸으면 지금부터
        end = now + (20 if FH["waiting"] < 12 else 1)  # 기다리는 화면이 너무 많으면 오래 붙잡지 않는다 (요청을 처리할 일꾼이 모자라지 않게)
        FH["waiting"] += 1
        try:
            while FH["seq"] <= after and time.time() < end: FH_COND.wait(timeout=max(0.05, end - time.time()))
        finally: FH["waiting"] -= 1
        fresh = FH["seq"] > after
    if fresh: time.sleep(0.1)  # 잇달아 오는 값을 0.1초 모아 한 번에 보낸다
    with FH_COND:
        first = FH["trades"][0][0] if FH["trades"] else 0
        rows = FH["trades"][max(0, after + 1 - first):][:1500] if FH["trades"] else []
    return {"seq": rows[-1][0] if rows else after, "rows": [list(t[1:]) for t in rows], "state": FH["state"],
            "sources": {"finnhub": FH["state"], "google": POLL["google"]["state"], "naver": POLL["naver"]["state"]}}


# 실시간 차트(차트 탭·리서치 탭)의 지난 봉. 화면이 이 봉들 뒤에 실시간 틱을 이어 붙인다
CANDLE_TF = {"1": ("1m", "5d"), "5": ("5m", "1mo"), "15": ("15m", "1mo"), "60": ("60m", "6mo"), "240": ("60m", "1y"), "D": ("1d", "5y"), "W": ("1wk", "max")}
CANDLES = {}
YAHOO_LIVE = {"NMS", "NGM", "NCM", "NYQ", "PCX", "ASE", "BTS", "PNK", "SNP", "DJI", "NIM", "CCY", "CCC"}  # Yahoo가 실시간으로 주는 곳: 미국 거래소, 미국 주요 지수, 환율, 크립토


def _yahoo_delay(meta, now):
    """Yahoo가 이 종목의 값을 몇 분 늦게 주는지(0 = 실시간)와 지금 장중인지. 장중이면 마지막 값의 시각으로 재고, 장이 닫혀 있으면 부류로 짐작한다 (선물 10분, 그 밖의 해외 거래소·지수 15분)."""
    kind, code, sym = meta.get("instrumentType"), meta.get("exchangeName"), str(meta.get("symbol") or "")
    periods = meta.get("currentTradingPeriod") or {}
    start, end = (periods.get("pre") or {}).get("start") or 0, (periods.get("post") or {}).get("end") or 0
    is_open = start <= now <= end
    if kind in ("CURRENCY", "CRYPTOCURRENCY") or code in YAHOO_LIVE: return 0, is_open
    if sym in N_INDEX or RE_KR_TICKER.match(sym): return 0, is_open  # 국내 종목과 지수는 화면이 네이버의 실시간 값을 같이 받는다
    lag = (now - (meta.get("regularMarketTime") or 0)) / 60
    if is_open and lag < 45: return (round(lag) if lag >= 4 else 0), True
    return (10 if kind == "FUTURE" or code in ("NYB", "CBT", "CME", "NYM", "CMX") else 15), is_open


@router.get("/candles")
def get_candles(sym: str, tf: str = "D"):
    """Yahoo의 봉 자료. tf: 1·5·15·60·240(분), D(일), W(주). 4시간봉은 1시간봉 넷을 묶어 만든다. 장전·장후 거래도 넣는다."""
    sym = sym.strip().upper()[:24]
    if tf not in CANDLE_TF or not re.match(r"^[A-Z0-9^=.\-]{1,24}$", sym): raise HTTPException(status_code=400, detail="종목이나 주기를 읽을 수 없습니다")
    key, now = (sym, tf), time.time()
    hit = CANDLES.get(key)
    if hit and now - hit[0] < (120 if tf in ("D", "W") else 20): return hit[1]
    interval, rng = CANDLE_TF[tf]
    res = SESSION.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(sym)}", params={"range": rng, "interval": interval, "includePrePost": "true"}, timeout=20)
    found = (res.json().get("chart") or {}).get("result") or [] if res.status_code == 200 else []
    if not found: raise HTTPException(status_code=404, detail="Yahoo에 없는 종목입니다")
    r = found[0]
    q, stamps = ((r.get("indicators") or {}).get("quote") or [{}])[0] or {}, r.get("timestamp") or []
    rows = [[t, o, h, l, c, v or 0] for t, o, h, l, c, v in zip(stamps, q.get("open") or [], q.get("high") or [], q.get("low") or [], q.get("close") or [], q.get("volume") or [0] * len(stamps)) if None not in (o, h, l, c)]
    if not rows and tf not in ("D", "W"): return get_candles(sym, "D")  # 분·시간봉이 없는 종목(거래가 뜸한 옵션, 펀드 등)은 일봉을 준다. 화면은 돌아온 tf를 보고 안다
    if not rows: raise HTTPException(status_code=404, detail="Yahoo에 봉 자료가 없는 종목입니다")
    if tf == "240":
        merged = []
        for t, o, h, l, c, v in rows:
            start = t - t % 14400
            if merged and merged[-1][0] == start: merged[-1][2:] = [max(merged[-1][2], h), min(merged[-1][3], l), c, merged[-1][5] + v]
            else: merged.append([start, o, h, l, c, v])
        rows = merged
    meta = r["meta"]
    delay, is_open = _yahoo_delay(meta, now)
    out = {"sym": sym, "tf": tf, "rows": rows, "name": " ".join(str(meta.get("shortName") or meta.get("longName") or sym).split()), "gmtoffset": meta.get("gmtoffset") or 0, "prev": meta.get("chartPreviousClose") or meta.get("previousClose"),
           "price": meta.get("regularMarketPrice"), "currency": meta.get("currency") or "", "exchange": meta.get("fullExchangeName") or meta.get("exchangeName") or ""}
    out.update({"type": meta.get("instrumentType") or "", "delay": delay, "open": is_open})  # delay: 몇 분 늦은 값인지 (화면이 이름 옆에 '지연'이라고 적는다)
    CANDLES[key] = (now, out)
    if len(CANDLES) > 200:
        for old in sorted(CANDLES, key=lambda k: CANDLES[k][0])[:60]: del CANDLES[old]
    return out


# # 국내 뉴스 백업은 news_backup.py에 따로 있다. 백업 폴더가 컨테이너에 이어져 있을 때만 돈다 (docker-compose의 볼륨, 기본 /news_backup)
# try:
#     import news_backup
#     news_backup.start(lambda: NEWS.get(), settings)
# except Exception as e:
#     news_backup = None
#     print(f"[market] 뉴스 백업을 켜지 못함: {type(e).__name__}: {e}")

# 랩 탭(통계 분석 도구)은 lab.py에 따로 있다. 거기서 문제가 생겨도 나머지 화면은 그대로 돌게 한다
try:
    from lab import router as lab_router
    router.include_router(lab_router)
except Exception as e:
    print(f"[lab] 랩 탭을 붙이지 못함: {type(e).__name__}: {e}")

# 매크로 탭의 지역별 화면(한국·일본·중국·유럽·크립토)은 regions.py에 따로 있다
try:
    from regions import router as regions_router
    router.include_router(regions_router)
except Exception as e:
    print(f"[regions] 지역별 매크로를 붙이지 못함: {type(e).__name__}: {e}")

# 관제 탭(실시간 모니터링 지도)은 atlas.py에 따로 있다
try:
    from atlas import router as atlas_router
    router.include_router(atlas_router)
except Exception as e:
    print(f"[atlas] 관제 탭을 붙이지 못함: {type(e).__name__}: {e}")
