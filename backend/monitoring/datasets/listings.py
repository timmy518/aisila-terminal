"""목록 조회와 식별자 우선순위."""
from monitoring.datasets.storage import read_set

def sanctions():
    try: return read_set("sanctions")
    except Exception: return {}


def heavy(risk): return any(word in (risk or "") for word in ("제재", "그림자", "관심"))


def ship_listed(mmsi, imo):
    data = sanctions()
    return (data.get("mmsi") or {}).get(str(mmsi)) or ((data.get("imo") or {}).get(str(imo)) if imo else None)
