# """강진 모니터 시각별 영상."""
# from seismic.monitor.client import get
# from seismic.monitor.state import PICS

# IMG = {"rt": "/data/map_img/RealTimeImg/jma_s/{d}/{t}.jma_s.gif", "ps": "/data/map_img/PSWaveImg/eew/{d}/{t}.eew.gif", "est": "/data/map_img/EstShindoImg/eew/{d}/{t}.eew.gif"}


# def picture(kind, t):
#     """그 초의 그림 (없으면 None). 같은 초는 한 번만 받는다. 닿지 못하면 RuntimeError"""
#     key = (kind, t)
#     body = PICS.get(key)
#     if body is None:
#         res = get(IMG[kind].format(d=t[:8], t=t))
#         if res.status_code != 200 or not res.content.startswith(b"GIF"): return None
#         body = res.content
#         if len(PICS) > 240:
#             for old in sorted(PICS, key=lambda k: k[1])[:120]: del PICS[old]
#         PICS[key] = body
#     return body
