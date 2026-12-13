# """강진 모니터 요청 간격."""
# import time

# import requests

# from seismic.monitor.state import LINE

# KMONI = "http://www.kmoni.bosai.go.jp"
# HTTP = requests.Session()
# HTTP.headers.update({"User-Agent": "Mozilla/5.0 (AISiLa Terminal; personal viewer)"})

# GAP = 0.12  # 초. 강진 모니터로 나가는 요청 사이의 최소 간격 (여러 화면이 열려 있어도 한 줄로)

# LAST = {"at": 0.0}


# def get(path, timeout=6):
#     """강진 모니터에 한 줄로 (요청 사이 GAP초). 실패하면 RuntimeError (주소는 싣지 않는다)"""
#     with LINE:
#         wait = LAST["at"] + GAP - time.time()
#         if wait > 0: time.sleep(wait)
#         try: res = HTTP.get(KMONI + path, timeout=timeout)
#         except Exception as e: raise RuntimeError(f"강진 모니터에 닿지 못했습니다 ({type(e).__name__})") from None
#         finally: LAST["at"] = time.time()
#     return res
