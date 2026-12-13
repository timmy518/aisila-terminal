"""소셜 글 갱신·병합."""
from social.merge import merge_posts
from social.dispatch_order import order_by_delay
from social.due_feeds import reserve_due
from social.initial_queue import initialize_feeds
import time
from concurrent.futures import ThreadPoolExecutor, wait

from markets.cache import Cache
from social.catalog import FEEDS_SOCIAL
from social.fetcher import SOCIAL_STATE
from social.pacing import _fetch_social_paced

SOCIAL_POOL = ThreadPoolExecutor(max_workers=8)  # 소셜 전용 일꾼 (10-28: 뉴스 피드 1,500개와 FEED_POOL 을 같이 쓰면 재시작 직후 소셜이 뒤로 밀렸다)


def load_social():
    now = time.time()
    cold = not any(s["items"] for s in SOCIAL_STATE.values())
    initialize_feeds(FEEDS_SOCIAL, SOCIAL_STATE, now)
    due = reserve_due(FEEDS_SOCIAL, SOCIAL_STATE, now)
    due = order_by_delay(due)
    wait([SOCIAL_POOL.submit(_fetch_social_paced, feed) for feed in due], timeout=30 if cold else 10)  # 처음 한 번은 30초까지 기다려 첫 화면부터 채운다
    return merge_posts(SOCIAL_STATE)


SOCIAL = Cache("소셜", load_social, 60)  # 뉴스 탭 '소셜·OSINT' (10-27)
