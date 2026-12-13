"""기상청 API허브(apihub.kma.go.kr) — 관제 탭 대한민국 지도의 기상청 레이어와 '기상청 자료실' (2026-10-12).

짜임:
  1. 호출 예산   기상청이 정한 하루 한도(20,000건 · 5GB)를 넘지 않게 여기서 센다. 한국 시각 날짜별로 data/kma_usage.json에 남긴다(다시 켜도 이어 센다).
                 18,000건 · 4.5GB에서 스스로 멈춘다. 자료실(사람이 직접 부르는 것)은 그 안에서 따로 4,000건 · 1.5GB · 분당 20건까지.
  2. 받기        hub(): 기상청을 부르는 단 하나의 길. 열쇠(kma_key)는 여기서만 붙이고, 응답·오류 글에서 지운다 (사이트가 로그인 없이 열려 있다).
  3. 지점 정보   stations(): 관측 지점의 좌표·이름. 한 주에 한 번만 받아 atlas_data/kma_stations.json에 둔다.
  4. 레이어      LIVE: 관제 지도의 레이어가 부르는 자료(live/kma_…). 전 지점을 한 번에 주는 호출 하나를 여러 레이어가 나눠 쓴다. 화면이 그 레이어를 볼 때만 받고,
                 자료가 새로 나오는 주기에 맞춰 붙잡아 둔다(상시 작업 없음).
  5. 자료실      kma_catalog.json(기상청 공개 안내에서 뽑은 API 658건)에 있는 주소·인자만 대신 부른다. 아무 주소나 불러 주는 통로가 아니다.
  6. 지진해일    기상청 지진해일 경보·주의보·정보(공식 발표)의 마지막 한 건을 60초마다(부를 때만) 받는다 → 대한민국 탭 '지진·쓰나미' 맨 앞 레이어(live/kma_tsunami)
                 · 한국 탭 쓰나미 알림 띠(/kma/tsunami) · 지진 알림(quake_alerts) · 조위계 쓰나미 근거(tsunami_gate — 공식 발표가 먼저). 자료·주기의 까닭은 그 칸 머리말.

atlas.py가 끝에서 attach()로 설정 읽기·붙잡기 함수를 넘겨주고 LIVE와 router를 가져간다. 응답 꼴은 2026-10-12에 실제 응답을 받아 확인했다."""
from weather_kr.call_route import router as weather_kr_call_route
from weather_kr.item_route import router as weather_kr_item_route
from weather_kr.catalog_route import router as weather_kr_catalog_route
from weather_kr.usage_route import router as weather_kr_usage_route

from fastapi import APIRouter

from weather_kr.errors import KmaError
from weather_kr.hooks import attach, conf
from weather_kr.clock import kst_now, ymd
from weather_kr.usage import usage
from weather_kr.transport import T01
from weather_kr.hub import hub_text
from weather_kr.layers import layer
from weather_kr.observations.aws import AWS_COLS
from weather_kr.observations.asos import ASOS_COLS
from weather_kr.observations.visibility import VIS_COLS
from weather_kr.observations.clouds import CLOUD_COLS
from weather_kr.observations.road import ROAD_COLS
from weather_kr.observations.dust import PM_COLS
from weather_kr.observations.uv import UV_COLS
from weather_kr.observations.north import NKO_COLS
from weather_kr.observations.sea import SEA_COLS
from weather_kr.observations.ships import KSHIP_COLS
from weather_kr.observations.gts_ships import GSHIP_COLS
from weather_kr.observations.gts_buoys import GBUOY_COLS
from weather_kr.observations.airports import AMOS_COLS
from weather_kr.observations.aircraft import AMDAR_COLS
from weather_kr.observations.upper import UPPER_COLS
from weather_kr.observations.wind_profile import WPF_COLS
from weather_kr.observations.lightning import LGT_COLS
from weather_kr.observations.quakes import EQK_COLS, parse_eqk
from weather_kr.sources.surface import make_asos, make_aws
from weather_kr.sources.visibility import make_cloud, make_vis
from weather_kr.sources.roads import make_road
from weather_kr.sources.environment import make_pm10, make_uv
from weather_kr.sources.north import make_nko
from weather_kr.sources.marine import make_kship, make_sea
from weather_kr.sources.gts import make_gts_buoy, make_gts_ship
from weather_kr.sources.events import make_eqk, make_lgt
from weather_kr.sources.aviation import make_amdar, make_amos
from weather_kr.sources.upper import make_upper, make_wpf
from weather_kr.typhoon_layers import live_typ, live_typ_track
from weather_kr.tsunami.service import tsunami_state
from weather_kr.tsunami.layer import live_tsunami

