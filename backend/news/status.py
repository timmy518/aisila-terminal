"""뉴스 피드 상태 보고."""
from news.catalog import FEEDS
from news.feed import FEED_STATE
from news.service import NEWS, NEWS_SCOPE


def feed_status():
    status = {}
    status["피드"] = {"total": len(FEEDS), "with_items": sum(1 for s in FEED_STATE.values() if s["items"]),
                    "filtered_out": sum(s.get("dropped", 0) for s in FEED_STATE.values()),  # 지금 피드에 있는 기사 중 아예 버린 수 (안내·홍보·외국어판)
                    "news_tab_only": sum(1 for i in NEWS.data or [] if i.get("wide")), "market_tab": len(NEWS_SCOPE["core"]),  # '뉴스' 탭에만 나가는 기사 수(연예·스포츠, 국내 일반), 시장 탭 기사 수
                    "failing": {url: s["error"] for url, s in FEED_STATE.items() if s["error"]}}
    return status
