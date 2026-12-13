"""번역 묶음 검증."""
from claude_translation.history import note
from claude_translation.models import HAIKU_BATCH_REDO
from claude_translation.numbers import nums_ok
from claude_translation.scripts import ok
from claude_translation.state import LOCK, U


def review_batch(titles, idx, got, lang_of, destination, *, strict):
    bad = sum(1 for n, i in enumerate(idx) if not (ok(titles[i], got[n], strict=strict) and nums_ok(titles[i], got[n], lang_of.get(titles[i]))))
    if bad >= 3 and bad >= HAIKU_BATCH_REDO * len(idx):
        with LOCK: U["batch_redo"] += 1
        note(f"Haiku 묶음 통째로→{destination}", f"{len(idx)}개 중 {bad}개 걸림", "", "순서 밀림 의심")
        got = None
    return got
