"""국내 종목 기사 조회."""
import html
from datetime import datetime

from markets.hours import KST
from markets.http import SESSION


def korean_news(sym):
    res = SESSION.get(f"https://m.stock.naver.com/api/news/stock/{sym[:6]}", params={"page": 1, "pageSize": 20}, timeout=8)
    res.raise_for_status()
    items = []
    for group in res.json():
        for row in group.get("items") or []:
            office, article = row.get("officeId") or "", row.get("articleId") or ""
            if not (office.isdigit() and article.isdigit() and row.get("title")): continue
            try: published = datetime.strptime(row["datetime"], "%Y%m%d%H%M").replace(tzinfo=KST)
            except (KeyError, TypeError, ValueError): continue
            items.append({"title": html.unescape(row["title"]), "lang": "ko", "src": row.get("officeName") or "네이버 뉴스",
                          "link": f"https://n.news.naver.com/mnews/article/{office}/{article}", "ts": int(published.timestamp())})
    return items[:40]
