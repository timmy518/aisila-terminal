"""조위 근거 자료 캐시."""
import threading
import time

from coastal.signals.rules import EVERY_S
from coastal.signals.sources import _sources

LOCK = threading.Lock()
CACHE = {"at": 0.0, "quakes": [], "wx": [], "official": "", "errors": []}


def refresh(force=False):
    with LOCK:
        if not force and time.time() - CACHE["at"] < EVERY_S: return dict(CACHE)
    quakes, wx, official, errs = _sources()
    with LOCK:
        CACHE.update(at=time.time(), quakes=quakes, wx=wx, official=official, errors=errs)
        return dict(CACHE)
