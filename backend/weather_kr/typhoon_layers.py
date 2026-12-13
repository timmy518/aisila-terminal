"""기상청 태풍 레이어."""
from weather_kr.hooks import conf
from weather_kr.layers import guarded
from weather_kr.observations.typhoons import TYP_COLS
from weather_kr.sources.typhoons import make_typ
from weather_kr.tables import table

def live_typ(q):
    if not conf("kma_key"): return table(TYP_COLS, [], need="kma_key")
    return guarded("typ", 1800, make_typ)["points"]


def live_typ_track(q):
    if not conf("kma_key"): return {"type": "FeatureCollection", "features": [], "need": "kma_key"}
    return guarded("typ", 1800, make_typ)["track"]