router = APIRouter(prefix="/kma")
# ---------------------------------------------------------------- 설정 읽기·붙잡기 (atlas.py의 것을 받아 쓴다. 따로 돌릴 때는 아래의 간단한 것)
# ---------------------------------------------------------------- 1. 호출 예산
# ---------------------------------------------------------------- 2. 받기
# ---------------------------------------------------------------- 글 읽기 도구
# ---------------------------------------------------------------- 3. 지점 정보 (좌표·이름)
# ---------------------------------------------------------------- 4. 레이어: 응답 글 → 표 (읽는 함수는 받기와 떼어 두어 본보기 응답으로 시험할 수 있다)
# ---------------------------------------------------------------- 레이어: 받기 (붙잡는 시간은 자료가 새로 나오는 주기에 맞춘다. 화면이 그 레이어를 볼 때만 불린다)
LIVE = {"kma_aws": layer("aws", 180, make_aws, AWS_COLS), "kma_asos": layer("asos", 1800, make_asos, ASOS_COLS), "kma_sea": layer("sea", 900, make_sea, SEA_COLS), "kma_kship": layer("kship", 600, make_kship, KSHIP_COLS),
        "kma_gts_ship": layer("gts_ship", 3600, make_gts_ship, GSHIP_COLS), "kma_gts_buoy": layer("gts_buoy", 3600, make_gts_buoy, GBUOY_COLS), "kma_vis": layer("vis", 300, make_vis, VIS_COLS),
        "kma_cloud": layer("cloud", 600, make_cloud, CLOUD_COLS), "kma_road": layer("road", 600, make_road, ROAD_COLS), "kma_lgt": layer("lgt", 180, make_lgt, LGT_COLS), "kma_eqk": layer("eqk", 300, make_eqk, EQK_COLS),
        "kma_amos": layer("amos", 300, make_amos, AMOS_COLS), "kma_amdar": layer("amdar", 900, make_amdar, AMDAR_COLS), "kma_upper": layer("upper", 21600, make_upper, UPPER_COLS), "kma_wpf": layer("wpf", 1800, make_wpf, WPF_COLS),
        "kma_pm10": layer("pm10", 600, make_pm10, PM_COLS), "kma_uv": layer("uv", 1800, make_uv, UV_COLS), "kma_nko": layer("nko", 3600, make_nko, NKO_COLS), "kma_typ": live_typ, "kma_typ_track": live_typ_track}


# ---------------------------------------------------------------- 5. 자료실: 목록에 있는 API를 대신 불러 준다
router.include_router(weather_kr_usage_route)

router.include_router(weather_kr_catalog_route)

router.include_router(weather_kr_item_route)

# ---------------------------------------------------------------- 6. 지진해일 특보·정보 (기상청 공식 발표)
router.include_router(weather_kr_call_route)

@router.get("/tsunami")
def get_tsunami():
    """기상청 지진해일 특보·정보의 지금 상태 — 대한민국 탭 쓰나미 알림 띠(atlas_quake.js)가 30초마다 부른다"""
    return tsunami_state()


LIVE["kma_tsunami"] = live_tsunami  # 대한민국 탭 '지진·쓰나미' 맨 앞 레이어 (atlas_layers.json 의 kma_tsunami)
