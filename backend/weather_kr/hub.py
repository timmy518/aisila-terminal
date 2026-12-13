"""기상청 API허브 요청."""
import re
import time

from weather_kr.counters import USE
from weather_kr.errors import KmaError
from weather_kr.hooks import conf
from weather_kr.quota import book, spent
from weather_kr.text import text_of
from weather_kr.transport import HTTP, HUB, HUB_GAP, HUB_LAST, HUB_LINE, UA

def hub(path, params=None, tag="etc", lab=False, cap=8_000_000, timeout=40):
    """기상청 API허브를 한 번 부른다 → (본문, 종류, 잘렸는가). 본문은 cap 바이트까지만 받는다. 200이 아니면 열쇠를 지운 오류 글로 KmaError"""
    key = conf("kma_key")
    if not key: raise KmaError("kma_key가 없습니다")
    book(tag, lab)
    res = None
    HUB_LINE.acquire()  # 기상청은 한 줄로 부른다: 여러 레이어를 한꺼번에 켜도 앞의 것이 끝난 뒤 조금 쉬고 다음 것을 (몰아 부르면 504가 돌아온다)
    try:
        wait = HUB_GAP - (time.time() - HUB_LAST["at"])
        if wait > 0: time.sleep(wait)
        res = HTTP.get(HUB + path, params={**(params or {}), "authKey": key}, headers=UA, timeout=timeout, stream=True)
        parts, size = [], 0
        for part in res.iter_content(65536):  # 한 번에 읽으라고 하면 먼저 온 조각만 주고 끝나는 응답이 있다 (기상청의 nph- 주소들은 길이를 알리지 않고 조금씩 보낸다): 끝날 때까지 이어 읽는다
            parts.append(part); size += len(part)
            if size > cap: break
        body = b"".join(parts)
        status, kind = res.status_code, res.headers.get("Content-Type", "")
    except Exception as e:
        USE["last_error"] = f"{time.strftime('%H:%M')} {tag}: 연결 실패 ({type(e).__name__})"
        raise KmaError(f"기상청 API허브 연결 실패 ({type(e).__name__})") from None  # 원래 오류에는 열쇠가 든 주소가 있어 잇지 않는다
    finally:
        if res is not None: res.close()
        HUB_LAST["at"] = time.time()
        HUB_LINE.release()
    spent(tag, len(body), lab)
    if status != 200:
        said = " ".join(text_of(body[:600]).replace(key, "…").split())
        m = re.search(r'"message"\s*:\s*"([^"]+)"', said)
        USE["last_error"] = f"{time.strftime('%H:%M')} {tag}: HTTP {status} {(m.group(1) if m else said)[:80]}"
        raise KmaError(f"기상청 API허브 HTTP {status}: {(m.group(1) if m else said)[:140]}")
    return body[:cap], kind, len(body) > cap


def hub_text(path, params=None, tag="etc", cap=8_000_000):
    body, _, _ = hub(path, params, tag, cap=cap)
    return text_of(body).replace(conf("kma_key") or "\0", "…")
