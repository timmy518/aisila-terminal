"""소셜 검색·노출 API."""
import time

from fastapi import APIRouter

from markets.settings import settings
from social.catalog import FEEDS_SOCIAL
from social.fetcher import SOCIAL_STATE
from social.hosts import _host_val
from social.posts import social_plat
from social.service import SOCIAL
from social.throttle import SOCIAL_429, SOCIAL_GAP_NOW, SOCIAL_PAUSE, SOCIAL_SEND_GAP
from translation.cache import _tr_cache
from translation.engines import TR, _tr_configured, _tr_ready
from translation.service import translations_for

router = APIRouter()

@router.get("/news/social")
def get_social(grp: str = "", plat: str = "", q: str = "", limit: int = 1000, tr: int = 150):
    """뉴스 탭 '소셜·OSINT'(10-27): 소셜 계정 글만(최근 48시간). 계정이 수천 곳이라 서버에서 거른다 —
    grp: 묶음(쉼표로 여러 개, 비면 전부) · plat: bsky·truth·rss(비면 전부) · q: 낱말(글·번역·계정 이름, |로 여러 개) · limit: 최신 몇 건(최대 1,000).
    tr: 번역할 글 수 — 화면에 띄워진 위쪽 글만 번역한다(사용자 "화면에 띄워지는건들만 하도록해"). 화면이 내려 볼수록 늘려서 다시 묻는다.
    counts: 계정 수·글 있는 계정·오류 계정·전체 글·조건에 맞는 글·묶음별·출처별 글 수"""
    items = SOCIAL.get() or []
    grps = {g for g in grp.split(",") if g}
    words = [w.strip().lower() for w in q.split("|") if len(w.strip()) >= 2][:10]
    ko = _tr_cache() if words else {}

    def keep(i):
        if grps and i["grp"] not in grps: return False
        if plat and i.get("plat") != plat: return False
        return not words or any(w in (i["title"] + " " + ko.get(i["title"], "") + " " + i["src"]).lower() for w in words)

    matched = [i for i in items if keep(i)]
    picked = matched[:max(1, min(limit, 1000))]
    by_grp, by_plat = {}, {}
    for i in items:
        by_grp[i["grp"]] = by_grp.get(i["grp"], 0) + 1
        by_plat[i.get("plat", "")] = by_plat.get(i.get("plat", ""), 0) + 1
    states = [SOCIAL_STATE.get(f[1], {}) for f in FEEDS_SOCIAL]
    kinds = {}  # 오류 종류별 계정 수 (10-28: 오류 수만 보여 원인을 짐작해야 했다) — 'HTTP 429 (30분 쉬는 중)'·'ReadTimeout' 처럼 앞부분만, 플랫폼별로
    for f, s in zip(FEEDS_SOCIAL, states):
        if s.get("error"): k = f"{social_plat(f[1])} {s['error'].split(':')[0][:40]}"; kinds[k] = kinds.get(k, 0) + 1
    counts = {"accounts": len(FEEDS_SOCIAL), "with_posts": sum(1 for s in states if s.get("items")), "errors": sum(1 for s in states if s.get("error")),
              "error_kinds": kinds, "total": len(items), "matched": len(matched), "by_grp": by_grp, "by_plat": by_plat,
              "throttle": {h: {"gap": round(max(_host_val(SOCIAL_SEND_GAP, h, 0), SOCIAL_GAP_NOW.get(h, 0.0)), 2), "paused_sec": int(max(0.0, SOCIAL_PAUSE.get(h, 0.0) - time.time())),
                               "429_in_10min": SOCIAL_429.get(h, (0, 0.0))[0] if time.time() - SOCIAL_429.get(h, (0, 0.0))[1] < 600 else 0}
                           for h in sorted(set(SOCIAL_GAP_NOW) | set(SOCIAL_PAUSE))}}  # 10-28: 429 로 멈춘 사이트·지금 간격
    conf = settings()
    if not _tr_configured(conf): return {"ts": SOCIAL.ts, "items": picked, "counts": counts, "translating": False}
    shown = picked[:max(0, min(tr, len(picked)))]  # 화면에 띄워진 만큼만 번역 (그 아래는 이미 번역돼 있으면 붙이고, 아니면 원문)
    done = translations_for([i["title"] for i in shown if i["lang"] != "ko"])
    missing = any(i["lang"] != "ko" and i["title"] not in done for i in shown)
    out = [dict(i, ko=done[i["title"]]) if i["lang"] != "ko" and i["title"] in done else i for i in picked]
    return {"ts": SOCIAL.ts, "items": out, "counts": counts, "translating": (TR["busy"] or bool(_tr_ready(conf))) and missing}
