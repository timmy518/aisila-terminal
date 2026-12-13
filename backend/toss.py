"""토스증권 Open API — 2026-10-27 사용자: "토스증권 api발급했어 국내와 해외 모든 시세가 조회된다하니 알아보고 각 실시간 시세라인에 추가할수있는지도 검토해봐",
"키는 니가 api넣는칸을 따로 만들어줘 그럼 넣을게", "초당10초의 호출제한이 있다는말이 있는데 그것도 확인해서 맞게 설계해봐".

열쇠 넣는 칸 + 연결 시험 + 호출 한도 지키기 (10-27 05시), 그리고 시세 줄 두 갈래 (10-27 사용자 "그렇게 해서 진행해"):
  ① 국내 종목 실시간 체결 — 웹소켓 trade:kr 로 체결마다 받아 시세 합류 줄(streaming.trades._emit, 출처 't')에. 화면이 보는 국내 종목(streaming.trades._watched — 시장 탭 국내 체결 테이프 40종목·차트·리서치 탭)을 먼저, 남는 자리에 지도 탭 한국 지도(kr_map.live_syms). 네이버 2초 조회는 그대로 둔다(예비).
     11-06(사용자 「토스쪽에서 받는값으로 실시간갱신」 → 한도 확인 뒤 「진행해」): 지도 탭 한국 지도를 보는 동안엔 남는 자리에 지도 종목도(시가총액 큰 순, kr_map.live_syms).
     지도 때문에만 받는 종목의 체결은 kr_map.push(지도 전용 줄 /api/mkt/kmap/ticks)로 — 시세 합류 줄·다른 화면·market 수집(네이버 2초 등)에는 영향 없음.
  ② 미국 — 데이마켓(한국 낮, Yahoo·구글에 값이 없음)에는 늘, 프리·정규·애프터에는 Yahoo가 끊겼을 때만 토스로 채워 yahoo_relay 의 같은 자리에 넣는다.
아끼기 (10-27 사용자 "토스 api도 한도가있는만큼 로직상 아낄수있는부분은 아낄수있게 설계해둬 · 미국본장이나 코인같은경우는 대체안이 존재하긴하잖아 ·
그렇지만 그 대체안이랑 같이써도 호출한도가 충분하면 같이써도 무방하긴해"):
  - 대체안이 없는 곳에만 늘 쓴다: 국내 종목 체결(네이버는 2초 조회뿐) · 미국 데이마켓. 미국 프리·정규·애프터는 Yahoo(NAS 대신 받기)·Finnhub·구글이 있으니
    Yahoo가 받는 동안엔 토스를 부르지 않는다. Yahoo가 끊기면 구글(5초)보다 먼저 토스를 쓰되, 현재가 묶음을 한도의 절반 넘게 쓰고 있으면 구글에 맡긴다. 코인은 토스에 없다.
  - 호출 한도는 REST 에만 걸린다 → 실시간 값은 웹소켓(한도 밖: 계정당 2연결 × 100종목)으로 먼저 받는다. 국내 1연결, 미국 1연결.
    미국은 차트·시장 목록 > 테이프 40 > 지도 큰 칸 순으로 100종목을 웹소켓에, 나머지만 현재가 조회(200종목씩)로 3초마다 — 지도 503이면 3초에 두 번(초당 0.7번, 한도 15의 5%).
  - 같은 묶음을 한도의 절반 넘게 쓰고 있으면(최근 10초) 조회 간격을 두 배로. 장 운영 시간은 6시간마다(또는 알던 구간이 다 지나면)만 묻는다.
  - 화면이 안 보면(1분) 아무것도 부르지 않고, 웹소켓은 1분 비면 닫는다.
  POST /api/mkt/toss/keys {"name": "toss_client_id" | "toss_client_secret", "value": "…"} → data/settings.json 에 쓴다. 값은 되돌려 주지 않는다. 빈 값 = 지우기
  GET  /api/mkt/toss/status → 열쇠가 들어갔는지 · 토큰 상태 · 묶음별 한도(문서 값 · 응답 머리로 본 값 · 지금 쓰는 간격) · 호출·429 수 · 마지막 오류 (열쇠·토큰 값은 내보내지 않는다)
  POST /api/mkt/toss/test → 토큰을 받고 현재가(005930 삼성전자 · AAPL)와 미국 장 운영 시간(데이마켓 포함)을 한 번씩 물어 결과를 준다

문서(https://openapi.tossinvest.com/openapi-docs/ overview.md · faq.md · latest/openapi.json, 2026-10-27 읽음)에서 지켜야 할 것:
  - 토큰은 클라이언트당 1개만 산다. 새로 받으면 앞의 것이 바로 죽는다(401 token-revoked) → 토큰은 이 서버만 받는다.
    PC나 다른 프로그램에서 같은 열쇠로 토큰을 받으면 서로 죽인다. refresh token 은 없고, 끝나기 전에 같은 주소로 다시 받는다.
  - 허용 IP: 토스증권 WTS 설정 > Open API > 허용 IP 관리에 NAS의 공인 IP(PC와 같다)를 등록해야 한다. 아니면 403 ip-not-allowed (토큰 받기는 access_denied).
  - 호출 한도는 '클라이언트 × API 묶음'마다 초당 횟수다 (묶음 하나에 초당 10회가 아니다 — 묶음마다 다르다, 아래 DOC_LIMIT).
    예고 없이 바뀔 수 있고 지금 값은 응답 머리 X-RateLimit-Limit 로 온다 → 묶음마다 '응답 머리 값(아직 못 봤으면 문서 값)'의 80% 빠르기로 고르게 띄워 부른다.
    X-RateLimit-Remaining 이 1 이하로 내려오면 X-RateLimit-Reset 초만큼 더 쉰다. 429 를 받으면 Retry-After(없으면 1·2·4·8…30초 + 흔들기)만큼 그 묶음을 통째로 멈춘다.
  - 웹소켓(실시간 체결·호가)은 계정당 동시 연결 2개 · 연결당 구독 100건 · 선언 초당 5회 · 180초 안에 텍스트 PING(60초 권장). 연결 중 토큰이 끝나도 끊기지 않는다.
    이 모듈은 하나만 쓴다(①). 다른 하나는 남겨 둔다 — 넘치면 가장 오래된 연결이 밀려난다.
  - 미국 종목 이름은 토스가 점을 쓴다(BRK.B — Yahoo는 BRK-B). 없는 종목은 오류 없이 빠진다 (10-27 실측).
  - 이 모듈은 시세·종목·장 운영 시간 같은 조회(GET)만 부른다. 계좌·주문·조건주문은 부르지 않는다(ALLOWED 밖은 막는다).
  - 데이터 이용 정책(faq): 투자자 본인의 매매 목적에 한해 이용, 비상업이어도 제3자 배포 금지 → 사이트 전체 로그인 뒤에서만 보인다(혼자 쓰는 터미널)."""
