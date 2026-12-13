"""기상청 지진해일 발표 갱신."""
import time

from weather_kr.hub import hub_text
from weather_kr.tsunami.bulletins import parse_tsunami
from weather_kr.tsunami.clean import tsu_fail
from weather_kr.tsunami.delivery import tsunami_messages
from weather_kr.tsunami.hold import tsu_hold
from weather_kr.tsunami.policy import TSU_LATEST, TSU_MSG_EVERY
from weather_kr.tsunami.state import TSU
from weather_kr.tsunami.times import tsu_current

def tsunami_refresh():
    """최근 발표 한 건을 받아 TSU 를 고친다. 24시간 안의 발표면 통보문도(5분마다). 예외를 내지 않는다 — 못 받으면 받아 둔 것을 그대로 두고 오류만 적는다"""
    try:
        recs, said = parse_tsunami(hub_text(*TSU_LATEST, tag="tsunami", cap=500_000))
        if recs or "등록된" in said:
            TSU.update(ok_at=time.time(), recs=recs, said=said, error="")
            tsu_hold(recs)
        else: TSU["error"] = time.strftime("%H:%M") + " " + said  # 꼴이 바뀌었거나 엉뚱한 응답 — 받아 둔 것을 그대로 둔다
    except Exception as e: TSU["error"] = tsu_fail(e)
    r, now = (TSU["recs"] or [None])[0], time.time()
    if tsu_current(r, now) and (TSU["msg_for"] != r["issued"] or now - TSU["msg_at"] >= TSU_MSG_EVERY):
        TSU.update(msg_at=now, msg_for=r["issued"])
        try: TSU.update(msgs=tsunami_messages(), msg_error="")
        except Exception as e: TSU["msg_error"] = tsu_fail(e)


def tsu_run():
    try: tsunami_refresh()
    finally: TSU["busy"] = False
