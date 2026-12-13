"""도로 관측 조회."""
from weather_kr.clock import kst_now, ymd
from weather_kr.hub import hub_text
from weather_kr.observations.road import parse_road
from weather_kr.transport import T01

def make_road(): return parse_road(hub_text(T01 + "road_stn_obs.php", {"mode": "3", "tm1": ymd(kst_now(10, 10)), "var": "2", "disp": "1", "help": "0"}, "road"))
