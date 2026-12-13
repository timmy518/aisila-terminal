"""RSS·Atom·뉴스 사이트맵 해석."""


def xml_entries(root):
    for node in root.iter():
        kind = node.tag.split("}")[-1]
        if kind not in ("item", "entry", "url"): continue  # RSS는 item, Atom은 entry, 뉴스 사이트맵은 url
        f = {}
        for c in node: f.setdefault(c.tag.split("}")[-1], (c.text or "").strip() or c.get("href", ""))
        sections = [c.text or c.get("term") or "" for c in node if c.tag.split("}")[-1] == "category"]
        if kind == "url":  # 뉴스 사이트맵: RSS가 없는 매체가 검색 엔진용으로 내는 최신 기사 목록. 제목과 시각은 news 묶음 안에 있다 (그 묶음이 없는 url은 기사가 아니다)
            news = next((c for c in node if c.tag.split("}")[-1] == "news"), None)
            if news is None: continue
            for c in news: f[c.tag.split("}")[-1]] = (c.text or "").strip()
            f["link"], f["pubDate"] = f.get("loc", ""), f.get("publication_date") or f.get("lastmod", "")
        yield f, sections
