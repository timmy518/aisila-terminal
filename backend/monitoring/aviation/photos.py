"""항공 사진 출처와 축소판."""
import requests

from monitoring.http import BROWSER


def photo_list(hexid):  # airport-data.com의 공개 API: 사진 축소판과 찍은 사람, 원본 쪽 주소
    res = requests.get("https://airport-data.com/api/ac_thumb.json", params={"m": hexid.upper(), "n": 6}, headers=BROWSER, timeout=15)
    return [{"img": d.get("image"), "link": d.get("link"), "by": d.get("photographer")} for d in (res.json().get("data") or []) if d.get("image")] if res.status_code == 200 else []
