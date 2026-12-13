"""지역별 전체 화면 캐시."""
from markets.cache import Cache
from regional.assembly import build
from regional.catalog import REGIONS


CACHES = {}


def snapshot(name):
    cache = CACHES.get(name) or CACHES.setdefault(name, Cache("매크로 " + REGIONS[name]["name"], lambda: build(name), 300))
    data = cache.get()
    return data, cache
