"""관제 기사 목록 연결."""

def news_items():
    try:
        from news.service import NEWS
        return NEWS.get() or []
    except Exception: return []
