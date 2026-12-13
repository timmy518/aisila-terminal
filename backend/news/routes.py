"""뉴스 검색·노출 API."""
import time

from fastapi import APIRouter

from markets.settings import settings
from news.service import NEWS, NEWS_ALL, NEWS_SCOPE
from translation.batches import TR_BATCH
from translation.cache import _tr_cache
from translation.engines import TR, _tr_configured, _tr_ready
from translation.service import translations_for

router = APIRouter()

TR_HOLD = 20  # 초. 새 외국어 제목을 번역될 때까지 붙잡아 두는 최대 시간
TR_FIRST = {}  # 아직 번역 안 된 제목 -> 처음 본 시각 (0 = 이미 원문으로 내보냄)


@router.get("/news")
def get_news(scope: str = "market", q: str = "", limit: int = 0):
    """scope=market(기본): 시장 탭용. scope=all: '뉴스' 탭용, 연예·스포츠와 국내 일반 기사까지 주제와 관계없이 전부.
    q: 제목(번역 포함)·매체 이름에서 찾을 낱말, |로 여러 개, 대소문자 무시 (화면의 낱말 감시가 1분마다 부른다 — 걸린 것만 주므로 가볍다).
    limit: 돌려줄 최대 건수. scope=all에서 3,000을 넘기면 서버가 모아 둔 하루치 전부에서 준다 (최대 15,000)"""
    items = NEWS.get() or []
    if scope != "all": items = [i for i in items if i["id"] in NEWS_SCOPE["core"]]
    elif q or limit > 3000: items = NEWS_ALL["items"] or items
    words = [w.strip().lower() for w in q.split("|") if len(w.strip()) >= 2][:30]
    if words:
        ko = _tr_cache()  # 번역된 제목에서도 찾는다 (번역 파일을 읽어 둔 사전)
        hit = lambda i: any(w in f"{i['title']} {ko.get(i['title'], '') if i['lang'] != 'ko' else ''} {i['src']}".lower() for w in words)
        items = [i for i in items if hit(i)]
    if limit > 0: items = items[:min(limit, 15000)]
    conf = settings()
    if not _tr_configured(conf): return {"ts": NEWS.ts, "items": items, "translating": False}
    done = translations_for([i["title"] for i in items if i["lang"] != "ko"])
    working = TR["busy"] or bool(_tr_ready(conf))  # 번역이 돌고 있거나 바로 돌 수 있는 상태
    missing = {i["title"] for i in items if i["lang"] != "ko" and i["title"] not in done}
    for title in [t for t in TR_FIRST if t not in missing]: del TR_FIRST[title]
    # 새로 들어온 영어 제목은 잠깐 붙잡았다가 번역된 채로 내보낸다 (영어로 떴다가 바뀌지 않게).
    # 밀린 게 많거나(서버를 막 켰을 때) 번역이 멈춰 있으면 붙잡지 않고 영어로 먼저 보여준다
    hold, now, out = working and len(missing) <= TR_BATCH, time.time(), []
    for i in items:
        title = i["title"]
        if i["lang"] == "ko": out.append(i)
        elif title in done: out.append({**i, "ko": done[title]})
        elif hold and now - TR_FIRST.setdefault(title, now) < TR_HOLD: continue
        else:
            TR_FIRST[title] = 0  # 한 번 영어로 내보낸 제목은 다시 붙잡지 않는다 (목록에서 사라졌다 나타나지 않게)
            out.append(i)
    return {"ts": NEWS.ts, "items": out, "translating": working and bool(missing)}
