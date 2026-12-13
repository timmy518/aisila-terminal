# """실사용 속보 알림 캐시."""
# import time

# import jp_quake
# from monitoring.quake_cache import C

# def eew_now():
#     """강진 모니터의 긴급지진속보 (3초 보관)"""
#     at, e = C["eew"]
#     if time.time() - at < 3: return e
#     try: e = jp_quake.eew_at(jp_quake.now_t())
#     except Exception: e = None
#     C["eew"] = (time.time(), e)
#     return e
