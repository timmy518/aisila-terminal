"""뉴스 캐시·조회 서비스."""
from markets.cache import Cache
from news.deduplicate import merge_stories
from news.feed import FEED_STATE
from news.polling import poll_feeds
from news.selection import visible_ids

NEWS_SCOPE = {"core": set()}  # 시장 탭에 나가는 기사 id. 뉴스 캐시(NEWS)에는 '뉴스' 탭용까지 전부 들어 있다
NEWS_ALL = {"items": []}  # 하루치 전부 (최신 3,000건 밖의 것까지). 뉴스 탭의 '하루치 전부 받기'와 낱말 감시(q)가 쓴다 (2026-10-11)


def load_news():
    now = poll_feeds()
    items = merge_stories(FEED_STATE, now)
    keep, wide = visible_ids(items, now)
    NEWS_SCOPE["core"] = keep
    NEWS_ALL["items"] = items
    return [i for i in items if i["id"] in keep or i["id"] in wide]


NEWS = Cache("뉴스", load_news, 30)
