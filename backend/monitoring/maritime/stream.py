"""선박 정보 연결 관리."""
import json
import time

from credential_tags import _key_tag
from monitoring.config import conf
from monitoring.maritime.records import AIS, _ais_take
from transport.websocket import WebSocket

AIS_TYPES = ["PositionReport", "StandardClassBPositionReport", "ExtendedClassBPositionReport", "LongRangeAisBroadcastMessage", "ShipStaticData", "StaticDataReport"]


def _ais_run(key):
    """보는 사람이 있는 동안만 AISStream에 붙어 있는다 (마지막 요청 뒤 30분까지: 다시 열었을 때 바다가 비어 보이지 않게)."""
    wait, dropped = 5, 0
    while time.time() - AIS["seen"] < 1800 and conf("aisstream_key") == key:
        ws, before = None, AIS["count"]
        try:
            ws = WebSocket("wss://stream.aisstream.io/v0/stream")
            ws.send(json.dumps({"APIKey": key, "BoundingBoxes": [[[-90, -180], [90, 180]]], "FilterMessageTypes": AIS_TYPES}))
            AIS["state"], pruned = "받는 중", time.time()
            while time.time() - AIS["seen"] < 1800:
                text = ws.recv()
                if text is None: break
                _ais_take(text)
                wait = 5
                if time.time() - pruned > 300:
                    pruned = time.time()
                    for mmsi in [k for k, s in list(AIS["ships"].items()) if pruned - s.get("t", pruned) > 43200]: AIS["ships"].pop(mmsi, None)  # 12시간 넘게 소식이 없으면 잊는다
        except PermissionError:
            AIS["state"], AIS["bad"] = "열쇠를 받아 주지 않음", _key_tag(key)
            break
        except Exception as e:
            dropped = 0 if AIS["count"] > before else dropped + 1  # 아무것도 못 받고 끊긴 횟수
            AIS["state"] = "붙자마자 끊깁니다 — 열쇠가 맞는지 확인해 주세요" if dropped >= 3 else f"다시 붙는 중 ({type(e).__name__})"
            time.sleep(300 if dropped >= 3 else wait); wait = min(wait * 2, 300)
        finally:
            if ws: ws.close()
    if AIS["state"] == "받는 중": AIS["state"] = "쉬는 중 (보는 사람이 없음)"
    AIS["thread"] = None
