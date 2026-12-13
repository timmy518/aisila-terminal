"""뉴스 응답 항목과 속보 표시."""
import hashlib

from news.sources.exceptions import FLASH_FEEDS


def article_record(title, link, name, item_lang, cat, ts, now, core, url):
    item = {"id": hashlib.md5(link.encode()).hexdigest()[:10], "title": title, "link": link, "src": name,
            "lang": item_lang, "cat": cat, "ts": int(min(ts, now))}
    if not core: item["wide"] = 1  # 시장 탭에는 안 나가고 '뉴스' 탭에만 나가는 기사 (연예·스포츠, 국내 일반)
    elif url in FLASH_FEEDS: item["flash"] = 1  # 속보 전용 피드라도 연예·생활 기사까지 속보로 치지는 않는다
    return item
