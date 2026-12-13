"""관제 표·좌표·시각 변환."""
from datetime import datetime, timezone

def table(cols, rows, **extra): return {"cols": cols, "rows": rows, **extra}


def num(text, default=None):
    try: return float(text)
    except (TypeError, ValueError): return default


def stamp(text, pattern):
    try: return int(datetime.strptime(text, pattern).replace(tzinfo=timezone.utc).timestamp())
    except (TypeError, ValueError): return 0


def rfc_time(text):
    try: return int(datetime.strptime(text.strip()[:25].strip(), "%a, %d %b %Y %H:%M:%S").replace(tzinfo=timezone.utc).timestamp())
    except (AttributeError, ValueError): return 0


def inside(lon, lat, box): return box[1] <= lat <= box[3] and (box[0] <= lon <= box[2] if box[0] <= box[2] else (lon >= box[0] or lon <= box[2]))
