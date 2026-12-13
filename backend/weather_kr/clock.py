"""기상청 기준 시각."""
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))


def today(): return datetime.now(KST).strftime("%Y-%m-%d")


def epoch(text, zone=KST, pattern="%Y%m%d%H%M"):
    try: return int(datetime.strptime(str(text).strip()[:12], pattern).replace(tzinfo=zone).timestamp())
    except (TypeError, ValueError): return 0


def kst_now(back_min=0, step=1):
    t = datetime.now(KST) - timedelta(minutes=back_min)
    return t.replace(minute=t.minute - t.minute % step, second=0, microsecond=0)


def utc_now(back_min=0, step=1):
    t = datetime.now(timezone.utc) - timedelta(minutes=back_min)
    return t.replace(minute=t.minute - t.minute % step, second=0, microsecond=0)


def ymd(t): return t.strftime("%Y%m%d%H%M")
