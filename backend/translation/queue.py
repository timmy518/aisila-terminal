"""번역 대기 제목 선택."""


def pending_titles(titles, cache, giveup, no, only, now, limit):
    todo = [t for t in dict.fromkeys(titles) if t not in cache and giveup.get(t, 0) <= now
            and not (only and t in no)][:limit]
    return todo
