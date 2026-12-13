"""체결 수신과 보조 조회를 끝낼 때 작업 등록을 해제한다."""
from contextlib import contextmanager

from streaming.trades import FH_COND


def start_thread(state, worker):
    """호출자가 FH_COND를 잡고, 중복 시작 여부를 검사한 뒤 호출한다."""
    state["thread"] = worker
    try:
        worker.start()
    except BaseException:
        if state["thread"] is worker:
            state["thread"] = None
        raise


@contextmanager
def running(state):
    worker = state["thread"]
    try:
        yield
    finally:
        with FH_COND:
            if state["thread"] is worker:
                if state["state"] == "받는 중":
                    state["state"] = "쉬는 중 (보는 화면이 없음)"
                state["thread"] = None
