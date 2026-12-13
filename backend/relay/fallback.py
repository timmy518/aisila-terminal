"""중계용 보조 조회 수명 관리."""
import json
import os
import re
import time

from relay.availability import yahoo_down
from relay.batch import google_ask
from relay.limits import GOOGLE_EVERY, GOOGLE_PAIRS, IDLE
from relay.sessions import ny_regular
from relay.state import GOOGLE, LAST, LOCK, NEWS, STATE, WANTED
from relay.supplement import toss_covering
from secret_vault import data_dir

DATA_DIR = data_dir()
EXCH_FILE = os.path.join(DATA_DIR, "google_exchange.json")
RE_US = re.compile(r"^[A-Z]{1,5}(-[A-Z])?$")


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
