"""번역 완료 제목의 즉시 반영."""
from translation.engines import _tr_ok


def store_titles(name, good, new, cache):
    new.update(good)
    cache.update(good)
    _tr_ok(name, len(good))
