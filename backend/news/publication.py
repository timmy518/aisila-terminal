"""기사 게시 시각 보정과 유효 기간."""
from news.sources.exceptions import FEED_CLOCK_FIX, NEWS_MAX_AGE, NO_DATE_FEEDS
from news.times import _parse_date


def published_at(f, url, lang, title, link, now, known, seen):
    when = f.get("pubDate") or f.get("date") or f.get("published") or f.get("updated") or ""
    ts = _parse_date(when, lang)
    if not when and url in NO_DATE_FEEDS: ts = seen[link] = (known or {}).get(link) or (now if known is not None else 0)
    if not title or not ts or not link.startswith(("http://", "https://")): return None
    ts += FEED_CLOCK_FIX.get(url, 0)
    if len(when.strip()) == 10:
        # 시각 없이 날짜만 주는 목록(KBC광주방송, 이코노미스트): 서버가 켜진 뒤 새로 나타난 오늘 기사는 처음 본 때를 게시 시각으로 삼는다. 켜질 때 이미 있던 기사는 시각을 알 수 없어 0시로 둔다
        ts = seen[link] = (known or {}).get(link) or (now if known is not None and now - ts < 86400 else ts)
    if ts < now - NEWS_MAX_AGE or ts > now + 600: return None  # 시각이 미래로 찍히는 피드는 목록 맨 위를 차지하므로 버린다
    # 전체기사 피드는 기본 분류(증시)를 믿지 않는다: 기사 주소나 이름표가 경제 구역이라고 알려 주거나 제목에 관련 낱말이 있을 때만 증시로 친다
    return ts
