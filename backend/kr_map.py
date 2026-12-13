"""한국 시장 지도 — 코스피 200 · 코스닥 150 (2026-10-28 사용자 "지도창에 대해서 한국쪽 주식도 동일한 형식으로 볼수있게 탭만들어서" → "코스피200 코스닥150에 대해서 일단 각각 만들어봐").

미국 지도(market.load_map: S&P 500 · 섹터 > 업종 > 종목 · 칸 크기 = 지수 안 비중 · 색 = 1D·5D·20D)와 같은 꼴로 그릴 자료를 만든다. GET /api/mkt/kmap?idx=k200|q150

- 종목 범위: 지수 실제 구성 종목 — 운용사(삼성자산운용)가 날마다 공시하는 ETF 구성 종목(PDF)의 주식 (KODEX 200 → 코스피 200 · KODEX 코스닥150 → 코스닥 150,
  둘 다 지수 종목을 모두 담는다). 아래 '구성 종목' 칸. 거래소(KRX 정보데이터시스템)는 구성 종목을 로그인 뒤에만 준다.
  구성 종목을 못 받았고 받아 둔 명단도 없으면 토스증권 Open API /stocks/all (코스피·코스닥 보통주, securityType=STOCK)의
  시가총액 상위 200(코스피 200 근사) · 코스닥 상위 150(코스닥 150 근사)으로 고른다 (응답 basis 에 어느 쪽인지).
- 업종: 토스 섹터 — 대분류(depth 0) > 중분류(depth 1). 토스 자체 산업 분류이고 한 종목이 여러 섹터에 들 수 있다(문서). 하루 한 번(문서 권장) 받아 data/kr_sectors.json 에 남긴다.
  여러 중분류에 든 종목은 국내 시가총액 합이 가장 큰 중분류에 놓는다(삼성전자 → 반도체). 다른 후보는 cands 로 같이 내보낸다(화면에서 바꿔 볼 수 있게).
- 시가총액(칸 크기): 토스 섹터 구성 주식의 marketCapitalization(매일 갱신). 섹터에 없는 종목은 토스 /stocks 발행주식수 × /prices 현재가.
- 가격·1D: 네이버 실시간(polling.finance.naver.com — robots.txt 없음, 터미널이 이미 쓰는 곳, 한 번에 50종목). 평일 08~20시엔 10초 보관, 그 밖엔 30분.
- 장중 실시간(11-06, 아래 '실시간' 칸): 지도를 보는 동안 시가총액 큰 종목은 토스 국내 실시간 연결(체결마다)에, 나머지는 토스 현재가 3초 조회로 받아
  지도 전용 줄(GET /api/mkt/kmap/ticks)에 넣는다 — 화면은 그 줄을 이어 받아 그 칸만 고친다. 네이버 10초 보관 값은 전일 종가·예비.
- 5D·20D 기준 종가: Yahoo 일봉 3개월(005930.KS · 091990.KQ 꼴) — 미국 지도와 같은 셈(거래한 날을 빼고 5·20거래일 전 종가). 3시간 보관.
- 쓰지 않은 곳(까닭): 네이버 증권 화면·m.stock.naver.com·finance.naver.com 지수 편입 종목(robots.txt 가 모두 막음) · 와이즈인덱스 WICS(같음)
  · KRX 정보데이터시스템(로그인 필요 — 구성 종목 조회가 'LOGOUT') · KRX Open API(인증키 필요, 지수 구성 종목 서비스를 찾지 못함).
토스 호출은 toss.get 위에서만(허용 주소·묶음 빠르기·토큰 한 개). 하루 약 (대·중분류 섹터 수 + 2 + 몇)번.
market.py 를 불러오지 않는다(PC 시험 때 market 을 불러오면 바깥 수집이 실제로 돈다 — 10-28 번역 창 사고).
"""
import json, os, re, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import requests
from fastapi import APIRouter

import toss

router = APIRouter(prefix="/api/mkt")
KST = timezone(timedelta(hours=9))
DATA_DIR = os.getenv("TERMINAL_DATA_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")  # market.DATA_DIR 와 같은 곳
SECT_FILE = os.path.join(DATA_DIR, "kr_sectors.json")
SECT_TTL, SECT_RETRY = 20 * 3600, 600  # 업종 자료를 다시 받는 간격 · 실패하면 10분 뒤 다시
INDEXES = {"k200": ("KOSPI", 200, "코스피 200", ".KS"), "q150": ("KOSDAQ", 150, "코스닥 150", ".KQ")}  # 시장 · 종목 수 · 이름 · Yahoo 꼬리
HTTP = requests.Session()
HTTP.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"})
NAVER_RT = "https://polling.finance.naver.com/api/realtime/domestic/stock/"

SECT = {"data": None, "busy": False, "error": None, "tried": 0.0, "progress": ""}
SECT_LOCK = threading.Lock()
QUOTES, HIST = {}, {}  # idx -> (받은 시각, {종목: …}) — 가격은 짧게, 일봉은 3시간
Q_LOCK = threading.Lock()


def _num(v):
    try: return float(v)
    except (TypeError, ValueError): return 0.0


def _kr_open():
    """평일 서울 08~20시 (대체거래소 장전·장후 포함 — market._kr_hours 와 같은 범위)"""
    kst = datetime.now(KST)
    return kst.weekday() < 5 and 8 <= kst.hour < 20


# ---------------------------------------------------------------- 업종 (토스 섹터, 하루 한 번)

