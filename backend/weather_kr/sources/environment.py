"""황사와 자외선 조회."""
from weather_kr.clock import kst_now, ymd
from weather_kr.hub import hub_text
from weather_kr.observations.dust import parse_pm10
from weather_kr.observations.uv import parse_uv
from weather_kr.stations import stations
from weather_kr.transport import T01

def make_pm10(): return parse_pm10(hub_text(T01 + "kma_pm10.php", {"tm1": ymd(kst_now(40)), "tm2": ymd(kst_now())}, "pm10"), stations("SFC"), stations("AWS"))


def make_uv(): return parse_uv(hub_text(T01 + "kma_sfctm_uv.php", {"tm": ymd(kst_now(10, 60)), "stn": "0", "help": "0"}, "uv"), stations("UV"), stations("SFC"), stations("AWS"))
