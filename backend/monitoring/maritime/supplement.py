"""선박 보조 자료 접근."""
import math
import struct
import time

import requests

from monitoring.cache import MEM, cached
from monitoring.http import BROWSER

VF_KIND = {2: "예인·작업선", 3: "여객선", 4: "화물선", 5: "어선", 6: "유조선", 7: "관공선·군함"}  # 우리가 AIS 선종을 아는 배 836척과 맞대어 확인한 값. 0과 1은 레저·미상 등 기타
VF_GATE = {"at": 0.0}


def web_ships(box, zoom):
    # 게시용에서는 웹 지도 내부 자료를 수집하지 않습니다.
    return []
    # """VesselFinder의 공개 지도가 쓰는 주소에서 화면 범위의 배를 받는다 (사용자 지시로 넣은 비공식 통로: 개인·비상업 용도, 로그인이나 봇 검사는 넘지 않는다).
    # 그쪽 지도처럼 화면 범위와 배율을 주면, 배율이 낮을 때는 그쪽에서 추려서 준다. 속도는 오지 않는다.
    # 자료 짜임새(2026-10 확인): 머리 12바이트 뒤로 기록이 이어진다 — 표시 2바이트, 식별번호(MMSI) 4, 위도 4, 경도 4(60만분의 1도), 위치의 나이(분) 1, 이름 길이 1, 이름.
    # 표시 2바이트: 0x2000이 서 있으면 멈춘 배, 아니면 (표시 >> 7) & 63 에 5.625를 곱한 것이 뱃머리 방향. (표시 >> 4) & 7 이 선종(VF_KIND). 방향과 멈춤 표시도 같은 배들의 AIS 침로·속도와 맞는 것을 확인했다.
    # 막히거나 짜임새가 바뀌면 빈 목록을 내고 AIS로 받은 배만 보여 준다. 끄려면 settings.json에 "ships_web": "off"."""
    # box = [math.floor(box[0] * 4) / 4, math.floor(box[1] * 4) / 4, math.ceil(box[2] * 4) / 4, math.ceil(box[3] * 4) / 4]  # 0.25도 격자에 맞춰 가까운 요청끼리 캐시를 같이 쓴다
    # key = f"webships:{zoom}:{','.join(map(str, box))}"
    # def make():
    #     b = [int(v * 600000) for v in box]
    #     res = requests.get(f"https://www.vesselfinder.com/api/pub/mp2?bbox={b[0]},{b[1]},{b[2]},{b[3]}&zoom={zoom}&mmsi=0&show_names=1", headers={**BROWSER, "Referer": "https://www.vesselfinder.com/"}, timeout=20)
    #     if res.status_code != 200 or res.content[:1] == b"<": raise RuntimeError(f"VesselFinder {res.status_code}")
    #     data, rows, i, now = res.content, [], 12, int(time.time())
    #     while i + 16 <= len(data):
    #         flags, mmsi, lat, lon, age, n = struct.unpack(">HIiiBB", data[i:i + 16])
    #         name = data[i + 16:i + 16 + n].decode("utf-8", "replace").strip()
    #         i += 16 + n
    #         if not (-54000000 <= lat <= 54000000 and -108000000 <= lon <= 108000000): raise RuntimeError("VesselFinder 자료 짜임새가 바뀜")
    #         rows.append([round(lon / 600000, 4), round(lat / 600000, 4), 0 if flags & 0x2000 else round(((flags >> 7) & 63) * 5.625), "", name, 0, mmsi, "", now - age * 60, VF_KIND.get((flags >> 4) & 7, "기타"), ""])
    #     return rows
    # hit = MEM.get(key)
    # if not (hit and time.time() - hit[0] < 60):
    #     if time.time() - VF_GATE["at"] < 2: return hit[1] if hit else []  # 지도를 연달아 옮길 때 그쪽을 두드리지 않게, 2초에 한 번만 새로 받는다
    #     VF_GATE["at"] = time.time()
    # return cached(key, 60, make)
