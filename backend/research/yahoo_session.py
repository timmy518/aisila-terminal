"""Yahoo 리서치 세션."""
import threading

import requests

from markets.http import HEADERS

YAHOO = {"session": None, "crumb": None, "lock": threading.Lock()}


def _yahoo_session(renew=False):
    """Yahoo 종목 요약은 쿠키와 인증값(crumb)이 있어야 열린다. 한 번 받아 두고 막히면 다시 받는다."""
    with YAHOO["lock"]:
        if renew or YAHOO["crumb"] is None:
            s = requests.Session()
            s.headers.update(HEADERS)
            s.get("https://fc.yahoo.com", timeout=10)  # 쿠키만 받으면 된다 (응답 자체는 404)
            crumb = s.get("https://query1.finance.yahoo.com/v1/test/getcrumb", timeout=10).text.strip()
            if not crumb or "<" in crumb or len(crumb) > 40: raise RuntimeError("Yahoo 인증값을 받지 못함")
            YAHOO.update(session=s, crumb=crumb)
        return YAHOO["session"], YAHOO["crumb"]
