"""A single lifecycle-managed worker. Idle deployments only check local state."""
from public_sources import service, subscriptions
from public_sources.errors import SourceError


def tick():
    task = subscriptions.claim()
    if not task:
        return False
    name, key, token = task
    error = ""
    try:
        service.lookup(name, key, lease=token)
    except SourceError as exc:
        error = exc.code
    except Exception:
        error = "unavailable"
    subscriptions.finish(token, error)
    return True


def run(stop):
    while not stop.wait(30):
        try:
            tick()
        except (SourceError, OSError):
            # A transient database lock must not kill future refreshes.
            continue
