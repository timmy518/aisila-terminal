"""Yahoo 실시간 시세(스트림) 대신 받기 — 2026-10-27.

화면(terminal.html)은 시세를 브라우저가 wss://streamer.finance.yahoo.com 에 직접 붙어 받는다. 그런데 사용자 크롬은 그 연결이 열리기 전에 실패한다
(같은 PC의 다른 프로그램·다른 브라우저는 된다 — 크롬의 확장이나 Yahoo 쿠키 때문으로 봄, 미확인). 그런 브라우저만 이 주소를 1초마다 부르고,
NAS가 대신 Yahoo 스트림에 붙어 받은 값을 넘긴다. 직접 되는 브라우저는 이것을 쓰지 않는다. (사용자 승인: "그렇게 시도해봐")
  GET /api/mkt/yrelay?after=SEQ&syms=A,B,…[&set=map]
      → {"seq": n, "rows": [[종목, 가격, 장 구분(1 정규장 · 그 밖은 시간외/없음), 시각 ms], …], "open": 열린 연결 수}
      after 뒤에 값이 바뀐 종목의 마지막 값만 준다. set=map이면 시장 지도의 종목(503)을 더한다.
      wait=초(3까지): 새 값이 없으면 그만큼 기다렸다가 답한다 — 화면이 쉬지 않고 이어 받게 (10-27 사용자 "그렇게 진행하고": 1초마다 가져오던 것을 바꿈)
  GET /api/mkt/yrelay/status → 연결별 상태·받은 메시지 수·마지막 오류
  - Yahoo는 한 연결에 앞의 100종목만 보낸다(10-27 실측) → 100종목씩 나눠 연결한다.
  - 그 연결의 종목을 1분 동안 아무 화면도 안 부르면 그 연결을 닫는다 (상시로 붙어 있지 않는다).
  - 표준 라이브러리만 쓴다(웹소켓을 손으로 — 컨테이너에 꾸러미를 더 깔지 않으려고).
  - 구글 예비 경로 (10-27 사용자 "그럼 예비경로로만 해둬"): NAS가 Yahoo에 20초 넘게 하나도 못 붙으면 그때만, 부르는 미국 종목을 구글 파이낸스 일괄 조회로 5초마다 물어
    같은 자리에 넣는다(답의 src가 'google'). Yahoo가 다시 열리면 멈춘다. 구글은 종목마다 거래소가 필요해서 나스닥·뉴욕 두 후보를 같이 보내 맞는 쪽을 data/google_exchange.json에 기억한다.
  - 토스 (10-27 사용자 "그렇게 해서 진행해" · "로직상 아낄수있는부분은 아낄수있게"): toss.py 가 inject() 로 같은 자리에 넣는다. toss.py 는 WANTED(화면이 부른 종목)를 보고 정한다.
    데이마켓(한국 낮 — Yahoo·구글에 값이 없음)에는 늘(답의 src 'toss-day', 장 구분 4), 프리·정규·애프터에는 Yahoo가 끊겼을 때만(src 'toss-fb').
    토스가 대신 받는 동안엔 구글 예비를 돌리지 않는다(겹쳐 부르지 않게). 토스가 못 하면(열쇠 없음·한도 여유 없음) 구글이 그대로 맡는다."""
import base64
import calendar
import json
import os
import re
import socket
import ssl
import struct
import threading
import time

