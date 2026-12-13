"""미국 SEC 요청 간격·재시도."""
import re
import threading
import time

import requests

import secret_vault

# ---- SEC EDGAR 직접 조회 (공시의 1순위 경로)
# SEC는 자동 조회에 연락처를 밝힌 User-Agent를 요구한다. data/settings.json의 sec_contact(이메일)가 있어야 켜지고, 없으면 나스닥 경유만 쓴다.
# 허용 한도는 초당 10회이고 넘으면 그 IP의 접속이 잠시 제한된다. 여기서는 한 번에 하나씩, 간격을 두고 보낸다
SEC = {"lock": threading.Lock(), "last": 0.0, "skip": 0.0, "fails": 0, "ciks": None, "ciks_ts": 0.0, "error": None, "ok": 0.0}
SEC_GAP = 0.25  # 초. SEC 요청 사이의 최소 간격


class SecResting(RuntimeError): pass  # 거부된 뒤 쉬는 동안. 이때는 SEC를 부르지 않는다


def sec_get(url):
    contact = secret_vault.get_secret("sec_contact")
    if not contact: raise RuntimeError("sec_contact 미설정")
    if SEC["skip"] > time.time(): raise SecResting("SEC 접속을 쉬는 중")
    with SEC["lock"]:
        gap = SEC["last"] + SEC_GAP - time.time()
        if gap > 0: time.sleep(gap)
        try: res = requests.get(url, headers={"User-Agent": f"AISiLa Terminal {contact}", "Accept-Encoding": "gzip, deflate"}, timeout=15)
        finally: SEC["last"] = time.time()
    if res.status_code in (403, 429):
        # 거부당하면 쉬는 시간을 늘려 간다 (15분 → 1시간 → 4시간 → 6시간). 거부된 상태에서 자꾸 부르면 풀리지 않는다
        SEC["fails"] += 1
        SEC["skip"] = time.time() + min(6 * 3600, 900 * 4 ** (SEC["fails"] - 1))
        reason = re.search(r"<title>([^<]*)</title>", res.text or "")
        raise RuntimeError(f"HTTP {res.status_code} {reason.group(1).strip() if reason else ''} (거부 {SEC['fails']}회째)")
    res.raise_for_status()
    SEC["fails"] = 0
    return res.json()
