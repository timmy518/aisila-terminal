"""재번역 대기 목록 정리."""


def prune_cooldowns(giveup, now):
    if len(giveup) > 5000:
        for t in [t for t, until in giveup.items() if until <= now]: del giveup[t]