import base64
import json
import os
import random
import re
import socket
import ssl
import struct
import sys
import threading
import time
from datetime import datetime

import requests
from fastapi import APIRouter, Body, HTTPException

import secret_vault

router = APIRouter(prefix="/api/mkt/toss")
API = "https://openapi.tossinvest.com"
DATA_DIR = os.getenv("TERMINAL_DATA_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")
KEYS = {"toss_client_id": "토스증권 Open API client_id", "toss_client_secret": "토스증권 Open API client_secret"}
RE_KEY_VALUE = re.compile(r"^[!-~]{0,512}$")  # 보이는 아스키만 (띄어쓰기·줄바꿈 없음)
DDNS_KEY = "nas_ddns"  # 공인 IP 안내용 NAS 주소(DDNS) — 값은 data/settings.json 의 nas_ddns (저장소에 안 올림, 11-06). 비우면 안내에 IP를 안 붙인다

# 문서의 묶음별 초당 한도 (2026-10-27 overview.md Rate Limits). 실제 값은 응답 머리로 덮어쓴다
DOC_LIMIT = {"AUTH": 5, "STOCK": 5, "STOCK_ALL": 1, "STOCK_TRADING_TREND": 10, "MARKET_INFO": 3, "MARKET_DATA": 15, "MARKET_DATA_CHART": 20,
             "RANKING": 5, "MARKET_INDICATOR": 10, "MARKET_INDICATOR_CHART": 5, "SECTOR": 5, "SECTOR_RANKING": 5}
SAFETY = 0.8  # 한도의 80% 빠르기로만
# 부를 수 있는 조회 주소 -> 묶음 (openapi.json 의 'Rate Limits Group'). 계좌·주문·조건주문은 넣지 않는다
ALLOWED = [(re.compile(p), g) for p, g in [
    (r"^/api/v1/(prices|orderbook|trades|price-limits)$", "MARKET_DATA"),
    (r"^/api/v1/candles$", "MARKET_DATA_CHART"),
    (r"^/api/v1/stocks$", "STOCK"),
    (r"^/api/v1/stocks/all$", "STOCK_ALL"),
    (r"^/api/v1/stocks/[A-Za-z0-9.\-]{1,20}/warnings$", "STOCK"),
    (r"^/api/v1/stocks/[A-Za-z0-9.\-]{1,20}/(investor-trading|program-trades|short-selling|credit-trades|securities-lending)$", "STOCK_TRADING_TREND"),
    (r"^/api/v1/(exchange-rate|market-calendar/KR|market-calendar/US)$", "MARKET_INFO"),
    (r"^/api/v1/rankings$", "RANKING"),
    (r"^/api/v1/market-indicators/prices$", "MARKET_INDICATOR"),
    (r"^/api/v1/market-indicators/[A-Za-z0-9_]{1,20}/investor-trading$", "MARKET_INDICATOR"),
    (r"^/api/v1/market-indicators/[A-Za-z0-9_]{1,20}/candles$", "MARKET_INDICATOR_CHART"),
    (r"^/api/v1/sectors/rankings$", "SECTOR_RANKING"),
    (r"^/api/v1/sectors(/[A-Za-z0-9_\-]{1,40}(/(stocks|etfs))?)?$", "SECTOR"),
]]

HTTP = requests.Session()
SET_LOCK, TOKEN_LOCK = threading.Lock(), threading.Lock()
TOKEN = {"value": "", "until": 0.0, "issued": 0, "at": 0.0, "fail_at": 0.0, "fail": "", "revoked": 0}
GROUPS = {}  # 묶음 -> {"lock", "next", "pause", "seen", "calls", "hits429", "streak", "last"}
STATE = {"error": "", "settings": (0.0, {})}


def conf(name):
    """비밀 키는 암호화 볼트에서 호출 시점에 복호화, 그 밖 일반 설정은 settings.json(10초 보관)"""
    if secret_vault.is_secret_key(name):
        return secret_vault.get_secret(name)
    at, d = STATE["settings"]
    if time.time() - at > 10:
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f: d = json.load(f)
        except Exception: d = {}
        STATE["settings"] = (time.time(), d)
    return str(d.get(name) or "").strip()


def group(name):
    g = GROUPS.get(name)
    if g is None:
        g = GROUPS.setdefault(name, {"lock": threading.Lock(), "next": 0.0, "pause": 0.0, "seen": 0, "calls": 0, "hits429": 0, "streak": 0, "last": "", "hist": []})
    return g


def usage(name, span=10.0):
    """그 묶음을 최근 span초 동안 한도의 몇 할 썼나 (0~1+). 아끼기 판단에 쓴다"""
    g, now = group(name), time.time()
    with g["lock"]:
        g["hist"] = [t for t in g["hist"] if now - t < span]
        return len(g["hist"]) / span / limit_of(name)


def limit_of(name):
    """지금 지킬 초당 횟수: 응답 머리로 본 값이 있으면 그것, 없으면 문서 값"""
    g = group(name)
    return g["seen"] or DOC_LIMIT.get(name, 1)


def pace(name):
    """그 묶음의 차례를 기다린다: 한도의 80% 빠르기로 고르게 (몰아서 부르지 않는다)"""
    g = group(name)
    with g["lock"]:
        now = time.time()
        start = max(now, g["next"], g["pause"])
        g["next"] = start + 1.0 / (limit_of(name) * SAFETY)
    if start > now: time.sleep(start - now)


