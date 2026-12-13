"""기사 제목과 매체명 정리."""
import html

from news.headlines import clean_title
from news.scripts import RE_HANGUL
from news.sources.exceptions import GN_BLOCK, GN_RENAME


def attribution(f, src, url, lang):
    title = clean_title(f.get("title", ""))
    link, name, item_lang = html.unescape(f.get("link", "")), src, lang  # 주소의 '&'를 두 번 감싸 보내는 피드가 있다
    if link.startswith("null/"): link = "https://" + url.split("/")[2] + link[4:]  # 사이트 주소 없이 'null/article/…'로 보내는 피드 (산케이, 10-26)
    if src is None:  # 구글 뉴스: 매체 이름이 항목에 있고 제목 끝에도 붙어 있다
        raw_name = f.get("source", "")
        name = GN_RENAME.get(raw_name, raw_name)
        if not name or name in GN_BLOCK: return None
        if title.endswith(" - " + raw_name): title = title[:-len(raw_name) - 3]
        if RE_HANGUL.search(title): item_lang = "ko"
    elif title.startswith(src + ": "):  # 제목 앞에 매체 이름을 붙여 보내는 피드 (FinancialJuice)
        title = title[len(src) + 2:]
    return title, link, name, item_lang
