"""순차 번역의 부분 성공과 실패 처리."""
import time

from claude_translation.state import LOCK, U


def finish_cascade(out, herr, error):
    err = herr if herr is not None else error
    if err is not None:
        with LOCK: U["last_error"] = f"{time.strftime('%H:%M:%S')} {err}"
        if not any(x is not None for x in out): raise err  # 하나도 못 했으면 엔진 실패로 (market.py 가 잠시 쉬고 제미나이로). 일부라도 했으면 그것은 돌려준다
    with LOCK: U["to_next"] += sum(1 for x in out if x is None)
    return out