def build_sectors():
    """토스 섹터 목록 → 대·중분류마다 구성 주식(국내) → 종목별 소속·시가총액. 코스피·코스닥 보통주 목록. 섹터에 없는 종목의 시가총액."""
    secs = (toss.get("/api/v1/sectors") or {}).get("sectors") or []
    by_id = {str(s.get("sectorId")): s for s in secs if s.get("sectorId") is not None}
    want = [s for s in secs if s.get("depth") in (0, 1)]
    members, sizes = {}, {}
    for i, s in enumerate(want):
        sid = str(s["sectorId"])
        SECT["progress"] = f"토스 섹터 {i + 1}/{len(want)}"
        stocks = (toss.get("/api/v1/sectors/" + sid + "/stocks", {"marketCountry": "KR"}) or {}).get("stocks") or []
        cap_sum = 0.0
        for st in stocks:
            sym = str(st.get("symbol") or "")
            if not sym: continue
            cap = _num(st.get("marketCapitalization"))
            m = members.setdefault(sym, {"name": st.get("name") or sym, "cap": cap, "d0": [], "d1": []})
            if cap and not m["cap"]: m["cap"] = cap
            m["d" + str(s["depth"])].append(sid)
            cap_sum += cap
        sizes[sid] = [len(stocks), cap_sum]
    universe = {}
    for mkt in ("KOSPI", "KOSDAQ"):
        SECT["progress"] = f"토스 {mkt} 종목 목록"
        rows = toss.get("/api/v1/stocks/all", {"market": mkt, "securityType": "STOCK", "commonShare": "true"}) or []
        universe[mkt] = {str(r["symbol"]): r.get("name") or r["symbol"] for r in rows if r.get("symbol")}
    extra = {}  # 섹터에 없는 종목: 발행주식수 × 현재가 (200개씩)
    missing = [sym for mkt in universe for sym in universe[mkt] if sym not in members]
    for i in range(0, len(missing), 200):
        SECT["progress"] = f"섹터 밖 종목 시가총액 {i}/{len(missing)}"
        chunk = ",".join(missing[i:i + 200])
        shares = {str(r.get("symbol")): _num(r.get("sharesOutstanding")) for r in (toss.get("/api/v1/stocks", {"symbols": chunk}) or [])}
        for r in toss.get("/api/v1/prices", {"symbols": chunk}) or []:
            sym = str(r.get("symbol"))
            if shares.get(sym) and _num(r.get("lastPrice")): extra[sym] = shares[sym] * _num(r.get("lastPrice"))
    sectors = {sid: {"name": by_id[sid].get("name") or sid, "depth": by_id[sid].get("depth"), "parent": str(by_id[sid].get("parentSectorId") or ""),
                     "n": sizes.get(sid, [0, 0])[0], "cap": sizes.get(sid, [0, 0])[1]} for sid in by_id}
    return {"ts": time.time(), "sectors": sectors, "members": members, "universe": universe, "extra_caps": extra}


