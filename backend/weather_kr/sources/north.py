"""북한 지상 관측 조회."""
from weather_kr.clock import kst_now, ymd
from weather_kr.hub import hub_text
from weather_kr.observations.north import parse_nko
from weather_kr.stations import stations
from weather_kr.transport import T01

def make_nko():
    t = kst_now(50, 60)
    return parse_nko(hub_text(T01 + "nko_sfctm.php", {"tm": ymd(t.replace(hour=t.hour - t.hour % 3)), "stn": "", "help": "0"}, "nko"), stations("NKO"))