def learn(name, res):
    """응답 머리에서 한도를 배우고, 남은 몫이 바닥이면 쉬고, 429면 묶음을 멈춘다"""
    g, h = group(name), res.headers
    try:
        lim = float(h.get("X-RateLimit-Limit") or 0)
        if lim > 0: g["seen"] = lim
    except ValueError: pass
    with g["lock"]:
        now = time.time()
        if res.status_code == 429:
            g["hits429"] += 1; g["streak"] += 1
            try: wait = float(h.get("Retry-After") or 0)
            except ValueError: wait = 0
            if wait <= 0: wait = min(30, 2 ** (g["streak"] - 1))
            g["pause"] = max(g["pause"], now + wait + random.uniform(0, 0.3))
            g["last"] = f"{time.strftime('%H:%M:%S')} 429 → {wait:.1f}초 멈춤"
            return
        g["streak"] = 0
        try:
            left, reset = float(h.get("X-RateLimit-Remaining") or 99), float(h.get("X-RateLimit-Reset") or 0)
            if left <= 1 and reset > 0: g["pause"] = max(g["pause"], now + reset)
        except ValueError: pass


def token(force=False):
    """토큰 (이 서버만 받는다 — 클라이언트당 1개라 새로 받으면 앞의 것이 죽는다). 끝나기 2분 전에 다시 받는다"""
    with TOKEN_LOCK:
        now = time.time()
        if not force and TOKEN["value"] and now < TOKEN["until"] - 120: return TOKEN["value"]
        cid, secret = conf("toss_client_id"), conf("toss_client_secret")
        if not cid or not secret: raise TossError("keys", "no-keys", "열쇠가 없습니다 — 설정 창의 '토스증권 Open API' 칸에 client_id·client_secret 을 넣으세요")
        if TOKEN["fail_at"] and now - TOKEN["fail_at"] < 60: raise TossError("token", "wait", f"토큰 받기가 1분 안에 실패해 잠시 쉽니다: {TOKEN['fail']}")
        if TOKEN["at"] and now - TOKEN["at"] < 10: raise TossError("token", "wait", "토큰을 10초 안에 다시 받지 않습니다 (서로 죽이는 것을 막으려고)")
        pace("AUTH")
        TOKEN["at"] = time.time()
        try: res = HTTP.post(API + "/oauth2/token", data={"grant_type": "client_credentials", "client_id": cid, "client_secret": secret}, timeout=15)
        except requests.RequestException as e:
            TOKEN.update(fail_at=time.time(), fail=f"연결 실패 ({type(e).__name__})")
            raise TossError("token", "network", TOKEN["fail"])
        learn("AUTH", res)
        body = safe_json(res)
        if res.status_code != 200 or not body.get("access_token"):
            err = body.get("error")  # OAuth2 꼴 {"error": "invalid_client", "error_description": …} 또는 공통 꼴 {"error": {"code", "message"}}
            if isinstance(err, dict): code, desc = str(err.get("code") or res.status_code), str(err.get("message") or "")[:160]
            else: code, desc = str(err or res.status_code), str(body.get("error_description") or "")[:160]
            TOKEN.update(value="", until=0.0, fail_at=time.time(), fail=f"{res.status_code} {code} {desc}".strip())
            raise TossError("token", code, TOKEN["fail"], hint(res.status_code, code, desc))
        TOKEN.update(value=body["access_token"], until=time.time() + float(body.get("expires_in") or 3600), issued=TOKEN["issued"] + 1, fail_at=0.0, fail="")
        return TOKEN["value"]


class TossError(Exception):
    def __init__(self, step, code, message, tip=""):
        super().__init__(message)
        self.step, self.code, self.message, self.tip = step, code, message, tip


def safe_json(res):
    try:
        body = res.json()
        return body if isinstance(body, dict) else {}
    except ValueError: return {}


def public_ip():
    """허용 IP 안내에 붙일 NAS 공인 IP — settings.json 의 nas_ddns(NAS 주소)를 풀어서. 비었거나 못 풀면 빈 글"""
    host = conf(DDNS_KEY)
    if not host: return ""
    try: return socket.gethostbyname(host)
    except (OSError, UnicodeError): return ""


def hint(status, code, desc=""):
    """오류 → 사용자가 할 일 한 줄"""
    if code == "edge-blocked" and status == 403: return "앞단에서 막힌 요청입니다 — 열쇠 칸에 발급받은 값이 아닌 다른 글이 들어가지 않았는지 확인하세요"
    if code in ("ip-not-allowed", "access_denied") or (status == 403 and code != "forbidden"):
        ip = public_ip()
        return f"허용 IP 미등록일 가능성이 큽니다: 토스증권 WTS 설정 > Open API > 허용 IP 관리에 NAS 공인 IP{f' {ip}' if ip else ''} 를 등록하세요 (PC와 같은 IP)"
    if code == "invalid_client": return f"client_id·client_secret 이 맞지 않습니다 ({desc or '어느 쪽인지 모름'}) — WTS 화면의 복사 단추로 다시 넣으세요"
    if code == "invalid_request": return "요청 형식 문제 — 열쇠 칸이 비었는지 확인하세요"
    if code == "token-revoked": return "다른 곳에서 같은 열쇠로 토큰을 새로 받았습니다 — PC·다른 프로그램에서 같은 열쇠를 쓰지 마세요 (토큰은 클라이언트당 1개)"
    if code in ("rate-limit-exceeded", "edge-rate-limit-exceeded"): return "호출 한도를 넘었습니다 — 잠시 멈췄다가 이어서 부릅니다"
    if code == "maintenance": return "토스증권 시스템 점검 중"
    return ""


def get(path, params=None, retry=True):
    """조회 한 번 (허용된 GET 주소만). 묶음 빠르기를 지키고, 토큰이 끝났거나 죽었으면 한 번만 다시 받아 다시 부른다. 성공하면 result 를 준다"""
    name = next((g for rx, g in ALLOWED if rx.match(path)), None)
    if name is None: raise TossError("call", "not-allowed", f"이 모듈은 {path} 를 부르지 않습니다 (시세·종목 조회만)")
    pace(name)  # 차례를 먼저 기다린 뒤 토큰을 쥔다 — 429 로 오래 멈춘 동안 낡은 토큰을 쥐고 있지 않게 (11-06)
    tok = token()
    g = group(name); g["calls"] += 1
    with g["lock"]:
        g["hist"].append(time.time())
        if len(g["hist"]) > 400: del g["hist"][:200]
    try: res = HTTP.get(API + path, params=params or {}, headers={"Authorization": "Bearer " + tok}, timeout=15)
    except requests.RequestException as e: raise TossError("call", "network", f"{path}: 연결 실패 ({type(e).__name__})")
    learn(name, res)
    body = safe_json(res)
    if res.status_code == 200: return body.get("result")
    err = body.get("error") if isinstance(body.get("error"), dict) else {}
    code, msg = str(err.get("code") or res.status_code), str(err.get("message") or "")[:160]
    if res.status_code == 401 and code in ("expired-token", "invalid-token", "token-revoked") and retry:
        if code == "token-revoked": TOKEN["revoked"] += 1
        with TOKEN_LOCK:  # 이 요청이 쓴 토큰일 때만 지운다 — 다른 스레드가 이미 새로 받았으면 그대로 쓴다 (11-06: 지우면 10초 동안 REST 가 모두 실패했다)
            if TOKEN["value"] == tok: TOKEN.update(value="", until=0.0)
        return get(path, params, retry=False)
    if res.status_code == 429 and retry:
        return get(path, params, retry=False)  # pace()가 Retry-After 만큼 기다린 뒤 한 번 더
    STATE["error"] = f"{time.strftime('%H:%M:%S')} {path} {res.status_code} {code} {msg}".strip()
    raise TossError("call", code, f"{res.status_code} {code} {msg}".strip(), hint(res.status_code, code))


