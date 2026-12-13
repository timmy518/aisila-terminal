"""개별 뉴스 피드 수집."""
from news.parse import parse_entries
import random
import time
import xml.etree.ElementTree as ET

from markets.http import SESSION

FEED_STATE = {}  # 주소 -> {items, next(다음 수집 시각), cond(ETag 등), error}


def _fetch_feed(feed):
    _, url, _, _, every = feed
    state, now = FEED_STATE[url], time.time()
    try:
        res = SESSION.get(url, headers=state["cond"], timeout=8)
        if res.status_code == 304:  # 바뀐 게 없으면 본문 없이 끝난다
            state.update(next=now + every, error=None, blocked=0)  # 304 도 사이트가 답한 것 — 앞서 실패한 표시(error·401/403/404/405/410 이어진 수)를 지운다. 안 지우면 한 번 끊긴 피드가 새 기사가 올라와 200 을 받을 때까지 '지금 실패'(/status 피드.failing)에 남는다
            return
        if res.status_code in (401, 403, 404, 405, 410):  # 막는다(401·403)·없다(404·410)·안 받는다(405)는 뜻. 5분마다 다시 두드리지 않고 30분, 1시간, 2시간 … 길어도 6시간 쉰다 (풀리면 다음 수집 때 저절로 돌아온다)
            # 404·405·410 은 11-12 에 보탬: 미 대사관·국무부·연준 누리집이 이 서버에만 405·404 를 주는데(다른 곳에선 받아짐), 5분마다 다시 부르면 빈도로 막는 규칙일 때 막힘을 스스로 이어 간다
            state["blocked"] = state.get("blocked", 0) + 1
            state["next"], state["error"] = now + min(1800 * 2 ** (state["blocked"] - 1), 6 * 3600), f"HTTP {res.status_code} ({'사이트가 막아서' if res.status_code in (401, 403) else '받지 못해'} 쉬는 중)"
            return
        if res.status_code == 429:  # 너무 자주 불렀다는 뜻. 서버가 알려준 시간(없으면 15분, 길어도 1시간) 동안 쉰다
            retry = res.headers.get("Retry-After", "")
            state["next"], state["error"] = now + min(3600, max(900, int(retry) if retry.isdigit() else 900)), "HTTP 429 (요청이 너무 잦아 쉬는 중)"
            return
        res.raise_for_status()
        root = ET.fromstring(res.content)
    except Exception as e:
        state["next"], state["error"] = now + 300, f"{type(e).__name__}: {e}"[:200]  # 막히거나 죽은 피드는 5분 쉰다
        return
    cond = {"If-None-Match": res.headers.get("ETag"), "If-Modified-Since": res.headers.get("Last-Modified")}

    items, dropped, seen = parse_entries(root, feed, state, now)
    state.update(items=items, dropped=dropped, seen=seen, blocked=0, cond={k: v for k, v in cond.items() if v}, error=None,
                 next=now + every * random.uniform(0.85, 1.15))  # 피드들이 한꺼번에 몰리지 않게 조금씩 어긋나게
