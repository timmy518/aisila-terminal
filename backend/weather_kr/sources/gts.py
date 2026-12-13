"""국제 해양 관측 조회."""
from weather_kr.clock import utc_now, ymd
from weather_kr.hub import hub_text
from weather_kr.observations.gts_buoys import parse_gts_buoy
from weather_kr.observations.gts_ships import parse_gts_ship
from weather_kr.transport import T01

def make_gts_ship(): return parse_gts_ship(hub_text(T01 + "gts_ship.php", {"tm": ymd(utc_now(20, 60)), "dtm": "1", "help": "0"}, "gts_ship", cap=6_000_000))


def make_gts_buoy(): return parse_gts_buoy(hub_text(T01 + "gts_buoy.php", {"tm": ymd(utc_now(20, 60)), "dtm": "1", "stn": "", "help": "0"}, "gts_buoy", cap=6_000_000))
