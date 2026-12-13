"""소셜 조건부 조회와 다음 수집 시각."""
import random


def schedule_next(res, state, items, now, every):
    cond = {"If-None-Match": res.headers.get("ETag"), "If-Modified-Since": res.headers.get("Last-Modified")}
    state.update(items=items, cond={k: v for k, v in cond.items() if v}, error=None, next=now + every * random.uniform(0.85, 1.15))
