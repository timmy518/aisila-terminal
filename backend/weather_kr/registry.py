"""기상청 관제 레이어 등록."""
from weather_kr.layers import layer
from weather_kr.observations.aircraft import AMDAR_COLS
from weather_kr.observations.airports import AMOS_COLS
from weather_kr.observations.asos import ASOS_COLS
from weather_kr.observations.aws import AWS_COLS
from weather_kr.observations.clouds import CLOUD_COLS
from weather_kr.observations.dust import PM_COLS
from weather_kr.observations.gts_buoys import GBUOY_COLS
from weather_kr.observations.gts_ships import GSHIP_COLS
from weather_kr.observations.lightning import LGT_COLS
from weather_kr.observations.north import NKO_COLS
from weather_kr.observations.quakes import EQK_COLS
from weather_kr.observations.road import ROAD_COLS
from weather_kr.observations.sea import SEA_COLS
from weather_kr.observations.ships import KSHIP_COLS
from weather_kr.observations.upper import UPPER_COLS
from weather_kr.observations.uv import UV_COLS
from weather_kr.observations.visibility import VIS_COLS
from weather_kr.observations.wind_profile import WPF_COLS
from weather_kr.sources.aviation import make_amdar, make_amos
from weather_kr.sources.environment import make_pm10, make_uv
from weather_kr.sources.events import make_eqk, make_lgt
from weather_kr.sources.gts import make_gts_buoy, make_gts_ship
from weather_kr.sources.marine import make_kship, make_sea
from weather_kr.sources.north import make_nko
from weather_kr.sources.roads import make_road
from weather_kr.sources.surface import make_asos, make_aws
from weather_kr.sources.upper import make_upper, make_wpf
from weather_kr.sources.visibility import make_cloud, make_vis
from weather_kr.tsunami.layer import live_tsunami
from weather_kr.typhoon_layers import live_typ, live_typ_track

LIVE = {
    "kma_aws": layer("aws", 180, make_aws, AWS_COLS),
    "kma_asos": layer("asos", 1800, make_asos, ASOS_COLS),
    "kma_sea": layer("sea", 900, make_sea, SEA_COLS),
    "kma_kship": layer("kship", 600, make_kship, KSHIP_COLS),
    "kma_gts_ship": layer("gts_ship", 3600, make_gts_ship, GSHIP_COLS),
    "kma_gts_buoy": layer("gts_buoy", 3600, make_gts_buoy, GBUOY_COLS),
    "kma_vis": layer("vis", 300, make_vis, VIS_COLS),
    "kma_cloud": layer("cloud", 600, make_cloud, CLOUD_COLS),
    "kma_road": layer("road", 600, make_road, ROAD_COLS),
    "kma_lgt": layer("lgt", 180, make_lgt, LGT_COLS),
    "kma_eqk": layer("eqk", 300, make_eqk, EQK_COLS),
    "kma_amos": layer("amos", 300, make_amos, AMOS_COLS),
    "kma_amdar": layer("amdar", 900, make_amdar, AMDAR_COLS),
    "kma_upper": layer("upper", 21600, make_upper, UPPER_COLS),
    "kma_wpf": layer("wpf", 1800, make_wpf, WPF_COLS),
    "kma_pm10": layer("pm10", 600, make_pm10, PM_COLS),
    "kma_uv": layer("uv", 1800, make_uv, UV_COLS),
    "kma_nko": layer("nko", 3600, make_nko, NKO_COLS),
    "kma_typ": live_typ,
    "kma_typ_track": live_typ_track,
}

LIVE["kma_tsunami"] = live_tsunami  # 대한민국 탭 '지진·쓰나미' 맨 앞 레이어 (atlas_layers.json 의 kma_tsunami)
