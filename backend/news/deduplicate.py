"""기사 중복 제거."""
import re
import unicodedata

from news.sources.exceptions import NEWS_MAX_AGE
from news.sources.search import GN


def merge_stories(states, now):
    # 같은 제목은 하나만 남긴다. 구글 뉴스(중계 링크)보다 매체 직접 피드가 우선
    merged = [it for s in list(states.values()) for it in s["items"]]
    cutoff, seen, items = now - NEWS_MAX_AGE, set(), []
    for it in sorted(merged, key=lambda i: (i["link"].startswith(GN), -i["ts"])):
        key = re.sub(r"\W+", "", unicodedata.normalize("NFKC", it["title"])).lower()  # 호환 한자(李 등)까지 맞춰서 비교
        if it["ts"] < cutoff or it["id"] in seen or key in seen: continue
        seen.update((it["id"], key))
        items.append(it)
    if not items: raise RuntimeError("수집된 뉴스 없음")
    items.sort(key=lambda i: -i["ts"])
    return items
