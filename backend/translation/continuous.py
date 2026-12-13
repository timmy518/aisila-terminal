"""상시 번역 대기열."""
import time

from markets.settings import settings
from news.service import NEWS, NEWS_ALL
from social.service import SOCIAL
from translation.cache import _tr_cache
from translation.dispatch import TR_CLAUDE_NO_SEC
from translation.engines import TR, _haiku_only
from translation.service import translations_for

# ---- 상시 번역 (2026-10-05 사용자 요청): 화면을 보는 사람이 없어도 뉴스를 받아 영어 제목을 번역해 둔다
# data/settings.json의 translate_always가 true일 때만 돈다. 값을 매번 다시 읽으므로 false로 바꾸면 재시작 없이 1분 안에 멈추고,
# 그러면 예전처럼 화면이 뉴스를 받을 때만 번역한다 (되돌리는 방법).
# 번역 호출 수를 줄이려고 새 제목은 모아서 보낸다: 20건이 모이거나, 가장 오래 기다린 제목이 5분을 넘겼을 때
TR_ALWAYS = {"on": False, "last": 0.0, "sent": 0, "waiting": 0}
TR_ALWAYS_EVERY, TR_ALWAYS_MIN, TR_ALWAYS_WAIT = 15, 20, 300  # 10-28 60→15초: 한 회차가 끝나면 곧바로 다음 회차 (밀린 것이 있으면 1분씩 놀지 않게)


def _always_tick(seen, now):
    """한 번 돌 때 할 일. seen: 아직 번역 안 된 제목 -> 처음 본 시각.
    10-28 사용자 "상시번역으로 하도록해": 뉴스 하루치 전부(시장 탭·뉴스 탭·속보 — 예전엔 최신 3,000건만이라 붐빌 때 밀려난 기사가 번역되지 않았다) + 소셜·OSINT 전부(예전엔 화면에 띄운 것만). 새것부터"""
    conf = settings()
    TR_ALWAYS["on"] = bool(conf.get("translate_always"))
    if not TR_ALWAYS["on"]:
        seen.clear()
        return
    cache = _tr_cache()
    news = NEWS.get() or []  # 뉴스를 새로 받게 한다 (하루치는 NEWS_ALL 에 쌓인다)
    soc = SOCIAL
    posts = soc.get() or []  # 소셜도 화면을 안 열어도 받는다 (계정마다 받을 차례가 따로라 화면을 열어 둔 것과 같은 부담)
    giveup = TR.get("giveup", {})
    # 차례 (10-28 사용자 "소셜쪽에 번역속도가 못따라잡는거같다"): ① 소셜 글 + 화면 목록 뉴스(시장 탭·뉴스 탭 최신 3,000건·속보)를 새것부터 → ② 하루치의 나머지 뉴스를 새것부터
    first = sorted(list(posts) + list(news), key=lambda i: -(i.get("ts") or 0))
    pool = first + list(NEWS_ALL["items"] or [])
    no = TR.get("claude_no", {}) if _haiku_only(conf) else {}
    missing = list(dict.fromkeys(i["title"] for i in pool if i.get("lang") != "ko" and i["title"] not in cache
                                 and giveup.get(i["title"], 0) <= now and no.get(i["title"], 0) <= now - TR_CLAUDE_NO_SEC))
    miss = set(missing)
    for title in [t for t in seen if t not in miss]: del seen[title]
    for title in missing: seen.setdefault(title, now)
    TR_ALWAYS["last"], TR_ALWAYS["waiting"] = now, len(missing)
    if missing and not TR["busy"] and (len(missing) >= TR_ALWAYS_MIN or now - min(seen.values()) >= TR_ALWAYS_WAIT):
        translations_for(missing)
        TR_ALWAYS["sent"] += 1


def _translate_always():
    seen = {}
    while True:
        time.sleep(TR_ALWAYS_EVERY)
        try: _always_tick(seen, time.time())
        except Exception as e: print(f"[market] 상시 번역 실패: {type(e).__name__}")
