"""인물별 기사 묶음."""
from fastapi import HTTPException

from monitoring.cache import cached
from monitoring.topics.local import news_items
from monitoring.topics.search import google_news

def live_person(q):
    """인물 이름이 들어간 최근 기사: 시장 탭이 모아 둔 뉴스에서 찾고, 구글 뉴스 검색(한글 이름은 국내, 영문 이름은 해외)으로 보탠다."""
    ko, en = q.get("name", "").strip()[:60], q.get("en", "").strip()[:60]
    if not (ko or en): raise HTTPException(status_code=400, detail="이름이 없습니다")
    def make():
        out = {"mine": sorted(({"title": i["title"], "link": i.get("link"), "src": i.get("src"), "ts": int(i.get("ts") or 0)} for i in news_items() if (ko and ko in i.get("title", "")) or (en and en in i.get("title", ""))), key=lambda a: -a["ts"])[:20], "home": [], "world": []}
        for field, name, locale in (("home", ko, "hl=ko&gl=KR&ceid=KR:ko"), ("world", en, "hl=en-US&gl=US&ceid=US:en")):
            if not name: continue
            try: out[field] = google_news(f'"{name}"', locale)
            except Exception: pass
        return out
    return cached(f"person:{ko}:{en}", 1200, make)