def _refresh_sectors():
    try:
        data = build_sectors()
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(SECT_FILE + ".tmp", "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False)
        os.replace(SECT_FILE + ".tmp", SECT_FILE)
        SECT.update(data=data, error=None, progress="")
    except Exception as e:  # 토스 열쇠가 없거나 막혔으면 그대로 알린다 (옛 자료가 있으면 그것으로 그린다)
        SECT.update(error=(type(e).__name__ + ": " + str(e))[:200], progress="")
        print("[kr_map] 업종 받기 실패:", SECT["error"], flush=True)
    finally:
        SECT["busy"] = False


def ensure_sectors():
    """자료가 없거나 하루가 지났으면 뒤에서 다시 받는다(요청은 기다리지 않는다 — 처음 한 번은 섹터 수만큼 불러 1~2분 걸릴 수 있다)."""
    with SECT_LOCK:
        if SECT["data"] is None:
            try:
                with open(SECT_FILE, encoding="utf-8") as f: SECT["data"] = json.load(f)
            except (OSError, ValueError): pass
        stale = SECT["data"] is None or time.time() - (SECT["data"] or {}).get("ts", 0) > SECT_TTL
        if stale and not SECT["busy"] and time.time() - SECT["tried"] > (SECT_RETRY if SECT["error"] else 0):
            SECT.update(busy=True, tried=time.time(), progress="시작")
            threading.Thread(target=_refresh_sectors, daemon=True).start()


# ---------------------------------------------------------------- 구성 종목 (운용사 ETF 구성 종목, 6시간마다)
# 출처: 삼성자산운용 KODEX 누리집의 상품 화면이 띄우는 구성 종목(PDF) 자료 — 국내 ETF 는 구성 종목을 날마다 공시한다.
#   KODEX 200 은 코스피 200, KODEX 코스닥150 은 코스닥 150 을 따르고 지수 종목을 모두 담는다(받아 본 주식 수가 지수 종목 수와 같다).
#   원화예금·선물 같은 줄은 빼고 6자리 종목코드만 쓴다. 누리집 robots.txt 는 전체 허용(user-agent: * / allow: /)이고 로그인·열쇠가 없다.
#   기준일(gijunYMD)로 오늘(서울)을 보내면 그날까지의 가장 새 판을 준다(휴일엔 앞 영업일 판). 기준일을 빼면 400.
# 주기: 지수 정기 변경은 해마다 6월·12월(선물 만기일 다음 거래일)이지만 상장폐지·합병·분할 같은 특별 변경은 아무 날에나 생기고,
#   운용사가 다음 거래일 구성 종목을 올리는 때(장 마감 뒤 ~ 이른 아침)가 정해져 있지 않다 → 지도를 보는 동안 6시간마다 다시 받는다
#   (지수마다 1번 요청 — 많아야 하루 4번). 실패하면 1시간 뒤 다시(운용사 누리집에 자주 묻지 않게).
# 받은 명단은 data/kr_index_members.json 에 남긴다. 다시 받기에 실패하면 받아 둔 명단을 그대로 쓰고(지수 명단은 주로 6개월마다 바뀌어
#   지난 명단도 근사보다 맞다 — 기준일은 응답 basis 로 화면에 알린다), 받아 둔 명단도 없으면 시가총액 근사(pick).
CONS_SRC = {"k200": ("2ETF01", "KODEX 200"), "q150": ("2ETF54", "KODEX 코스닥150")}  # 운용사 상품 번호(상품 화면 주소의 id) · ETF 이름
# 게시용에서 웹 자동 수집 중지
# CONS_URL = "https://www.samsungfund.com/api/v1/kodex/product-pdf/{}.do"
# 게시용에서 웹 자동 수집 중지
# CONS_PAGE = "https://www.samsungfund.com/etf/product/view.do?id="  # Referer — 상품 화면이 부를 때와 같게
CONS_FILE = os.path.join(DATA_DIR, "kr_index_members.json")
CONS_TTL, CONS_RETRY, CONS_SLACK = 6 * 3600, 3600, 0.1  # 다시 받는 간격 · 실패하면 다시 · 주식 수가 지수 종목 수에서 ±10% 넘게 벗어나면 잘못 받은 것으로 본다(분할 신설 종목 등으로 잠시 몇 개 늘 수 있다)
RE_CODE = re.compile(r"[0-9][0-9A-Z]{5}")  # 국내 종목코드 6자리 — 영문이 섞인 새 코드(0126Z0 꼴)도
CONS = {"data": None, "busy": set(), "tried": {}, "error": {}}  # data: {지수: {"ts", "date", "src", "codes": {종목코드: 이름}}}
CONS_LOCK = threading.Lock()


def fetch_cons(idx):
    # 게시용에서 웹 자동 수집 중지
    # """운용사 ETF 구성 종목에서 주식만 → {"ts", "date": 기준일 'YYYY-MM-DD', "src": ETF 이름, "codes": {종목코드: 이름}} — 한 번 요청.
    # 주식 수가 지수 종목 수에서 CONS_SLACK 넘게 벗어나면 다른 자료를 받은 것으로 보고 오류(받아 둔 명단·근사로 돌아간다)"""
    # fid, src = CONS_SRC[idx]
    # n = INDEXES[idx][1]
    # res = HTTP.get(CONS_URL.format(fid), params={"gijunYMD": datetime.now(KST).strftime("%Y.%m.%d")},
    #                headers={"Referer": CONS_PAGE + fid, "Accept": "application/json"}, timeout=10)
    # res.raise_for_status()
    # pdf = res.json().get("pdf") or {}
    # codes = {}
    # for row in pdf.get("list") or []:
    #     code = str(row.get("itmNo") or "").strip()
    #     if RE_CODE.fullmatch(code): codes[code] = str(row.get("secNm") or "").strip() or code
    # if not n * (1 - CONS_SLACK) <= len(codes) <= n * (1 + CONS_SLACK):
    #     raise ValueError(src + " 구성 종목의 주식 " + str(len(codes)) + "개 — 지수 종목 수 " + str(n) + "과 너무 달라 쓰지 않음")
    # day = re.sub(r"\D", "", str(pdf.get("gijunYMD") or ""))
    # return {"ts": time.time(), "date": day[:4] + "-" + day[4:6] + "-" + day[6:8] if len(day) == 8 else "", "src": src, "codes": codes}
    return None


def _refresh_cons(idx):
    # 게시용에서 웹 자동 수집 중지
    # try:
    #     got = fetch_cons(idx)
    #     with CONS_LOCK:
    #         data = dict(CONS["data"] or {})
    #         data[idx] = got
    #         CONS["data"] = data
    #         CONS["error"].pop(idx, None)
    #         os.makedirs(DATA_DIR, exist_ok=True)
    #         with open(CONS_FILE + ".tmp", "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False)
    #         os.replace(CONS_FILE + ".tmp", CONS_FILE)
    # except Exception as e:  # 운용사 누리집이 막히거나 자료 꼴이 바뀌었으면 알린다 (받아 둔 명단이 있으면 그것으로, 없으면 근사로 그린다)
    #     CONS["error"][idx] = (type(e).__name__ + ": " + str(e))[:200]
    #     print("[kr_map] 구성 종목 받기 실패:", idx, CONS["error"][idx], flush=True)
    # finally:
    #     with CONS_LOCK: CONS["busy"].discard(idx)
    return None


def ensure_cons(idx):
    # 게시용에서 웹 자동 수집 중지
    # """구성 종목이 없거나 CONS_TTL 이 지났으면 뒤에서 다시 받는다. 아직 하나도 없을 때만 5초까지 기다린다(한 번 요청이라 보통 1초 안)."""
    # th, have = None, None
    # with CONS_LOCK:
    #     if CONS["data"] is None:
    #         try:
    #             with open(CONS_FILE, encoding="utf-8") as f: CONS["data"] = json.load(f)
    #         except (OSError, ValueError): pass
    #         if not isinstance(CONS["data"], dict): CONS["data"] = {}
    #     have = cons_of(idx)
    #     stale = not have or time.time() - (have.get("ts") or 0) > CONS_TTL
    #     if stale and idx not in CONS["busy"] and time.time() - CONS["tried"].get(idx, 0) > (CONS_RETRY if idx in CONS["error"] else 0):
    #         CONS["busy"].add(idx)
    #         CONS["tried"][idx] = time.time()
    #         th = threading.Thread(target=_refresh_cons, args=(idx,), daemon=True)
    # if th:
    #     th.start()
    #     if not have: th.join(5)
    return None


def cons_of(idx):
    # 게시용에서 웹 자동 수집 중지
    # """받아 둔 실제 구성 종목 {"ts", "date", "src", "codes"} — 없거나 꼴이 틀리면 None"""
    # got = (CONS["data"] or {}).get(idx)
    # return got if isinstance(got, dict) and isinstance(got.get("codes"), dict) and got["codes"] else None
    return None


def _basis(idx, real, stocks):
    """화면 설명 줄·점검용: 지금 지도 명단이 실제 구성 종목인지(출처·기준일·운용사 명단 수·그린 수) 시가총액 근사인지(까닭)"""
    err = "게시본은 운용사 웹 수집을 끄고 시가총액 순으로 근사합니다"
    if real: return {"kind": "real", "src": real.get("src") or "", "date": real.get("date") or "", "listed": len(real["codes"]), "n": len(stocks), "error": err}
    return {"kind": "approx", "why": err or ("구성 종목 받는 중" if idx in CONS["busy"] else "구성 종목을 아직 받지 못함")}


def pick(idx, real=None):
    """지수 명단: 실제 구성 종목(real — cons_of 결과)이 있으면 그 종목들, 없으면 그 시장 보통주를 시가총액 순으로 앞에서 N개(근사).
    종목마다 대표 업종(대분류·중분류)과 후보들. 시가총액을 모르는 종목은 칸 크기를 정할 수 없어 뺀다."""
    mkt, n, _, _ = INDEXES[idx]
    data = SECT["data"]
    secs, members, extra = data["sectors"], data["members"], data.get("extra_caps") or {}
    names = data["universe"].get(mkt) or {}
    if real:  # 다른 시장 종목은 뺀다(Yahoo 꼬리 .KS·.KQ 와 실시간 줄이 시장으로 갈린다). 이름은 토스 종목 목록 → 토스 섹터 → 운용사 순
        other = {sym for m, u in data["universe"].items() if m != mkt for sym in u}
        names = {sym: names.get(sym) or (members.get(sym) or {}).get("name") or nm for sym, nm in real["codes"].items() if sym not in other}
    caps = {sym: (members.get(sym) or {}).get("cap") or extra.get(sym) or 0.0 for sym in names}
    chosen = sorted((sym for sym in names if caps[sym] > 0), key=lambda s: -caps[s])[:None if real else n]  # 실제 명단은 자르지 않는다(분할 신설 종목 등으로 잠시 N 을 넘을 수 있다)
    out = []
    for sym in chosen:
        m = members.get(sym) or {"d0": [], "d1": []}
        d1 = [sid for sid in m["d1"] if sid in secs]
        d0 = [sid for sid in m["d0"] if sid in secs]
        cands = sorted(([secs.get(secs[sid]["parent"], {}).get("name") or "기타", secs[sid]["name"], secs[sid]["n"], round(secs[sid]["cap"])] for sid in d1), key=lambda c: -c[3])
        if cands: sector, ind = cands[0][0], cands[0][1]
        elif d0:
            top = max(d0, key=lambda sid: secs[sid]["cap"])
            sector = ind = secs[top]["name"]
        else: sector = ind = "기타"
        out.append({"sym": sym, "name": names.get(sym) or m.get("name") or sym, "cap": caps[sym], "sector": sector, "ind": ind, "cands": cands[:6]})
    return out


# ---------------------------------------------------------------- 가격 (네이버 실시간) · 일봉 (Yahoo)

RE_NAVER_AT = re.compile(r"(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)")


def _naver_ms(text):
    """네이버 localTradedAt('2026-11-06T15:30:00+09:00' 꼴, 서울 시각) → ms (못 읽으면 0)"""
    m = RE_NAVER_AT.match(str(text or ""))
    if not m: return 0
    y, mo, d, h, mi, s = map(int, m.groups())
    return int(datetime(y, mo, d, h, mi, s, tzinfo=KST).timestamp() * 1000)


def naver_quotes(codes):
    """{종목: (가격, 1D 등락률 %, 거래일 'YYYY-MM-DD', 전일 종가(= 가격 − 전일 대비 금액, 모르면 None), 마지막 체결 시각 ms)} — 50종목씩, 사이 0.3초.
    전일 종가는 반올림된 등락률로 거꾸로 세지 않고 전일 대비 금액으로 정확히 센다 (11-06 — 등락률로 세면 받을 때마다 1D 끝자리가 흔들렸다, 검토 지적)"""
    out = {}
    for i in range(0, len(codes), 50):
        res = HTTP.get(NAVER_RT + ",".join(codes[i:i + 50]), headers={"Referer": "https://m.stock.naver.com/"}, timeout=8)
        res.raise_for_status()
        for row in res.json().get("datas") or []:
            code, price = str(row.get("itemCode") or ""), _num(row.get("closePriceRaw"))
            if not code or not price: continue
            at = str(row.get("localTradedAt") or "")
            try: change = float(row.get("compareToPreviousClosePriceRaw"))
            except (TypeError, ValueError): change = None
            out[code] = (price, _num(row.get("fluctuationsRatioRaw")), at[:10], price - change if change is not None and price - change > 0 else None, _naver_ms(at))
        if i + 50 < len(codes): time.sleep(0.3)
    return out


def yahoo_daily(symbols):
    """{Yahoo 종목: [(날짜 'YYYY-MM-DD' 서울, 종가), …]} — 3개월 일봉, 한 번에 20종목 (market.yahoo_spark 와 같은 주소)"""
    def fetch(chunk):
        res = HTTP.get("https://query1.finance.yahoo.com/v8/finance/spark?symbols=" + quote(",".join(chunk), safe=",") + "&range=3mo&interval=1d", timeout=10)
        res.raise_for_status()
        return res.json()
    out = {}
    chunks = [symbols[i:i + 20] for i in range(0, len(symbols), 20)]
    with ThreadPoolExecutor(max_workers=min(len(chunks), 4) or 1) as pool:
        for part in pool.map(fetch, chunks):
            for sym, v in (part or {}).items():
                v = v or {}
                out[sym] = [(datetime.fromtimestamp(t, KST).strftime("%Y-%m-%d"), c) for t, c in zip(v.get("timestamp") or [], v.get("close") or []) if c is not None and t]
    return out


def _cached(store, key, ttl, loader):
    """store[key] = (시각, 값). 오래됐으면 loader() — 실패하면 옛 값을 그대로 쓴다."""
    with Q_LOCK:
        at, val = store.get(key, (0.0, None))
        if time.time() - at <= ttl and val is not None: return at, val
    try:
        val = loader()
        with Q_LOCK: store[key] = (time.time(), val)
        return time.time(), val
    except Exception as e:
        print("[kr_map] 받기 실패:", key, type(e).__name__, str(e)[:120], flush=True)
        return at, val


ASKED = {}  # (보관 이름, 지수) -> 가격·일봉을 받을 때 물은 종목들


def _fresh_if_changed(idx, codes):
    """지도 명단이 바뀌었으면(근사 → 실제 구성 종목, 지수 변경) 가격·일봉 보관 시각을 지워 다음 받기에서 새 명단으로 받게 한다
    — 보관 시간(장 밖 가격 30분·일봉 3시간)이 남아 새 종목 칸이 빠지거나 5D·20D 가 비지 않게. 옛 값은 받기에 실패할 때 쓰도록 남긴다"""
    want = frozenset(codes)
    with Q_LOCK:
        for name, store in (("q", QUOTES), ("h", HIST)):
            if ASKED.get((name, idx)) != want:
                ASKED[(name, idx)] = want
                if idx in store: store[idx] = (0.0, store[idx][1])


# ---------------------------------------------------------------- 실시간 (11-06)
# 사용자 「지도쪽에 코스피 코스닥이 실시간으로 안변하는데」 · 「토스쪽에서 받는값으로 실시간갱신되도록」 → 토스 한도 확인 뒤 「진행해」.
# 화면이 한국 지도를 보는 동안 · 국내 장 시간(_kr_open)에만. 화면은 지도 전용 실시간 줄 GET /kmap/ticks 를 이어 받는다 — /trades 와 따로다
# (검토 지적: /trades 를 부르면 market 의 네이버 2초·구글·Finnhub 수집이 깨어나 네이버 부하가 늘고, 지도 값이 /trades 를 받는 다른 화면에도 갔다).
#  ① 지도 종목을 시가총액 큰 순으로 토스 국내 실시간 연결에 더한다 — toss.kr_wanted 가 live_syms() 를 읽어 테이프·차트 다음 남는 자리(연결당 100)에.
#     체결마다(종목당 1초 묶음), 호출 한도 밖. 지도 때문에 받는 종목의 체결은 toss._send_kr 가 push() 로 넘긴다.
#  ② 실시간 연결로 받는 중이 아닌 지도 종목(toss.kr_live_codes 밖)은 토스 현재가(한 번에 200종목, MARKET_DATA 묶음)를 REST_EVERY 초마다
#     — 지도 하나에 3초에 1번(초당 0.33번, 한도 15의 약 2%). 오늘 체결이고 가격·시각이 바뀐 것만 push().
#  /kmap 은 토스에서 받은 오늘 값이 있으면 그 가격으로 1D·5D·20D 를 셈한다(네이버 값과 번갈아 보이지 않게 — NXT 장전·장후엔 둘이 다르다).
#  화면이 체결로 칸을 고칠 때 쓸 오늘 기준 종가(b1·b5·b20)와 그 가격의 체결 시각(t)도 같이 준다. 네이버 10초 보관 값은 전일 종가·예비로 그대로.
#  market 은 불러오지 않는다(맨 위 까닭). 현재가 조회 스레드는 market 이 있을 때(NAS)만 띄운다 — PC 시험에서 토스를 불러 NAS 토큰을 죽이지 않게. 시험할 때는 TOSS_THREADS=0.
VIEW_TTL, REST_EVERY, REST_BATCH, TICK_MAX, TICK_GATHER = 30, 3.0, 200, 6000, 0.25
THREADS = os.getenv("TOSS_THREADS", "1") != "0"
LIVE = {"views": {}, "syms": {}, "merged": ((), 0.0, []), "thread": None, "state": "쉬는 중", "polls": 0, "rows": 0, "fails": 0, "error": "",
        "rest_syms": 0, "last": {}, "tick_seen": 0.0, "ok_at": 0.0}  # ok_at: 현재가 조회가 마지막으로 성공한 때 (토스 값을 믿어도 되나 — /kmap)
LIVE_LOCK = threading.Lock()
TICKS = {"seq": 0, "rows": [], "waiting": 0}  # 지도 전용 줄: (번호, Yahoo 꼴, 가격, 체결 시각 ms, 출처) — 번호는 1씩 늘어 앞에서만 잘린다
TICK_COND = threading.Condition()
TOSS_LAST = {}  # 코드 6자리 -> (가격, 체결 시각 ms) — 토스에서 받은 마지막 값 (/kmap 은 오늘 것만 쓴다)


def _today():
    return datetime.now(KST).strftime("%Y-%m-%d")


def _ms_day(ms):
    """체결 시각(ms) → 서울 날짜 'YYYY-MM-DD' (없으면 '')"""
    return datetime.fromtimestamp(ms / 1000, KST).strftime("%Y-%m-%d") if ms else ""


def _viewing():
    """지금 화면이 보고 있는 지도들 (VIEW_TTL 초 안에 /kmap 이나 /kmap/ticks 를 부른 것)"""
    now = time.time()
    return tuple(sorted(idx for idx, at in list(LIVE["views"].items()) if now - at < VIEW_TTL))


def _receiving():
    """지도 전용 실시간 줄(/kmap/ticks)을 이어 받는 화면이 있나 (VIEW_TTL 초 안) — 없으면 토스 실시간 연결·현재가 조회를 쓰지 않는다
    (재시작 뒤 새로 고치지 않은 옛 화면은 /kmap 만 부르고 줄은 안 받는다 — 검토 지적)"""
    return time.time() - LIVE["tick_seen"] < VIEW_TTL


def live_syms():
    """토스 국내 실시간 연결에 더할 지도 종목 — Yahoo 꼴(005930.KS), 시가총액 큰 순. 보는 지도·받는 화면이 없거나 장 밖이면 빈 목록.
    toss.kr_wanted 가 1초에 한 번 부르고, 같은 1초 안에는 기억한 것을 준다"""
    if not (_kr_open() and _receiving()): return []
    views = _viewing()
    key, at, out = LIVE["merged"]
    if key == views and time.time() - at < 1.0: return out
    pairs = [p for idx in views for p in LIVE["syms"].get(idx) or []]
    out = [sym for _, sym in sorted(pairs, key=lambda p: -p[0])]
    LIVE["merged"] = (views, time.time(), out)
    return out


def _rest_want():
    """현재가로 조회할 지도 종목 {코드 6자리: Yahoo 꼴} — 실시간 연결에 구독돼 받는 중인 종목은 뺀다 (연결이 조용하거나 끊겼으면 kr_live_codes 가 비어 전부)"""
    try: ws = toss.kr_live_codes()
    except Exception: ws = set()
    out = {}
    for idx in _viewing():
        for _, sym in LIVE["syms"].get(idx) or []:
            if sym[:6] not in ws: out[sym[:6]] = sym
    return out


def push(rows):
    """지도 칸 값을 지도 전용 줄에 넣는다 — toss._send_kr(실시간 체결)·_rest_loop(현재가)가 부른다. rows: (Yahoo 꼴, 가격, 체결 시각 ms, 수량, 출처).
    오늘 체결 값은 TOSS_LAST 에도 남긴다(/kmap 이 그 가격으로 셈한다)"""
    if not rows: return
    today = _today()
    with TICK_COND:
        for r in rows:
            sym, price, ms = r[0], r[1], r[2]
            TICKS["seq"] += 1
            TICKS["rows"].append((TICKS["seq"], sym, price, ms, r[4] if len(r) > 4 else "t"))
            old = TOSS_LAST.get(sym[:6])
            if ms and _ms_day(ms) == today and (not old or ms >= old[1]): TOSS_LAST[sym[:6]] = (price, ms)  # 늦게 끝난 현재가 조회(옛 시각)가 새 체결을 덮지 않게
        if len(TICKS["rows"]) > TICK_MAX: del TICKS["rows"][:TICK_MAX // 2]
        if len(TOSS_LAST) > 3000: TOSS_LAST.clear()
        TICK_COND.notify_all()


def _rest_once():
    """현재가 한 바퀴: 오늘 체결이고 가격이나 체결 시각이 달라진 것만 지도 전용 줄에 넣는다(push) — 넣은 줄 [(Yahoo 꼴, 가격, 시각 ms, 수량 0, 't')] 을 돌려준다.
    오늘 체결이 아직 없는 종목(어제 값)은 보내지 않는다. 묶음(200종목)마다 받는 대로 넣고 그 묶음의 기록(LIVE['last'])만 고친다
    — 뒤 묶음이 실패해도 앞 묶음 값은 이미 넣었고, 실패한 묶음은 다음 바퀴에 다시 본다 (검토 지적 두 번)"""
    want, out, today = _rest_want(), [], _today()
    codes = list(want)
    LIVE["rest_syms"] = len(codes)
    for i in range(0, len(codes), REST_BATCH):
        rows, seen = [], {}
        for p in toss.get("/api/v1/prices", {"symbols": ",".join(codes[i:i + REST_BATCH])}) or []:
            if not isinstance(p, dict): continue
            code, price, ms = str(p.get("symbol") or ""), _num(p.get("lastPrice")), toss.iso_ms(p.get("timestamp"))
            if code not in want or not price > 0 or not ms or _ms_day(ms) != today or LIVE["last"].get(code) == (price, ms): continue
            seen[code] = (price, ms)
            rows.append((want[code], price, ms, 0, "t"))
        push(rows)
        LIVE["last"].update(seen)
        out += rows
    if len(LIVE["last"]) > 2000: LIVE["last"].clear()
    return out


def _rest_loop():
    """한국 지도를 보는 동안 REST_EVERY 초마다 _rest_once → push. 지도 전용 줄을 받는 화면이 없으면 부르지 않고 기다린다.
    보는 지도가 VIEW_TTL 초 동안 없거나 장이 닫히면 멈춘다. 실패하면 6·12·24·48·60초 쉬었다가 다시 (토스 쪽 429·연결 실패는 toss.get 이 먼저 다룬다)"""
    while True:
        with LIVE_LOCK:
            if not (_viewing() and _kr_open()):
                LIVE.update(thread=None, state="쉬는 중", rest_syms=0)
                return
        t0, gap = time.time(), REST_EVERY
        try:
            if not (toss.conf("toss_client_id") and toss.conf("toss_client_secret")):
                LIVE["state"], gap = "쉬는 중 (토스 열쇠 없음)", 10.0
            elif not _receiving():
                LIVE.update(state="쉬는 중 (지도 실시간 줄을 받는 화면 없음)", rest_syms=0)
            else:
                rows = _rest_once()  # 묶음마다 지도 줄에 넣는다
                LIVE.update(state="받는 중" if LIVE["rest_syms"] else "쉬는 중 (모두 실시간 연결로 받음)", polls=LIVE["polls"] + 1, rows=LIVE["rows"] + len(rows), fails=0, ok_at=time.time())
        except Exception as e:
            LIVE["fails"] += 1
            LIVE.update(state="다시 해 보는 중", error=time.strftime("%H:%M:%S") + " " + type(e).__name__ + ": " + str(getattr(e, "message", "") or e)[:120])
            if LIVE["fails"] in (1, 5): print("[kr_map] 토스 현재가 실패:", LIVE["error"], flush=True)
            gap = min(60.0, REST_EVERY * 2 ** min(LIVE["fails"], 5))
        time.sleep(max(0.5, gap - (time.time() - t0)))


def _rest_thread_locked():
    """(LIVE_LOCK 안에서 부른다) 현재가 조회 스레드가 없고 띄울 때면 새 스레드를 만들어 돌려준다 — 시작은 잠금 밖에서 _start_rest 로.
    market 이 없으면(PC 시험) 띄우지 않는다"""
    if not (THREADS and LIVE["thread"] is None and _kr_open() and _viewing() and "market" in sys.modules): return None
    th = LIVE["thread"] = threading.Thread(target=_rest_loop, daemon=True, name="kmap-rest")
    return th


def _start_rest(th):
    if th is None: return
    try: th.start()
    except RuntimeError as e:  # 스레드를 못 띄우면 다음 /kmap 때 다시
        with LIVE_LOCK: LIVE["thread"] = None
        LIVE["error"] = "스레드 시작 실패: " + str(e)[:80]


def _note_view(idx, stocks, tail):
    """화면이 이 지도를 보고 있다 — 종목 목록(시가총액 순)을 기억하고, 장중이면 현재가 조회를 띄운다 (이미 돌고 있으면 그대로)"""
    with LIVE_LOCK:
        LIVE["views"][idx] = time.time()
        LIVE["syms"][idx] = [(s["cap"], s["sym"] + tail) for s in stocks]
        th = _rest_thread_locked()
    _start_rest(th)


def _live_info(stocks):
    """화면 상태 줄·점검용: 이 종목들 가운데 토스 실시간 연결로 받는 수 · 현재가 조회 상태 · 지도 전용 줄을 받는 화면이 있나"""
    try: ws = toss.kr_live_codes()
    except Exception: ws = set()
    return {"ws": sum(1 for s in stocks if s["sym"] in ws), "rest": LIVE["state"], "rest_syms": LIVE["rest_syms"], "every": REST_EVERY,
            "polls": LIVE["polls"], "fails": LIVE["fails"], "error": LIVE["error"], "receiving": _receiving()}


@router.get("/kmap")
def get_kmap(idx: str = "k200"):
    """한국 지도 자료. rows: sym(종목코드)·name·sector·ind·cands(업종 후보: 대분류·중분류·종목 수·시가총액 합)·w(지도 종목 시가총액 합 안 비중 %)·cap·price·d1·d5·d20
    basis: 명단이 실제 구성 종목인지(kind real — 출처·기준일·운용사 명단 수 listed·그린 수 n) 시가총액 근사인지(kind approx — 까닭 why)"""
    if idx not in INDEXES: idx = "k200"
    mkt, n, label, tail = INDEXES[idx]
    ensure_sectors()
    ensure_cons(idx)  # 실제 구성 종목 (운용사 ETF 구성 종목 — 못 받으면 받아 둔 명단, 그것도 없으면 시가총액 근사)
    head = {"idx": idx, "label": label, "n": n, "building": SECT["busy"], "progress": SECT["progress"], "error": SECT["error"]}
    if not SECT["data"]: return dict(head, rows=[], ts=0)
    real = cons_of(idx)
    stocks = pick(idx, real)
    _note_view(idx, stocks, tail)  # 장중 실시간 (11-06): 토스 실시간 연결에 더할 종목 · 현재가 조회
    codes = [s["sym"] for s in stocks]
    _fresh_if_changed(idx, codes)
    q_at, quotes = _cached(QUOTES, idx, 10 if _kr_open() else 1800, lambda: naver_quotes(codes))
    _, hist = _cached(HIST, idx, 3 * 3600, lambda: yahoo_daily([c + tail for c in codes]))
    quotes, hist = quotes or {}, hist or {}
    total = sum(s["cap"] for s in stocks) or 1.0
    today, live, receiving = _today(), _kr_open(), _receiving()
    try: ws = toss.kr_live_codes()
    except Exception: ws = set()
    rest_ok = time.time() - LIVE["ok_at"] < 15  # 현재가 조회가 15초 안에 성공했다
    rows = []
    for s in stocks:
        q = quotes.get(s["sym"]) or ()
        price, d1, day, prev_x, naver_ms = (tuple(q) + (None, None, "", None, 0)[len(q):])[:5]  # (옛 보관 값은 3칸)
        series = hist.get(s["sym"] + tail) or []
        # 오늘 기준 전일 종가 (11-06): 네이버 마지막 거래일이 오늘이면 가격 − 전일 대비 금액(없으면 가격÷(1+1D)), 오늘 거래가 아직 없으면(장 전) 그 가격이 곧 전일 종가
        if price and day == today: prev = prev_x or (price / (1 + d1 / 100) if d1 is not None and d1 > -100 else None)
        else: prev = price or None
        base = [c for d, c in series if d < today]  # 오늘을 뺀 앞날 종가들 — 오늘 기준 5D·20D (화면이 체결로 칸을 고칠 때도)
        tl, t, ref = TOSS_LAST.get(s["sym"]), naver_ms or 0, day
        # 토스 값은 지금 살아 있을 때만 쓴다 (11-06 검토: 토스가 멈추거나 받는 화면이 없으면 그날 마지막 토스 값으로 굳었다) —
        # 장 시간 · 지도 줄을 받는 화면 있음 · 그 종목이 실시간 연결로 받는 중이거나 현재가 조회가 방금 성공 · 오늘 체결 · 네이버 마지막 체결보다 새것
        if tl and prev and live and receiving and (s["sym"] in ws or rest_ok) and _ms_day(tl[1]) == today and tl[1] >= (naver_ms or 0):
            price, t = tl[0], tl[1]
        if live and price and prev:  # 장중(평일 08~20시)엔 모든 칸을 오늘 기준으로 — 장 전 08~09시에 오늘 체결이 없는 칸은 0.00% (어제 등락과 섞이지 않게, 검토 지적)
            d1, ref = (price / prev - 1) * 100, today
        closes = [c for d, c in series if not ref or d < ref]  # 기준일(가격의 거래일)을 뺀 앞날 종가들
        chg = lambda k: round((price / closes[-k] - 1) * 100, 2) if price and len(closes) >= k and closes[-k] else None
        rows.append({**{k: s[k] for k in ("sym", "name", "sector", "ind", "cands", "cap")}, "w": round(s["cap"] / total * 100, 4),
                     "price": price, "d1": None if d1 is None else round(d1, 2), "d5": chg(5), "d20": chg(20),
                     "b1": prev, "b5": base[-5] if len(base) >= 5 and base[-5] else None, "b20": base[-20] if len(base) >= 20 and base[-20] else None, "t": t})
    return dict(head, rows=rows, ts=q_at, sectors_ts=SECT["data"].get("ts"), live=_kr_open(), toss=_live_info(stocks), basis=_basis(idx, real, stocks))


@router.get("/kmap/ticks")
def get_kmap_ticks(after: int = 0, idx: str = "", leave: str = ""):
    """한국 지도 전용 실시간 줄 (11-06): after 번호 뒤에 들어온 지도 값을 준다(idx 를 주면 그 지도 종목만). 새 값이 없으면 20초까지 기다린다(화면은 받자마자 다시 부른다).
    /trades 와 따로라 market 수집(네이버 2초·구글·Finnhub)을 깨우지 않고, 지도 값이 /trades 를 받는 다른 화면에 가지 않는다.
    부르는 동안이 '받는 화면이 있음'(토스 실시간 연결·현재가 조회를 쓰는 조건)이다. leave: 방금 떠난 지도 — 30초 기다리지 않고 바로 뺀다(실시간 연결 자리·현재가 조회를 비움).
    rows: [Yahoo 꼴, 가격, 체결 시각 ms, 출처]"""
    now = time.time()
    with LIVE_LOCK:
        LIVE["tick_seen"] = now
        if leave in INDEXES and leave != idx: LIVE["views"].pop(leave, None)  # 다른 기기가 그 지도를 보고 있으면 그쪽이 10초 안에 다시 넣는다
        if idx in INDEXES and idx in LIVE["syms"]: LIVE["views"][idx] = now  # 보는 중 (10초마다 오는 /kmap 이 늦어도 끊기지 않게)
        th = _rest_thread_locked()
    _start_rest(th)
    with TICK_COND:
        if after <= 0 or after > TICKS["seq"] or TICKS["seq"] - after > TICK_MAX // 2: after = TICKS["seq"]  # 처음이거나, 서버가 다시 켜졌거나, 너무 밀렸으면 지금부터
        end = now + (20 if TICKS["waiting"] < 8 else 1)  # 기다리는 화면이 너무 많으면 오래 붙잡지 않는다 (일꾼이 모자라지 않게 — /trades 와 같은 방식)
        TICKS["waiting"] += 1
        try:
            while TICKS["seq"] <= after and time.time() < end: TICK_COND.wait(timeout=max(0.05, end - time.time()))
        finally: TICKS["waiting"] -= 1
        fresh = TICKS["seq"] > after
    if fresh: time.sleep(TICK_GATHER)  # 잇달아 오는 값을 조금 모아 한 번에 (칸 그리기는 50ms 묶음이라 0.25초면 충분)
    with TICK_COND:
        first = TICKS["rows"][0][0] if TICKS["rows"] else 0
        rows = TICKS["rows"][max(0, after + 1 - first):][:3000] if TICKS["rows"] else []
    seq = rows[-1][0] if rows else after  # 거르기 전 마지막 번호 — 거른 줄도 받은 것으로 친다
    if idx in INDEXES: rows = [r for r in rows if r[1].endswith(INDEXES[idx][3])]  # 고른 지도(.KS 코스피 · .KQ 코스닥) 종목만 (두 기기가 다른 지도를 볼 때)
    return {"seq": seq, "rows": [list(r[1:]) for r in rows]}


@router.get("/kmap/live")
def get_kmap_live():
    """실시간 점검용 (11-06): 보는 지도 · 장 시간 · 지도 종목 가운데 토스 실시간 연결로 받는 수 · 현재가 조회 상태 · 지도 전용 줄 (토스를 부르지 않는다)"""
    views = _viewing()
    stocks = [{"sym": sym[:6]} for idx in views for _, sym in LIVE["syms"].get(idx) or []]
    return {"viewing": list(views), "open": _kr_open(), "map_syms": len(stocks), "rows_sent": LIVE["rows"],
            "ticks": {"seq": TICKS["seq"], "kept": len(TICKS["rows"]), "waiting": TICKS["waiting"], "toss_today": sum(1 for p, ms in list(TOSS_LAST.values()) if _ms_day(ms) == _today())},
            **_live_info(stocks)}


@router.get("/kmap/sectors")
def get_kmap_sectors():
    """업종 자료 점검용: 섹터 수·종목 수·여러 섹터에 든 종목 수 (대표 업종 고르는 규칙을 손볼 때 본다)"""
    ensure_sectors()
    data = SECT["data"]
    if not data: return {"building": SECT["busy"], "progress": SECT["progress"], "error": SECT["error"]}
    secs, members = data["sectors"], data["members"]
    multi = [len(m["d1"]) for m in members.values()]
    return {"ts": data.get("ts"), "sectors": {"depth0": sum(1 for s in secs.values() if s["depth"] == 0), "depth1": sum(1 for s in secs.values() if s["depth"] == 1),
            "depth2": sum(1 for s in secs.values() if s["depth"] == 2)}, "members": len(members), "universe": {k: len(v) for k, v in data["universe"].items()},
            "extra_caps": len(data.get("extra_caps") or {}), "d1_per_stock": {str(k): multi.count(k) for k in sorted(set(multi))},
            "top_depth0": sorted(([s["name"], s["n"], round(s["cap"])] for s in secs.values() if s["depth"] == 0), key=lambda x: -x[2])[:30],
            "building": SECT["busy"], "error": SECT["error"]}
