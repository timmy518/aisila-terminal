"""피드 수집 예약·중복 방지."""
import random
import time
from concurrent.futures import ThreadPoolExecutor, wait

from news.catalog import FEEDS, STAGGER_FEEDS
from news.feed import FEED_STATE, _fetch_feed


FEED_POOL = ThreadPoolExecutor(max_workers=60)


def poll_feeds():
    now, due = time.time(), []
    for feed in FEEDS:
        state = FEED_STATE.setdefault(feed[1], {"items": [], "next": now + random.uniform(20, 600) if feed[1] in STAGGER_FEEDS else 0.0, "cond": {}, "error": None})
        if state["next"] <= now:
            state["next"] = now + 60  # 수집이 끝나기 전에 다시 걸리지 않게 미리 미뤄둔다
            due.append(feed)
    cold = not any(s["items"] for s in FEED_STATE.values())
    # 느린 피드는 기다리지 않는다. 뒤에서 마저 받고 다음 회차에 합쳐진다
    wait([FEED_POOL.submit(_fetch_feed, feed) for feed in due], timeout=12 if cold else 4)
    return now
