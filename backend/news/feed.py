"""개별 뉴스 피드 수집."""
from news.response import defer_response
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
        if defer_response(res, state, now, every):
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