def iso_ms(text):
    """'2026-10-27T05:29:14.000+09:00' → ms (못 읽으면 0)"""
    try: return int(datetime.fromisoformat(str(text)).timestamp() * 1000)
    except (TypeError, ValueError): return 0


def stamp(e):
    return time.strftime("%H:%M:%S") + " " + type(e).__name__ + ": " + str(getattr(e, "message", "") or e)[:120]


# ---------------------------------------------------------------- 실시간 체결 (웹소켓 — 호출 한도 밖) · 국내 trade:kr 1연결 · 미국 trade:us 1연결 (계정당 2개가 끝)
# 국내: 화면이 보는 국내 종목(streaming.trades._watched — 시장 탭 국내 체결 테이프 40종목·차트·리서치 탭)을, 남는 자리에 한국 지도(kr_map.live_syms)를 체결마다 시세 합류 줄에 (streaming.trades._emit, 출처 't').
#   네이버 2초 조회(출처 'n')는 그대로 둔다: 화면은 종목마다 시각이 가장 새로운 값만 쓰므로 겹쳐도 되고, 토스가 끊기면 네이버가 이어 준다. 국내 장(평일 08~20시)일 때만
#   + 한국 지도를 보는 동안(11-06) 지도 종목을 시가총액 큰 순으로 남는 자리에 (테이프·차트가 먼저 — kr_wanted). 지도 때문에만 받는 종목의 체결은
#     시세 합류 줄이 아니라 kr_map.push(지도 전용 줄)로 보낸다(_send_kr) — /trades 를 받는 다른 화면에 가지 않고, market 수집도 깨우지 않는다.
#     서버가 구독을 확정한 코드(SUBS)와 보낸 선언(DECL)이 겹치는 것만 '실시간 연결로 받는 중' — 지도의 토스 현재가 조회(kr_map._rest_loop)는 그 종목을 건너뛴다
# 미국: us_loop 이 고른 100종목만 (데이마켓, 또는 Yahoo가 끊긴 동안) → yahoo_relay.inject
# 볼 종목이 1분 동안 없으면 닫는다 (연결 자리를 비워 둔다)
WS_HOST, WS_PATH, WS_MAX, WS_IDLE, WS_PING = "openapi-ws.tossinvest.com", "/ws/v1", 100, 60, 60
RE_KR = re.compile(r"^[0-9A-Z]{6}\.(KS|KQ)$")  # 국내 종목코드: 숫자 6자리, 또는 영문이 섞인 6자리(0126Z0 — 토스 문서 '숫자 또는 영문·숫자 조합', 11-06 넓힘)
STREAMS = {kind: {"state": "쉬는 중", "codes": 0, "subscribed": 0, "rejected": {}, "msgs": 0, "trades": 0, "connects": 0, "error": "", "last_trade": 0.0} for kind in ("kr", "us")}
SUBS = {"kr": set(), "us": set()}  # 서버가 구독을 확정한 코드 (선언 ack 의 subscribed, 'trade:kr:005930' → '005930') — 연결이 닫히면 비운다 (11-06)
DECL = {"kr": set(), "us": set()}  # 마지막으로 보낸 선언의 코드 (11-06) — 보냄~확인 사이나 선언이 실패한 동안 빠진 종목은 현재가 조회가 메운다
KR_ROUTE = {"watch": set(), "map": set()}  # kr_wanted 가 고른 국내 코드의 출처: 화면(테이프·차트) · 한국 지도 — 체결을 넘길 곳을 가른다 (_send_kr, 11-06)
KR_LIVE_QUIET = 30  # 국내 연결에서 이 초 동안 체결이 없으면 '조용함'으로 보고 지도는 그 종목도 현재가로 조회한다 (11-06)
STREAM = STREAMS["kr"]
CHANNEL = {"kr": "trade:kr", "us": "trade:us"}


