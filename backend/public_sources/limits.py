"""One budget per provider shared by manual lookups and scheduled refreshes."""
from collections import defaultdict, deque
from contextlib import contextmanager
from threading import Lock
from time import monotonic

from public_sources.errors import SourceError


class Budget:
    def __init__(self, clock=monotonic, parallel=4):
        self._lock = Lock()
        self._clock = clock
        self._parallel = parallel
        self._running = set()
        self._recent = defaultdict(deque)
        self._until = {}

    @contextmanager
    def take(self, name, *, per_hour=90, spacing=1.2):
        with self._lock:
            now = self._clock()
            recent = self._recent[name]
            while recent and recent[0] <= now - 3600:
                recent.popleft()
            if (len(self._running) >= self._parallel or name in self._running
                    or len(recent) >= per_hour or now < self._until.get(name, 0)):
                raise SourceError("limit")
            recent.append(now)
            self._running.add(name)
            self._until[name] = now + spacing
        try:
            yield
        except SourceError as exc:
            if exc.code == "limit":
                with self._lock:
                    self._until[name] = max(self._until[name], self._clock() + 120)
            raise
        finally:
            with self._lock:
                self._running.remove(name)


budget = Budget()
