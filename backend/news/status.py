"""뉴스 피드 상태 보고."""
from urllib.parse import urlsplit
import re
from news.catalog import FEEDS
from news.feed import FEED_STATE
from news.service import NEWS, NEWS_SCOPE


def failing_feeds(states):
    """Identify a failed source without returning access URLs or exception payloads."""
    errors = {}
    for index, (address, state) in enumerate(states.items(), 1):
        problem = state.get("error")
        if not problem:
            continue
        try:
            host = urlsplit(address).hostname or "feed"
        except ValueError:
            host = "feed"
        status = re.match(r"HTTP [1-5][0-9]{2}\b", str(problem))
        reason = status[0] if status else "수집 실패"
        errors[f"{host} #{index}"] = reason
    return errors


def feed_status():
    states = FEED_STATE.copy()
    status = {}
    status["피드"] = {"total": len(FEEDS), "with_items": sum(1 for s in states.values() if s["items"]),
                    "filtered_out": sum(s.get("dropped", 0) for s in states.values()),  # 지금 피드에 있는 기사 중 아예 버린 수 (안내·홍보·외국어판)
                    "news_tab_only": sum(1 for i in NEWS.data or [] if i.get("wide")), "market_tab": len(NEWS_SCOPE["core"]),  # '뉴스' 탭에만 나가는 기사 수(연예·스포츠, 국내 일반), 시장 탭 기사 수
                    "failing": failing_feeds(states)}
    return status