class WS:
    """토스 웹소켓 (표준 라이브러리만 — 연결할 때 Authorization 머리를 붙여야 해서 atlas.WebSocket 을 못 쓴다). 압축은 청하지 않는다"""

    def __init__(self, tok, timeout=15):
        raw = socket.create_connection((WS_HOST, 443), timeout=timeout)
        self.sock = ssl.create_default_context().wrap_socket(raw, server_hostname=WS_HOST)
        key = base64.b64encode(os.urandom(16)).decode()
        head = ("GET " + WS_PATH + " HTTP/1.1\r\nHost: " + WS_HOST + "\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: " + key
                + "\r\nSec-WebSocket-Version: 13\r\nAuthorization: Bearer " + tok + "\r\n\r\n")
        self.sock.sendall(head.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk: raise ConnectionError("연결하다 끊김")
            buf += chunk
            if len(buf) > 65536: raise ConnectionError("연결 응답이 너무 김")
        top, _, self.buf = buf.partition(b"\r\n\r\n")
        line = top.split(b"\r\n", 1)[0].decode("latin-1")
        if " 101" not in line:
            self.sock.close()
            code = line.split(" ")[1] if line.count(" ") >= 1 else "?"
            raise TossError("stream", code, "웹소켓 연결 거절: " + line[:60], hint(int(code) if code.isdigit() else 0, "ip-not-allowed" if code == "403" else "invalid-token" if code == "401" else ""))
        self.sock.settimeout(2)
        self.parts, self.lock = [], threading.Lock()

    def send(self, data, opcode=1):
        if isinstance(data, str): data = data.encode()
        n, mask = len(data), os.urandom(4)
        size = bytes([0x80 | n]) if n < 126 else bytes([0x80 | 126]) + struct.pack(">H", n) if n < 65536 else bytes([0x80 | 127]) + struct.pack(">Q", n)
        with self.lock: self.sock.sendall(bytes([0x80 | opcode]) + size + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def _frame(self):
        b = self.buf
        if len(b) < 2: return None
        n, i = b[1] & 0x7F, 2
        if n == 126:
            if len(b) < 4: return None
            n, i = struct.unpack(">H", b[2:4])[0], 4
        elif n == 127:
            if len(b) < 10: return None
            n, i = struct.unpack(">Q", b[2:10])[0], 10
        mask = None
        if b[1] & 0x80:
            if len(b) < i + 4: return None
            mask, i = b[i:i + 4], i + 4
        if len(b) < i + n: return None
        data, self.buf = b[i:i + n], b[i + n:]
        if mask: data = bytes(x ^ mask[k % 4] for k, x in enumerate(data))
        return b[0] & 0x80, b[0] & 0x0F, data

    def recv(self):
        """다음 글 한 통. 2초 동안 조용하면 None. 끊기면 ConnectionError"""
        while True:
            f = self._frame()
            if f is None:
                try: chunk = self.sock.recv(65536)
                except (socket.timeout, TimeoutError): return None
                if not chunk: raise ConnectionError("연결이 끊김")
                self.buf += chunk
                continue
            fin, op, data = f
            if op == 8: raise ConnectionError("서버가 연결을 닫음")
            if op == 9: self.send(data, 10); continue
            if op == 10: continue
            if op in (1, 2): self.parts = [data]
            elif op == 0: self.parts.append(data)
            if fin: return b"".join(self.parts).decode("utf-8", "replace")

    def close(self):
        try: self.send(b"", 8)
        except OSError: pass
        try: self.sock.close()
        except OSError: pass


def kr_wanted():
    """지금 붙어 받을 국내 종목 {코드 6자리: 화면의 종목 이름} — 국내 장 시간일 때만.
    ① 화면이 보는 국내 종목(streaming.trades._watched — 테이프·차트): /trades 를 1분 안에 부른 화면이 있을 때 (예전 그대로)
    ② 한국 지도를 보는 동안(kr_map.live_syms — 지도 전용 줄 /kmap/ticks 를 30초 안에 부름) 지도 종목을 시가총액 큰 순으로 남는 자리에 (11-06).
    어느 쪽 때문에 받는지를 KR_ROUTE 에 적어 둔다 — 체결을 넘길 곳(①은 streaming.trades._emit, ②는 kr_map.push)을 _send_kr 가 가른다"""
    from streaming.trades import FH, _watched
    from markets.hours import _kr_hours
    try:
        if not _kr_hours(): return {}
        syms = [s for s in _watched() if RE_KR.match(s)] if time.time() - FH["seen"] <= 60 else []
    except Exception: return {}
    out = {}
    for s in syms:
        if s[:6] not in STREAM["rejected"] and len(out) < WS_MAX: out[s[:6]] = s
    watch, mapc = set(out), set()
    km = sys.modules.get("kr_map")  # 테이프·차트가 앞자리를 쓰고, 지도는 남는 자리에 (겹치는 종목은 둘 다 받는다)
    if km is not None and hasattr(km, "live_syms"):
        try: extra = km.live_syms()
        except Exception: extra = []
        for s in extra:
            code = s[:6]
            if not RE_KR.match(s) or code in STREAM["rejected"]: continue
            if code in out: mapc.add(code)
            elif len(out) < WS_MAX: out[code] = s; mapc.add(code)
    KR_ROUTE["watch"], KR_ROUTE["map"] = watch, mapc
    return out


def kr_live_codes():
    """국내 실시간 연결로 지금 받는 종목 코드(6자리) = 서버가 확정한 구독 ∩ 마지막으로 보낸 선언 — 연결이 받는 중이고 KR_LIVE_QUIET 초 안에 체결이 왔을 때만.
    아니면 빈 집합 → 한국 지도는 그 종목도 토스 현재가로 조회한다 (11-06)"""
    S = STREAMS["kr"]
    if S["state"] != "받는 중" or time.time() - S["last_trade"] > KR_LIVE_QUIET: return set()
    return SUBS["kr"] & DECL["kr"]


US_WANT = {"codes": {}, "at": 0.0}  # us_loop 이 고른 미국 종목 {토스 이름(BRK.B): 화면 이름(BRK-B)} · 고른 때


def us_wanted():
    """미국 웹소켓에 붙일 종목 — us_loop 이 10초 안에 골라 둔 것만 (us_loop 이 쉬면 비고, 1분 뒤 연결이 닫힌다)"""
    if time.time() - US_WANT["at"] > 10: return {}
    return {c: s for c, s in US_WANT["codes"].items() if c not in STREAMS["us"]["rejected"]}


# 국내 체결 묶기 (10-28 — 시장 탭 국내 테이프 40종목을 붙이면서): 대형주는 매수·매도 호가 사이를 오가며 초당 여러 번 체결돼 그대로 넘기면 서버 줄(FH)과 화면이 그만큼 받는다.
# 종목마다 1초에 한 번만 넘긴다 — 그 사이 체결은 마지막 가격·시각으로 묶고 수량은 더한다(차트 거래량은 그대로 맞는다). 조용해지면 stream_loop 이 남은 것을 내보낸다
KR_EVERY = 1.0
KR_PEND, KR_SENT = {}, {}  # 종목 -> [가격, 시각 ms, 쌓인 수량] · 종목 -> 마지막으로 넘긴 때


def _send_kr(rows):
    """국내 체결 넘기기 (11-06): 한국 지도 때문에만 받는 종목은 kr_map.push(지도 전용 줄)로, 그 밖은 streaming.trades._emit(시세 합류 줄 — 예전 그대로).
    테이프·차트와 지도에 다 든 종목은 둘 다. 지도를 안 보면 KR_ROUTE['map'] 이 비어 전부 예전처럼 시세 합류 줄로 간다"""
    if not rows: return
    mapc, watch, km = KR_ROUTE["map"], KR_ROUTE["watch"], sys.modules.get("kr_map")
    if mapc and km is not None and hasattr(km, "push"):
        km.push([r for r in rows if r[0][:6] in mapc])
        rows = [r for r in rows if r[0][:6] not in mapc or r[0][:6] in watch]
    if rows:
        from streaming.trades import _emit
        _emit(rows)


def kr_flush(force=False):
    """묶어 둔 국내 체결 가운데 1초가 지난 것(force 면 전부)을 넘긴다 — 국내 웹소켓 스레드에서만 부른다"""
    now = time.time()
    if not KR_PEND: return
    rows = []
    for sym, (price, ms, vol) in list(KR_PEND.items()):
        if force or now - KR_SENT.get(sym, 0.0) >= KR_EVERY:
            rows.append((sym, price, ms, vol, "t")); KR_SENT[sym] = now; del KR_PEND[sym]
    if rows: _send_kr(rows)


def emit_trade(kind, sym, price, ms, vol):
    if kind == "kr":
        pend, now = KR_PEND.get(sym), time.time()
        total = vol + (pend[2] if pend else 0)
        if now - KR_SENT.get(sym, 0.0) >= KR_EVERY:  # 1초가 지났으면 바로 (쌓인 수량과 함께)
            KR_PEND.pop(sym, None); KR_SENT[sym] = now
            _send_kr([(sym, price, ms, total, "t")])
        else:
            KR_PEND[sym] = [price, ms, total]
        return True
    yr, hours = sys.modules.get("yahoo_relay"), hours_of(ms / 1000)
    if yr is None or hours is None or not US["src"]: return False  # 아는 장 구분 밖의 체결은 버린다
    yr.inject([(sym, price, hours, ms)], US["src"])
    return True


def on_frame(kind, text, names):
    S = STREAMS[kind]
    S["msgs"] += 1
    try: msg = json.loads(text)
    except ValueError: return
    if not isinstance(msg, dict): return
    typ = msg.get("type")
    if typ == "message":
        d, sym = msg.get("data") or {}, names.get(str(msg.get("topic") or "").rpartition(":")[2])
        try: price, vol = float(d.get("price")), float(d.get("volume") or 0)
        except (TypeError, ValueError): return
        if sym and price > 0 and emit_trade(kind, sym, price, iso_ms(d.get("timestamp")) or int(time.time() * 1000), vol):
            S["trades"] += 1; S["last_trade"] = time.time(); S["state"] = "받는 중"
    elif typ == "subscriptions":
        subs = msg.get("subscribed") or []
        S["subscribed"] = len(subs)
        SUBS[kind] = {str(t).rpartition(":")[2] for t in subs}  # 선언은 통째 바꾸기라 ack 도 지금 구독 전체 (11-06)
        for r in msg.get("rejected") or []:  # 거부된 종목은 고치기 전엔 계속 거부된다(문서) → 다음 선언에서 뺀다
            if isinstance(r, dict): S["rejected"][str(r.get("target") or "").rpartition(":")[2]] = str(r.get("code") or "")
        if len(S["rejected"]) > 500: S["rejected"].clear()
        S["state"] = "받는 중"
    elif typ == "error":
        err = msg.get("error") or {}
        code = str(err.get("code") or "")
        S["error"] = time.strftime("%H:%M:%S") + " " + code + " " + str(err.get("message") or "")[:80]
        if code == "server-shutdown": raise ConnectionError("토스 서버 배포 — 다시 붙는다")
        S["redeclare"] = True  # 선언 단위 실패는 옛 구독이 그대로 남는다(문서) → stream_loop 이 1초 뒤 다시 선언한다 (11-06, 문서 권장)


def stream_loop(stop, kind="kr"):
    S, wanted, idle_note = STREAMS[kind], (kr_wanted if kind == "kr" else us_wanted), ("쉬는 중 (보는 국내 종목이 없거나 장 밖)" if kind == "kr" else "쉬는 중 (데이마켓 밖이고 Yahoo가 받는 중)")
    ws, declared, back, ping_at, decl_at, used_at, names = None, None, 1.0, 0.0, 0.0, 0.0, {}
    want, want_at, flush_at, ws_tok = {}, 0.0, 0.0, ""
    try:
        while not stop.is_set():
            try:
                now = time.time()
                if ws is None or now - want_at >= 1.0:  # 받을 종목은 1초에 한 번만 다시 센다 (11-06 — 글마다 세면 지도 100종목일 때 CPU 를 먹었다. 선언도 어차피 1초에 한 번)
                    want, want_at = (wanted() if conf("toss_client_id") and conf("toss_client_secret") else {}), now
                if want: used_at = now
                if not want and (ws is None or now - used_at > WS_IDLE):  # 볼 종목이 1분 동안 없으면 닫는다 (연결 자리를 비워 둔다)
                    if ws is not None: ws.close(); ws, declared = None, None
                    S.update(state=idle_note, codes=0, subscribed=0); SUBS[kind] = set(); DECL[kind] = set()
                    stop.wait(2); continue
                if ws is None:
                    S["state"] = "연결 중"; SUBS[kind] = set(); DECL[kind] = set()
                    ws_tok = token()
                    ws = WS(ws_tok); S["connects"] += 1; declared, ping_at = None, now
                codes = sorted(want)
                if (codes != declared or S.get("redeclare")) and now - decl_at >= 1.0:  # 선언은 초당 5회까지 — 1초에 한 번만 (선언이 실패했으면 다시)
                    ws.send(json.dumps([{"type": CHANNEL[kind], "codes": codes}]) if codes else "[]")
                    declared, decl_at, names = codes, now, dict(want)
                    S["codes"], S["redeclare"], DECL[kind] = len(codes), False, set(codes)
                    if not codes: S["subscribed"] = 0; SUBS[kind] = set()
                if now - ping_at >= WS_PING: ws.send("PING"); ping_at = now  # 서버는 우리 쪽에서 180초 동안 아무것도 안 오면 끊는다
                text = ws.recv()
                back = 1.0
                if text is not None: on_frame(kind, text, names)
                if kind == "kr" and time.time() - flush_at >= 0.2: kr_flush(); flush_at = time.time()  # 묶어 둔 국내 체결 중 1초 지난 것 (10-28) — 0.2초마다만 (11-06)
            except Exception as e:
                if ws is not None: ws.close()
                ws, declared, want_at = None, None, 0.0
                S["error"], S["state"] = stamp(e), "다시 붙는 중"; SUBS[kind] = set(); DECL[kind] = set()
                wait = back
                if isinstance(e, TossError) and e.code == "401":
                    with TOKEN_LOCK:  # 토큰이 죽었다 → 다음에 새로 (이 연결이 쓴 토큰일 때만 — 다른 스레드가 이미 새로 받았으면 그대로, 11-06)
                        if TOKEN["value"] == ws_tok: TOKEN.update(value="", until=0.0)
                if isinstance(e, TossError) and e.code == "403": wait = 300  # 허용 IP 문제 — 사람이 고칠 때까지 5분마다만
                stop.wait(wait + random.uniform(0, 0.5))
                back = min(back * 2, 60)
    finally:
        SUBS[kind] = set()
        DECL[kind] = set()
        S.update(state="종료", codes=0, subscribed=0)
        if ws is not None:
            ws.close()


# ---------------------------------------------------------------- ② 미국 — 데이마켓엔 늘, 프리·정규·애프터엔 Yahoo가 끊겼을 때만
# 화면이 부르는 미국 종목(yahoo_relay 의 WANTED — 지도 503 · 시장 목록 · 테이프 · 차트) 가운데 앞의 100개(차트·시장 목록 > 테이프 > 지도 큰 칸)는
# 웹소켓(trade:us, 한도 밖)으로 체결마다, 나머지는 현재가 조회(200종목씩)로 3초마다(묶음을 한도의 절반 넘게 쓰고 있으면 6초). 바뀐(체결 시각이 새로운) 값만 yahoo_relay.inject.
# 장 구분: 데이마켓 4 · 프리/애프터 2 · 정규장 1 (토스 장 운영 시간으로 가른다 — 아는 구간 밖의 체결은 버린다). 화면은 1이 아니면 시간외로 다룬다(지도는 '시간외 포함'일 때)
US_REST_EVERY, US_BATCH = 3.0, 200
RE_US = re.compile(r"^[A-Z]{1,5}(-[A-Z])?$")
HOURS = {"dayMarket": 4, "preMarket": 2, "regularMarket": 1, "afterMarket": 2}
SESS = {"windows": [], "cal_at": 0.0, "error": ""}  # [(시작 초, 끝 초, 장 이름)]
US = {"mode": "쉬는 중", "src": "", "polls": 0, "rows": 0, "ws_syms": 0, "rest_syms": 0, "missing": 0, "error": "", "last": {}, "rest_at": 0.0}
SESSION_KO = {"dayMarket": "데이마켓", "preMarket": "프리마켓", "regularMarket": "정규장", "afterMarket": "애프터마켓"}


def sessions():
    """토스 미국 장 운영 시간 — 6시간마다, 또는 알던 구간이 다 지났을 때만 다시 묻는다 (실패하면 1분 뒤)"""
    now, wins = time.time(), SESS["windows"]
    stale = not wins or now - SESS["cal_at"] > 6 * 3600 or now > max(b for _, b, _ in wins) - 60
    if stale and now - SESS["cal_at"] > 60:
        SESS["cal_at"] = now
        try:
            cal, out = get("/api/v1/market-calendar/US") or {}, []
            for k in ("previousBusinessDay", "today", "nextBusinessDay"):
                for name in HOURS:
                    s = (cal.get(k) or {}).get(name) or {}
                    a, b = iso_ms(s.get("startTime")), iso_ms(s.get("endTime"))
                    if a and b: out.append((a / 1000, b / 1000, name))
            SESS["windows"], SESS["error"] = sorted(out), ""
        except TossError as e: SESS["error"] = stamp(e)
    return SESS["windows"]


def session_of(ts=None):
    t = ts or time.time()
    return next((name for a, b, name in SESS["windows"] if a <= t < b), None)


def hours_of(ts):
    name = session_of(ts)
    return HOURS[name] if name else None


def us_priority(syms):
    """웹소켓에 먼저 붙일 순서: 차트·시장 목록(지도·테이프 밖) > 테이프 40 > 지도 큰 칸(비중 순)"""
    from markets.heatmap import MAP
    from markets.tape_symbols import TAPE_STOCKS
    try: weight = {r["sym"]: float(r.get("w") or 0) for r in (MAP.data or [])}
    except Exception: weight = {}
    tape = set(TAPE_STOCKS)
    return sorted(syms, key=lambda s: (1 if s in tape else 2 if s in weight else 0, -weight.get(s, 0), s))


def us_rest(syms):
    """현재가 조회 한 바퀴 (200종목씩): 체결 시각이 새로워졌고 아는 장 구간 안인 것만 [(종목, 가격, 장 구분, 시각 ms)]"""
    out, got = [], 0
    for i in range(0, len(syms), US_BATCH):
        for p in get("/api/v1/prices", {"symbols": ",".join(s.replace("-", ".") for s in syms[i:i + US_BATCH])}) or []:
            got += 1
            sym, ms = str(p.get("symbol") or "").replace(".", "-"), iso_ms(p.get("timestamp"))
            try: price = float(p.get("lastPrice"))
            except (TypeError, ValueError): continue
            hours = hours_of(ms / 1000) if ms else None
            if not (price > 0) or hours is None or US["last"].get(sym) == ms: continue
            US["last"][sym] = ms
            out.append((sym, price, hours, ms))
    US["rest_syms"], US["missing"] = len(syms), len(syms) - got
    return out


def us_idle(note):
    US.update(mode=note, src="", ws_syms=0, rest_syms=0)
    US_WANT.update(codes={}, at=0.0)


def us_loop(stop):
    while not stop.is_set():
        t0 = time.time()
        try:
            yr = sys.modules.get("yahoo_relay")
            if yr is None or not hasattr(yr, "inject"): us_idle("쉬는 중"); stop.wait(5); continue
            if not (conf("toss_client_id") and conf("toss_client_secret")): us_idle("쉬는 중 (열쇠 없음)"); stop.wait(5); continue
            with yr.LOCK: syms = [s for s, at in yr.WANTED.items() if t0 - at < 60 and RE_US.match(s)]
            if not syms: us_idle("쉬는 중 (보는 화면 없음)"); stop.wait(2); continue
            sessions()
            sess = session_of()
            if sess == "dayMarket": mode, src = "데이마켓 — Yahoo·구글에 값이 없어 토스로", "toss-day"
            elif sess and yr.yahoo_down():
                if usage("MARKET_DATA") > 0.5: us_idle("Yahoo 끊김 — 토스 현재가 한도를 절반 넘게 쓰는 중이라 구글 예비에 맡김"); stop.wait(5); continue
                mode, src = f"{SESSION_KO[sess]} — Yahoo가 끊겨 구글보다 먼저 토스로", "toss-fb"
            else:
                us_idle(f"쉬는 중 ({SESSION_KO[sess]} — Yahoo가 받는 중이라 토스는 아낌)" if sess else "쉬는 중 (미국 장 밖)"); stop.wait(5); continue
            ordered = us_priority(syms)
            US_WANT.update(codes={s.replace("-", "."): s for s in ordered[:WS_MAX]}, at=t0)
            US.update(mode=mode, src=src, ws_syms=min(len(ordered), WS_MAX))
            S = STREAMS["us"]
            live = S["state"] == "받는 중" and S["subscribed"] > 0
            rest = ordered[WS_MAX:] if live else ordered  # 웹소켓이 받는 동안엔 나머지만 조회
            gap = US_REST_EVERY * (2 if usage("MARKET_DATA") > 0.5 else 1)
            if rest and t0 - US["rest_at"] >= gap:
                US["rest_at"] = t0
                rows = us_rest(rest)
                if rows: yr.inject(rows, src)
                US["polls"] += 1; US["rows"] += len(rows)
            elif not rest: US["rest_syms"] = 0
        except Exception as e:
            US["error"] = stamp(e); stop.wait(10)
        stop.wait(max(0.2, 1.0 - (time.time() - t0)))


def register_workers(workers):
    if os.getenv("TOSS_THREADS", "1") != "0":
        workers.add("toss-kr", stream_loop, "kr")
        workers.add("toss-us", stream_loop, "us")
        workers.add("toss-us-rest", us_loop)


@router.post("/keys")
def put_key(body: dict = Body(default={})):
    """설정 창의 '토스증권 Open API' 칸. KEYS 의 이름만 data/settings.json 에 쓴다 (사이트 전체 로그인 뒤에만 닿는다). 넣은 값은 되돌려 주지 않는다. 빈 값 = 지우기"""
    name, value = str(body.get("name") or ""), str(body.get("value") or "").strip()
    if name not in KEYS: raise HTTPException(status_code=400, detail="모르는 열쇠 이름입니다")
    if not RE_KEY_VALUE.match(value): raise HTTPException(status_code=400, detail="열쇠 모양이 이상합니다 (띄어쓰기·한글 없이, 512자 안)")
    with SET_LOCK:
        try:
            secret_vault.set_secret(name, value)
        except secret_vault.VaultError as e:
            raise HTTPException(status_code=503, detail=str(e))
    STATE["settings"] = (0.0, {})  # 바로 다시 읽게
    with TOKEN_LOCK: TOKEN.update(value="", until=0.0, fail_at=0.0, fail="", at=0.0)  # 열쇠가 바뀌면 토큰도 새로
    return {"ok": True, "name": name, "set": bool(value)}


@router.get("/status")
def status():
    now = time.time()
    groups = {}
    for name in sorted(set(DOC_LIMIT) | set(GROUPS)):
        g = GROUPS.get(name)
        if not g and name not in ("MARKET_DATA", "MARKET_DATA_CHART", "MARKET_INFO", "STOCK", "MARKET_INDICATOR", "AUTH"): continue
        groups[name] = {"doc": DOC_LIMIT.get(name), "seen": (g or {}).get("seen") or None, "use_per_sec": round(limit_of(name) * SAFETY, 2),
                        "calls": (g or {}).get("calls", 0), "hits429": (g or {}).get("hits429", 0),
                        "paused_sec": round(max(0.0, (g or {}).get("pause", 0) - now), 1), "last": (g or {}).get("last", "")}
    return {"keys": {k: bool(conf(k)) for k in KEYS}, "key_for": KEYS,
            "token": {"have": bool(TOKEN["value"]), "left_sec": int(max(0, TOKEN["until"] - now)) if TOKEN["value"] else 0, "issued": TOKEN["issued"],
                      "revoked_seen": TOKEN["revoked"], "fail": TOKEN["fail"]},
            "groups": groups, "error": STATE["error"], "public_ip": public_ip(), "safety": SAFETY,
            "streams": {kind: {**{k: S[k] for k in ("state", "codes", "subscribed", "msgs", "trades", "connects", "error")}, "rejected": len(S["rejected"]),
                               "last_trade_sec": round(now - S["last_trade"]) if S["last_trade"] else None} for kind, S in STREAMS.items()},
            "us": {**{k: US[k] for k in ("mode", "src", "polls", "rows", "ws_syms", "rest_syms", "missing", "error")}, "session": SESSION_KO.get(session_of() or "", ""),
                   "rest_every": US_REST_EVERY * (2 if usage("MARKET_DATA") > 0.5 else 1), "cal_error": SESS["error"],
                   "day_windows": [time.strftime("%m-%d %H:%M", time.gmtime(a + 9 * 3600)) + "~" + time.strftime("%H:%M", time.gmtime(b + 9 * 3600)) for a, b, name in SESS["windows"] if name == "dayMarket"]},
            "usage": {name: round(usage(name), 3) for name in GROUPS}}


@router.post("/test")
def test():
    """연결 시험: 토큰 → 현재가(005930·AAPL) → 미국 장 운영 시간. 어느 단계에서 막혔는지와 할 일을 알려 준다"""
    out = {"ok": False}
    try:
        token()
        prices = get("/api/v1/prices", {"symbols": "005930,AAPL"}) or []
        out["prices"] = [{"symbol": p.get("symbol"), "price": p.get("lastPrice"), "currency": p.get("currency"), "at": p.get("timestamp")} for p in prices if isinstance(p, dict)]
        cal = get("/api/v1/market-calendar/US") or {}
        today = cal.get("today") or {}
        out["us_today"] = {"date": today.get("date"), **{k: today.get(k) for k in ("dayMarket", "preMarket", "regularMarket", "afterMarket")}}
        out["ok"] = True
    except TossError as e:
        out.update(step=e.step, code=e.code, message=e.message, hint=e.tip)
    out["limits"] = {name: {"doc": DOC_LIMIT.get(name), "seen": g["seen"] or None} for name, g in GROUPS.items()}
    return out
