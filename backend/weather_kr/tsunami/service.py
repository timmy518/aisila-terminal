"""기상청 지진해일 갱신 요청 관리."""
import threading
import time

from weather_kr.hooks import conf
from weather_kr.tsunami.policy import TSU_EVERY
from weather_kr.tsunami.refresh import tsu_run
from weather_kr.tsunami.state import TSU, TSU_LOCK
from weather_kr.tsunami.view import tsu_view

def tsunami_state():
    """기상청 지진해일 특보·정보의 지금 상태 (60초 보관). 새로 받는 일은 뒤에서(스레드 하나) 하고 부른 쪽은 기다리지 않는다 — 기상청 호출은 다른 레이어와 한 줄로 서고
    한 번에 40초까지 걸릴 수 있어, 지진 알림(/quake/alerts)·알림 띠(/kma/tsunami)가 그동안 같이 멈추지 않게. 처음 받기 전에는 loading. 열쇠가 없거나 못 받아도 꼴을 갖춘 dict (예외 없음)"""
    if not conf("kma_key"): return tsu_view(need="kma_key")
    go = False
    with TSU_LOCK:
        if not TSU["busy"] and time.time() - TSU["at"] >= TSU_EVERY:
            TSU.update(busy=True, at=time.time()); go = True
    if go:
        try: threading.Thread(target=tsu_run, daemon=True, name="kma_tsunami").start()
        except RuntimeError: tsu_run()  # 스레드를 못 만들면 여기서 받는다
    return tsu_view()
