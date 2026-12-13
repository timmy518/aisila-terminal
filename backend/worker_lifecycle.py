"""Start long-lived background jobs only inside the ASGI application lifespan."""
import asyncio
from contextlib import asynccontextmanager
from threading import Event, Lock, Thread
from time import monotonic


class WorkerGroup:
    """One named job per process. Targets take a shutdown Event as their first argument."""

    def __init__(self):
        self._jobs = {}
        self._running = {}
        self._stop = None
        self._lock = Lock()

    def add(self, name, target, *args):
        with self._lock:
            if self._stop is not None:
                raise RuntimeError("workers are already running")
            if name in self._jobs:
                raise ValueError("duplicate worker " + name)
            self._jobs[name] = (target, args)

    def start(self):
        with self._lock:
            if self._stop is not None:
                raise RuntimeError("workers are already running")
            if any(thread.is_alive() for thread in self._running.values()):
                raise RuntimeError("previous workers are still stopping")
            self._running.clear()
            self._stop = Event()
            try:
                for name, (target, args) in self._jobs.items():
                    thread = Thread(target=target, args=(self._stop, *args), name=name, daemon=True)
                    thread.start()
                    self._running[name] = thread
            except BaseException:
                self._stop.set()
                self._stop = None
                raise

    def stop(self, timeout=3):
        """Wake all timers at once. Give outstanding network requests a bounded grace period."""
        with self._lock:
            if self._stop is None:
                return
            self._stop.set()
            deadline = monotonic() + timeout
            for thread in self._running.values():
                thread.join(max(0, deadline - monotonic()))
            self._stop = None

    @asynccontextmanager
    async def lifespan(self, app):
        self.start()
        try:
            yield
        finally:
            await asyncio.to_thread(self.stop)
