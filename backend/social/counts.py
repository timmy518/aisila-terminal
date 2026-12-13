"""소셜 계정·오류와 검색 결과 집계."""
import time

from social.catalog import FEEDS_SOCIAL
from social.fetcher import SOCIAL_STATE
from social.hosts import _host_val
from social.posts import social_plat
from social.throttle import SOCIAL_429, SOCIAL_GAP_NOW, SOCIAL_PAUSE, SOCIAL_SEND_GAP


def post_counts(items, matched):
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
    return counts
