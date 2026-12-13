"""OpenSky 응답 처리."""
import time

from monitoring.aviation.auth import _token
from monitoring.aviation.pacing import OPENSKY
from monitoring.http import BROWSER, fetch

MIL_RANGES = [(0xadf7c8, 0xafffff), (0x43c000, 0x43cfff), (0x3e8000, 0x3ebfff), (0x3f4000, 0x3fbfff), (0x3a8000, 0x3affff), (0x3b0000, 0x3bffff), (0x33ff00, 0x33ffff), (0x350000, 0x37ffff), (0xc20000, 0xc3ffff),
              (0x7cf800, 0x7cfaff), (0x480000, 0x480fff), (0x478100, 0x4781ff), (0x4b7000, 0x4b7fff), (0x738a00, 0x738aff), (0x4b8200, 0x4b82ff), (0x44f000, 0x44ffff), (0x48d800, 0x48d87f), (0x497c00, 0x497cff),
              (0x45f400, 0x45f4ff), (0x468000, 0x4683ff)]  # 미국·영국·독일·프랑스·이탈리아·스페인·캐나다·호주·네덜란드·노르웨이·스위스·이스라엘·튀르키예·벨기에·폴란드·포르투갈·덴마크·그리스


def is_mil(hexid):
    try: n = int(hexid, 16)
    except (TypeError, ValueError): return False
    return any(lo <= n <= hi for lo, hi in MIL_RANGES)


def _opensky(box=None):
    """OpenSky의 지금 위치들. box(서, 남, 동, 북)를 주면 그 범위만 받아 크레딧을 아낀다."""
    token = _token()
    res = fetch("https://opensky-network.org/api/states/all", timeout=45, params={"lamin": box[1], "lomin": box[0], "lamax": box[3], "lomax": box[2]} if box else None,
                headers={**BROWSER, "Authorization": f"Bearer {token}"} if token else None)
    left = str(res.headers.get("X-Rate-Limit-Remaining") or "")
    if left.isdigit(): OPENSKY["left"] = int(left)
    body = res.json()
    at = body.get("time") or int(time.time())
    rows = [[round(s[5], 3), round(s[6], 3), round(s[10] or 0), int((s[7] or 0) * 3.281), round((s[9] or 0) * 1.944), (s[1] or "").strip(), s[0], "", "", 1 if is_mil(s[0]) else 0, s[14] or "", 1 if s[8] else 0, "", max(0, int(at - (s[3] or at)))]
            for s in body.get("states") or [] if s[5] is not None and s[6] is not None]
    return rows, body.get("time") or int(time.time())
