# """강진 모니터 시각 동기화."""
# import time
# from datetime import datetime

# from seismic.monitor.client import get
# from seismic.monitor.state import LOCK
# from seismic.monitor.times import JST, stamp

# SYNC_EVERY, LAG = 15, 1  # 초. 강진 모니터 시각을 다시 맞추는 간격 · 그림이 올라오기를 기다리는 몫
# CLOCK = {"offset": None, "at": 0.0, "error": ""}  # offset = 강진 모니터 시각 - 이 서버 시각 (초)


# def now_t():
#     """강진 모니터의 지금 시각 (그림이 올라와 있을 만한 것). 15초마다 latest.json으로 맞춘다"""
#     with LOCK:
#         if CLOCK["offset"] is None or time.time() - CLOCK["at"] > SYNC_EVERY:
#             try:
#                 body = get("/webservice/server/pros/latest.json").json()
#                 latest = datetime.strptime(body["latest_time"], "%Y/%m/%d %H:%M:%S").replace(tzinfo=JST)
#                 CLOCK.update(offset=latest.timestamp() - time.time(), at=time.time(), error="")
#             except Exception as e:
#                 CLOCK["error"] = str(e)[:120] if isinstance(e, RuntimeError) else f"강진 모니터 시각을 읽지 못했습니다 ({type(e).__name__})"
#                 if CLOCK["offset"] is None: raise RuntimeError(CLOCK["error"]) from None
#                 CLOCK["at"] = time.time() - SYNC_EVERY + 5  # 5초 뒤 다시
#         return stamp(datetime.fromtimestamp(int(time.time() + CLOCK["offset"]) - LAG, JST))
