"""미국 체결 테이프 전환."""
import time

from markets.cache import Cache
from markets.tape_google import _tape_google
from markets.tape_yahoo import _tape_yahoo

TAPE_STATE = {"source": "yahoo"}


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


TAPE = Cache("체결예비", load_tape, lambda: 4 if TAPE_STATE["source"] == "google" else 15)  # Yahoo 조회는 요청 수가 많아 느리게
