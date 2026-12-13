"""지상 기상관측 조회."""
from weather_kr.clock import kst_now, ymd
from weather_kr.hub import hub_text
from weather_kr.observations.asos import parse_asos
from weather_kr.observations.aws import parse_aws
from weather_kr.stations import stations
from weather_kr.transport import CGI, T01

def make_aws(): return parse_aws(hub_text(CGI + "nph-aws2_min", {"stn": "0", "disp": "1", "help": "0"}, "aws"), stations("AWS"), stations("SFC"))


def make_asos(): return parse_asos(hub_text(T01 + "kma_sfctm2.php", {"tm": ymd(kst_now(8, 60)), "stn": "0", "help": "0"}, "asos"), stations("SFC"))
