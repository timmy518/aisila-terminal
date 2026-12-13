"""개별 뉴스 피드 수집."""
import hashlib
import html
import random
import time
import xml.etree.ElementTree as ET

from markets.http import SESSION
from news.catalog import WIDE_FEEDS
from news.categories import RE_PHOTO, item_cat
from news.headlines import clean_title
from news.notices import _is_junk
from news.scripts import RE_HANGUL
from news.sources.exceptions import (
    FEED_CLOCK_FIX,
    FLASH_FEEDS,
    GN_BLOCK,
    GN_RENAME,
    MIXED_FEEDS,
    NEWS_MAX_AGE,
    NO_DATE_FEEDS,
)
from news.times import _parse_date

FEED_STATE = {}  # 주소 -> {items, next(다음 수집 시각), cond(ETag 등), error}


def _fetch_feed(feed):
    src, url, lang, default_cat, every = feed
    state, now = FEED_STATE[url], time.time()
    try:
        res = SESSION.get(url, headers=state["cond"], timeout=8)
        if res.status_code == 304:  # 바뀐 게 없으면 본문 없이 끝난다
            state.update(next=now + every, error=None, blocked=0)  # 304 도 사이트가 답한 것 — 앞서 실패한 표시(error·401/403/404/405/410 이어진 수)를 지운다. 안 지우면 한 번 끊긴 피드가 새 기사가 올라와 200 을 받을 때까지 '지금 실패'(/status 피드.failing)에 남는다
            return
        if res.status_code in (401, 403, 404, 405, 410):  # 막는다(401·403)·없다(404·410)·안 받는다(405)는 뜻. 5분마다 다시 두드리지 않고 30분, 1시간, 2시간 … 길어도 6시간 쉰다 (풀리면 다음 수집 때 저절로 돌아온다)
            # 404·405·410 은 11-12 에 보탬: 미 대사관·국무부·연준 누리집이 이 서버에만 405·404 를 주는데(다른 곳에선 받아짐), 5분마다 다시 부르면 빈도로 막는 규칙일 때 막힘을 스스로 이어 간다
            state["blocked"] = state.get("blocked", 0) + 1
            state["next"], state["error"] = now + min(1800 * 2 ** (state["blocked"] - 1), 6 * 3600), f"HTTP {res.status_code} ({'사이트가 막아서' if res.status_code in (401, 403) else '받지 못해'} 쉬는 중)"
            return
        if res.status_code == 429:  # 너무 자주 불렀다는 뜻. 서버가 알려준 시간(없으면 15분, 길어도 1시간) 동안 쉰다
            retry = res.headers.get("Retry-After", "")
            state["next"], state["error"] = now + min(3600, max(900, int(retry) if retry.isdigit() else 900)), "HTTP 429 (요청이 너무 잦아 쉬는 중)"
            return
        res.raise_for_status()
        root = ET.fromstring(res.content)
    except Exception as e:
        state["next"], state["error"] = now + 300, f"{type(e).__name__}: {e}"[:200]  # 막히거나 죽은 피드는 5분 쉰다
        return
    cond = {"If-None-Match": res.headers.get("ETag"), "If-Modified-Since": res.headers.get("Last-Modified")}

    items, dropped = [], 0
    known, seen = state.get("seen"), {}  # 날짜만 주는 목록에서 기사를 처음 본 때. 서버가 켜지고 첫 수집이면 known은 None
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
        title = clean_title(f.get("title", ""))
        link, name, item_lang = html.unescape(f.get("link", "")), src, lang  # 주소의 '&'를 두 번 감싸 보내는 피드가 있다
        if link.startswith("null/"): link = "https://" + url.split("/")[2] + link[4:]  # 사이트 주소 없이 'null/article/…'로 보내는 피드 (산케이, 10-26)
        if src is None:  # 구글 뉴스: 매체 이름이 항목에 있고 제목 끝에도 붙어 있다
            raw_name = f.get("source", "")
            name = GN_RENAME.get(raw_name, raw_name)
            if not name or name in GN_BLOCK: continue
            if title.endswith(" - " + raw_name): title = title[:-len(raw_name) - 3]
            if RE_HANGUL.search(title): item_lang = "ko"
        elif title.startswith(src + ": "):  # 제목 앞에 매체 이름을 붙여 보내는 피드 (FinancialJuice)
            title = title[len(src) + 2:]
        when = f.get("pubDate") or f.get("date") or f.get("published") or f.get("updated") or ""
        ts = _parse_date(when, lang)
        if not when and url in NO_DATE_FEEDS: ts = seen[link] = (known or {}).get(link) or (now if known is not None else 0)
        if not title or not ts or not link.startswith(("http://", "https://")): continue
        ts += FEED_CLOCK_FIX.get(url, 0)
        if len(when.strip()) == 10:
            # 시각 없이 날짜만 주는 목록(KBC광주방송, 이코노미스트): 서버가 켜진 뒤 새로 나타난 오늘 기사는 처음 본 때를 게시 시각으로 삼는다. 켜질 때 이미 있던 기사는 시각을 알 수 없어 0시로 둔다
            ts = seen[link] = (known or {}).get(link) or (now if known is not None and now - ts < 86400 else ts)
        if ts < now - NEWS_MAX_AGE or ts > now + 600: continue  # 시각이 미래로 찍히는 피드는 목록 맨 위를 차지하므로 버린다
        # 전체기사 피드는 기본 분류(증시)를 믿지 않는다: 기사 주소나 이름표가 경제 구역이라고 알려 주거나 제목에 관련 낱말이 있을 때만 증시로 친다
        if default_cat == "soft":  # 연예·스포츠 구역 피드: 기사를 통째로 그 분류로 친다 (안내·홍보와 사진 설명은 다른 피드와 같이 뺀다)
            cat, core = (None, False) if _is_junk(title, link, item_lang) or RE_PHOTO.search(title) else ("soft", False)
        else:
            cat, core = item_cat(title, link, sections, item_lang, "general" if url in MIXED_FEEDS and default_cat == "market" else default_cat)
            if core and cat == "general" and url in WIDE_FEEDS: core = False  # 세계 매체 묶음(10-26)의 일반 기사는 '뉴스' 탭에만
        if not cat:
            dropped += 1
            continue
        item = {"id": hashlib.md5(link.encode()).hexdigest()[:10], "title": title, "link": link, "src": name,
                "lang": item_lang, "cat": cat, "ts": int(min(ts, now))}
        if not core: item["wide"] = 1  # 시장 탭에는 안 나가고 '뉴스' 탭에만 나가는 기사 (연예·스포츠, 국내 일반)
        elif url in FLASH_FEEDS: item["flash"] = 1  # 속보 전용 피드라도 연예·생활 기사까지 속보로 치지는 않는다
        items.append(item)
    state.update(items=items, dropped=dropped, seen=seen, blocked=0, cond={k: v for k, v in cond.items() if v}, error=None,
                 next=now + every * random.uniform(0.85, 1.15))  # 피드들이 한꺼번에 몰리지 않게 조금씩 어긋나게