from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/api/mkt")
HOST, PATH = "streamer.finance.yahoo.com", "/?version=2"
PER_CONN, IDLE, MAX_SYMS = 100, 60, 900  # 한 연결의 종목 수 · 안 부르면 닫는 초 · 모두 합한 종목 수 상한
RE_SYM = re.compile(r"^[A-Z0-9^=.\-]{1,15}$")
LOCK = threading.Lock()
NEWS = threading.Condition()  # 새 값이 들어오면 기다리는 요청을 깨운다
LAST = {}  # 종목 -> [seq, 가격, 장 구분(없으면 None), 시각 ms]
STATE = {"seq": 0, "conns": [], "msgs": 0, "errors": 0, "error": "", "started": 0, "open_at": 0.0}  # started: 살아 있는 연결이 없다가 새로 붙기 시작한 때(want) · open_at: Yahoo 연결이 마지막으로 열려 있던 때
WANTED = {}  # 종목 -> 마지막으로 화면이 부른 때 (구글 예비 경로가 물을 종목)
GOOGLE = {"thread": None, "polls": 0, "rows": 0, "error": "", "exch": None}
EXTRA = {}  # 다른 출처 -> [마지막으로 넣은 때, 넣은 수] (토스 데이마켓 — toss.py)
# 게시용에서 웹 자동 수집 중지
# GOOGLE_URL = "https://www.google.com/finance/_/GoogleFinanceUi/data/batchexecute?rpcids=xh8wxf&hl=en"
GOOGLE_EVERY, GOOGLE_AFTER, GOOGLE_PAIRS = 5, 20, 300  # 초 간격 · Yahoo가 이만큼(초) 못 붙으면 켠다 · 한 번에 보내는 짝 수
DATA_DIR = os.getenv("TERMINAL_DATA_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
EXCH_FILE = os.path.join(DATA_DIR, "google_exchange.json")
RE_US = re.compile(r"^[A-Z]{1,5}(-[A-Z])?$")


def decode(b64):
    """Yahoo 스트림 메시지(base64로 싼 protobuf)에서 필요한 칸만: 1 종목 · 2 가격(float32) · 3 시각(지그재그 → ms) · 7 장 구분(proto3라 0=장 전이면 칸이 없다)"""
    b, i, out = base64.b64decode(b64), 0, {}

    def varint():
        nonlocal i
        v = shift = 0
        while True:
            c = b[i]; i += 1
            v |= (c & 0x7F) << shift; shift += 7
            if not c & 0x80: return v

    while i < len(b):
        tag = varint(); field, kind = tag >> 3, tag & 7
        if kind == 0:
            v = varint()
            if field == 7: out["hours"] = v
            elif field == 3: out["time"] = v // 2
        elif kind == 1: i += 8
        elif kind == 2:
            n = varint()
            if field == 1: out["sym"] = b[i:i + n].decode("utf-8", "replace")
            i += n
        elif kind == 5:
            if field == 2: out["price"] = struct.unpack_from("<f", b, i)[0]
            i += 4
        else: break
    return out


def frame(op, data):
    """보내는 웹소켓 틀 (클라이언트는 가려서 보낸다)"""
    n, key = len(data), os.urandom(4)
    head = bytes([0x80 | op]) + (bytes([0x80 | n]) if n < 126 else bytes([0x80 | 126]) + struct.pack(">H", n) if n < 65536 else bytes([0x80 | 127]) + struct.pack(">Q", n))
    return head + key + bytes(c ^ key[j % 4] for j, c in enumerate(data))


def parse(buf):
    """받은 바이트 앞에서 틀 하나 → (끝 표시, 종류, 내용, 쓴 길이). 아직 다 안 왔으면 None"""
    if len(buf) < 2: return None
    fin, op, masked, n, p = buf[0] & 0x80, buf[0] & 0x0F, buf[1] & 0x80, buf[1] & 0x7F, 2
    if n == 126:
        if len(buf) < 4: return None
        n, p = struct.unpack(">H", buf[2:4])[0], 4
    elif n == 127:
        if len(buf) < 10: return None
        n, p = struct.unpack(">Q", buf[2:10])[0], 10
    key = b""
    if masked:
        if len(buf) < p + 4: return None
        key, p = buf[p:p + 4], p + 4
    if len(buf) < p + n: return None
    data = buf[p:p + n]
    if masked: data = bytes(c ^ key[j % 4] for j, c in enumerate(data))
    return fin, op, data, p + n


class Conn(threading.Thread):
    """Yahoo 스트림 연결 하나 (100종목까지). 끊기면 5초 뒤 다시, 1분 동안 안 쓰이면 스스로 닫는다"""

    def __init__(self):
        super().__init__(daemon=True)
        self.syms, self.pending, self.used, self.alive, self.state, self.sock = [], [], time.time(), True, "연결 중", None

    def run(self):
        while self.alive:
            try: self.session()
            except Exception as e:
                with LOCK: STATE["errors"] += 1; STATE["error"] = f"{time.strftime('%H:%M:%S')} {type(e).__name__}: {str(e)[:100]}"
                self.state = "끊김"
            finally:
                try:
                    if self.sock: self.sock.close()
                except OSError: pass
                self.sock = None
            if self.alive: time.sleep(5)
        self.state = "닫힘"

    def session(self):
        raw = socket.create_connection((HOST, 443), timeout=15)
        self.sock = sock = ssl.create_default_context().wrap_socket(raw, server_hostname=HOST)
        key = base64.b64encode(os.urandom(16)).decode()
        sock.sendall((f"GET {PATH} HTTP/1.1\r\nHost: {HOST}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
                      "Sec-WebSocket-Version: 13\r\nUser-Agent: Mozilla/5.0 (AISiLa Terminal)\r\n\r\n").encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = sock.recv(4096)
            if not chunk: raise ConnectionError("응답 없이 닫힘")
            buf += chunk
            if len(buf) > 65536: raise ConnectionError("응답 머리가 너무 김")
        head, buf = buf.split(b"\r\n\r\n", 1)
        if b" 101" not in head.split(b"\r\n", 1)[0]: raise ConnectionError(head.split(b"\r\n", 1)[0].decode("latin-1")[:60])
        with LOCK: first, self.pending = list(self.syms), []
        sock.sendall(frame(1, json.dumps({"subscribe": first}).encode()))
        self.state = "열림"; STATE["open_at"] = time.time()
        sock.settimeout(2)
        parts = []
        while self.alive:
            if time.time() - self.used > IDLE: self.alive = False; break  # 이 연결의 종목을 1분 동안 아무도 안 불렀다
            with LOCK: more, self.pending = self.pending, []
            if more: sock.sendall(frame(1, json.dumps({"subscribe": more}).encode()))
            STATE["open_at"] = time.time()
            try: chunk = sock.recv(65536)
            except socket.timeout: continue
            if not chunk: raise ConnectionError("Yahoo가 연결을 닫음")
            buf += chunk
            while True:
                got = parse(buf)
                if not got: break
                fin, op, data, used = got
                buf = buf[used:]
                if op == 9: sock.sendall(frame(10, data)); continue  # 핑 → 퐁
                if op == 8: raise ConnectionError("Yahoo가 닫음 틀을 보냄")
                if op in (0, 1, 2): parts.append(data)
                if fin and parts:
                    text, parts = b"".join(parts), []
                    self.take(text)
        try: sock.sendall(frame(8, b""))
        except OSError: pass

    def take(self, text):
        try:
            msg = json.loads(text)
            if msg.get("type") != "pricing": return
            t = decode(msg["message"])
        except (ValueError, KeyError, IndexError, struct.error): return
        if not t.get("sym") or not (t.get("price") or 0) > 0: return
        with LOCK:
            STATE["seq"] += 1; STATE["msgs"] += 1
            LAST[t["sym"]] = [STATE["seq"], round(t["price"], 6), t.get("hours"), t.get("time")]
        with NEWS: NEWS.notify_all()


def want(syms):
    """이 종목들을 받는 연결이 있게 한다 (없으면 100종목까지 남은 연결에 더하거나 새로 연다). 쓰인 시각을 갱신한다"""
    now = time.time()
    with LOCK:
        for s in syms: WANTED[s] = now
        if len(WANTED) > 2000:
            for s in [s for s, at in WANTED.items() if now - at > IDLE]: del WANTED[s]
        STATE["conns"] = [c for c in STATE["conns"] if c.alive]
        mine, total = set(syms), sum(len(c.syms) for c in STATE["conns"])
        have = set()
        for c in STATE["conns"]:
            if mine.intersection(c.syms): c.used = now
            have.update(c.syms)
        for s in syms:
            if s in have or total >= MAX_SYMS: continue
            c = next((c for c in STATE["conns"] if len(c.syms) < PER_CONN), None)
            if c is None:
                if not STATE["conns"]: STATE["started"] = now  # 살아 있는 연결 없이 새로 붙기 시작 (서버를 켠 뒤 처음 · 아무도 안 봐서 모두 닫힌 뒤) — yahoo_down 은 여기서부터 센다
                c = Conn(); STATE["conns"].append(c); c.start()
            c.syms.append(s); c.pending.append(s); c.used = now; have.add(s); total += 1


def inject(rows, src):
    """다른 출처의 값을 Yahoo 값과 같은 자리에 넣는다. rows: [(종목, 가격, 장 구분, 시각 ms)] — 지금 받는 화면들을 깨운다"""
    with LOCK:
        for sym, price, hours, ms in rows:
            STATE["seq"] += 1
            LAST[sym] = [STATE["seq"], round(price, 6), hours, ms]
        at, n = EXTRA.get(src, [0.0, 0])
        EXTRA[src] = [time.time(), n + len(rows)]
    with NEWS: NEWS.notify_all()


def toss_covering():
    """토스가 Yahoo 대신 받고 있나 (15초 안에 'toss-fb' 값을 넣었음)"""
    return time.time() - EXTRA.get("toss-fb", [0.0, 0])[0] < 15


def yahoo_down():
    """Yahoo에 GOOGLE_AFTER초 넘게 하나도 못 붙었는가 (새로 붙기 시작한 뒤 그만큼 지났고, 그동안 열린 연결이 없음).
    started 는 살아 있는 연결이 하나도 없을 때 새 연결을 열면서 적는다(want) — 서버를 켠 뒤 처음 부를 때와, 아무도 안 봐서 연결이 모두 닫힌 뒤 다시 부를 때.
    그래서 보는 화면이 없어 연결이 없던 것을 끊김으로 보지 않는다 (처음 부른 때만 적으면, 다시 볼 때마다 막 붙는 동안 구글 예비·토스 예비가 잠깐 돈다).
    막 붙는 동안 기다리는 20초의 까닭: 연결 한 번은 응답이 15초 없으면 실패로 끝나고(session 의 timeout=15), 실패 뒤엔 5초 쉬고 다시 붙는다(run) —
    20초면 첫 시도가 열렸거나, 실패하고 다음 시도가 막 시작된 때다. 보통은 몇 초 안에 열려 open_at 이 새로 적힌다.
    연결이 살아 있는 동안의 끊김·막힘(열렸다 끊김 · 열리지 못하고 다시 붙는 중)은 started 를 새로 적지 않으므로 마지막으로 열려 있던 때부터 20초 뒤에 알아챈다.
    늘어나는 것: 아무도 안 보는 사이에 Yahoo가 막혔다면, 다시 볼 때 예비 경로가 바로 돌지 않고 20초 뒤에 돈다
    (구글 20~22초 — 화면이 2초 안에 다시 부른다 · 토스 20~25초 — toss.us_loop 가 5초마다 살핀다)."""
    now = time.time()
    return bool(STATE["started"]) and now - STATE["started"] > GOOGLE_AFTER and now - STATE["open_at"] > GOOGLE_AFTER


def ny_regular(ts=None):
    """미국 정규장(뉴욕 평일 9:30~16:00)인가. 서머타임은 3월 둘째 일요일 ~ 11월 첫째 일요일 (zoneinfo는 이 컨테이너에 시간대 자료가 없을 수 있어 직접 셈)"""
    t = time.gmtime(ts or time.time())
    def sunday(month, nth):
        first = calendar.weekday(t.tm_year, month, 1)  # 월=0 … 일=6
        return 1 + (6 - first) % 7 + 7 * (nth - 1)
    utc_day = (t.tm_mon, t.tm_mday, t.tm_hour)
    dst = (3, sunday(3, 2), 7) <= utc_day < (11, sunday(11, 1), 6)  # 뉴욕 새벽 2시 = UTC 7시(겨울)·6시(여름)
    local = time.gmtime((ts or time.time()) - (4 if dst else 5) * 3600)
    m = local.tm_hour * 60 + local.tm_min
    return local.tm_wday < 5 and 570 <= m < 960


def google_ask(pairs):
    # 게시용에서 웹 자동 수집 중지
    # """구글 일괄 조회 한 번 → [(종목, 거래소, 정규장 값, 시간외 값)]. 틀린 거래소 짝은 빈 줄로 온다"""
    # req = __import__("urllib.request").request
    # form = "f.req=" + __import__("urllib.parse").parse.quote(json.dumps([[["xh8wxf", json.dumps([[[None, p] for p in pairs], 1]), None, "generic"]]]))
    # r = req.Request(GOOGLE_URL, data=form.encode(), headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"})
    # with req.urlopen(r, timeout=15) as res: text = res.read().decode("utf-8", "replace")
    # line = next(l for l in text.splitlines() if l.startswith("[["))
    # out = []
    # for entry in json.loads(json.loads(line)[0][2])[0]:
    #     item = entry[0] if entry and isinstance(entry[0], list) else entry
    #     if not isinstance(item, list) or len(item) < 8 or not item[5] or not isinstance(item[1], list) or len(item[1]) < 2: continue
    #     ext = item[16][0] if len(item) > 16 and item[16] else None
    #     out.append((str(item[1][0]).replace(".", "-"), item[1][1], float(item[5][0]), float(ext) if ext else None))
    # return out
    return []


def google_loop():
    # 게시용에서 웹 자동 수집 중지
    # """구글 예비 경로: Yahoo가 막혀 있는 동안만 5초마다. 부르는 화면이 1분 없거나 Yahoo가 다시 열리면 끝난다"""
    # if GOOGLE["exch"] is None:
    #     try:
    #         with open(EXCH_FILE, encoding="utf-8") as f: GOOGLE["exch"] = json.load(f)
    #     except Exception: GOOGLE["exch"] = {}
    # exch = GOOGLE["exch"]
    # while yahoo_down() and not toss_covering():  # 토스가 대신 받기 시작하면 구글은 멈춘다
    #     now = time.time()
    #     with LOCK: syms = sorted(s for s, at in WANTED.items() if now - at < IDLE and RE_US.match(s))
    #     if not syms: break
    #     try:
    #         unknown = [s for s in syms if s not in exch]
    #         for i in range(0, len(unknown), GOOGLE_PAIRS // 2):  # 거래소를 모르는 종목: 나스닥·뉴욕 두 후보를 같이
    #             part = unknown[i:i + GOOGLE_PAIRS // 2]
    #             for sym, ex, _, _ in google_ask([[s.replace("-", "."), e] for s in part for e in ("NASDAQ", "NYSE")]): exch[sym] = ex
    #             for s in part: exch.setdefault(s, "")  # 둘 다 아니면 빈칸 (다시 묻지 않는다)
    #             time.sleep(1)
    #         if unknown:
    #             os.makedirs(DATA_DIR, exist_ok=True)
    #             with open(EXCH_FILE + ".tmp", "w", encoding="utf-8") as f: json.dump(exch, f)
    #             os.replace(EXCH_FILE + ".tmp", EXCH_FILE)
    #         known = [s for s in syms if exch.get(s)]
    #         regular, stamp = ny_regular(), int(time.time() * 1000)
    #         for i in range(0, len(known), GOOGLE_PAIRS):
    #             rows = google_ask([[s.replace("-", "."), exch[s]] for s in known[i:i + GOOGLE_PAIRS]])
    #             with LOCK:
    #                 for sym, _, price, ext in rows:
    #                     use_ext = not regular and ext
    #                     if not (price > 0): continue
    #                     STATE["seq"] += 1
    #                     LAST[sym] = [STATE["seq"], round(ext if use_ext else price, 6), 2 if use_ext else 1, stamp]
    #                 GOOGLE["rows"] += len(rows)
    #             with NEWS: NEWS.notify_all()
    #         GOOGLE["polls"] += 1; GOOGLE["error"] = ""
    #     except Exception as e: GOOGLE["error"] = f"{time.strftime('%H:%M:%S')} {type(e).__name__}: {str(e)[:100]}"
    #     time.sleep(GOOGLE_EVERY)
    # GOOGLE["thread"] = None
    return None


@router.get("/yrelay")
def yrelay(after: int = 0, syms: str = "", group: str = Query("", alias="set"), wait: float = 0):
    names = [s for s in syms.upper().split(",") if s][:300]
    if group == "map":
        try:
            import market  # 시장 지도의 종목 (이미 불러 둔 모듈)
            names += [r["sym"] for r in (market.MAP.data or market.MAP.get() or [])]  # 다시 켠 직후 아직 아무도 지도를 안 불렀으면 여기서 받아 둔다 (10-27)
        except Exception: pass
    names = [s for s in dict.fromkeys(names) if RE_SYM.match(s)]
    if not names: raise HTTPException(status_code=400, detail="종목이 없습니다")
    want(names)
    # 게시용에서 웹 자동 수집 중지
    # if yahoo_down() and GOOGLE["thread"] is None and not toss_covering():  # 구글 예비 경로 (Yahoo가 막혀 있고 토스도 대신 받지 않을 때만)
    #     GOOGLE["thread"] = threading.Thread(target=google_loop, daemon=True); GOOGLE["thread"].start()
    def pick(since):
        with LOCK:
            if since > STATE["seq"]: since = 0  # 서버가 다시 켜져 번호가 처음부터
            return [[s, v[1], v[2], v[3]] for s, v in LAST.items() if v[0] > since], STATE["seq"], sum(1 for c in STATE["conns"] if c.alive and c.state == "열림")

    rows, seq, opened = pick(after)
    if not rows and wait > 0:  # 새 값이 없으면 들어올 때까지(최대 wait초) 기다린다
        with NEWS: NEWS.wait(timeout=min(wait, 3.0))
        rows, seq, opened = pick(after)
    toss = max(("toss-day", "toss-fb"), key=lambda k: EXTRA.get(k, [0.0, 0])[0])  # 토스가 10초 안에 값을 넣었으면 그 갈래
    toss_on = time.time() - EXTRA.get(toss, [0.0, 0])[0] < 10
    return {"seq": seq, "rows": rows, "open": opened, "src": "google" if GOOGLE["thread"] is not None else toss if toss_on else "yahoo"}


@router.get("/yrelay/status")
def yrelay_status():
    with LOCK:
        conns = [{"syms": len(c.syms), "state": c.state, "idle_s": round(time.time() - c.used)} for c in STATE["conns"] if c.alive]
        return {"conns": conns, "msgs": STATE["msgs"], "errors": STATE["errors"], "error": STATE["error"], "symbols_seen": len(LAST),
                "google": {"on": GOOGLE["thread"] is not None, "polls": GOOGLE["polls"], "rows": GOOGLE["rows"], "error": GOOGLE["error"], "exchanges": len(GOOGLE["exch"] or {})},
                "extra": {name: {"last_sec": round(time.time() - v[0]), "rows": v[1]} for name, v in EXTRA.items()}}
