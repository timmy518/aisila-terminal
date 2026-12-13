"""Schedule market background work after the application has finished importing."""
from events.service import calendar_data
from markets.names import NAMES
from macro.daily import _record_daily
from news.service import NEWS
from social.service import SOCIAL


def warm(stop, *loaders):
    for load in loaders:
        if stop.is_set():
            break
        load()


def register(workers):
    workers.add("social-warmup", warm, SOCIAL.get)
    workers.add("market-warmup", warm, NAMES.get, calendar_data, NEWS.get)
    workers.add("daily-score", _record_daily)
