"""달력 보조 자료 갱신."""
import time

import secret_vault
from events.dividends import _massive_divs
from events.massive import CAL_EXTRA
from events.splits import _massive_splits
from events.watchlist import WATCH_ETFS, _div_watched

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


def _extra_status(now):
    """/status 달력 칸에 붙는 Massive 보탬 상태 (열쇠는 있음/없음만)"""
    return {"key_set": secret_vault.has_secret("POLYGON_API_KEY"), "age_sec": round(now - CAL_EXTRA["ts"]) if CAL_EXTRA["ts"] else None,
            "div": len(CAL_EXTRA["div"]), "splits": len(CAL_EXTRA["splits"]), "calls": CAL_EXTRA["calls"], "error": CAL_EXTRA["error"]}
