"""공항과 항공기 관측 조회."""
from weather_kr.clock import utc_now, ymd
from weather_kr.hub import hub_text
from weather_kr.observations.aircraft import parse_amdar
from weather_kr.observations.airports import parse_amos
from weather_kr.stations import stations
from weather_kr.transport import T01

def make_amos(): return parse_amos(hub_text(T01 + "amos.php", {"dtm": "3", "stn": "", "help": "0"}, "amos"), stations("AIR"))


def make_amdar(): return parse_amdar(hub_text(T01 + "amdar_kma.php", {"tm1": ymd(utc_now(720, 60)), "tm2": ymd(utc_now(-60, 60)), "st": "", "help": "0"}, "amdar"))  # 정시로 끊어 묻는다: 12시간 앞 정시 ~ 다음 정시 (밤에는 뜨고 내리는 항공기가 없어 3시간으로는 비어 온다)
