"""기상청 관제 연동."""
from weather_kr.fallback import _cached, _conf

HOOK = {"conf": _conf, "cached": _cached}


def attach(conf=None, cached=None):
    if conf: HOOK["conf"] = conf
    if cached: HOOK["cached"] = cached


def conf(name): return HOOK["conf"](name)


def cached(key, ttl, make): return HOOK["cached"](key, ttl, make)
