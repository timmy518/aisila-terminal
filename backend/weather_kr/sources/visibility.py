"""시정과 구름 조회."""
from weather_kr.clock import kst_now, ymd
from weather_kr.hub import hub_text
from weather_kr.observations.clouds import parse_cloud
from weather_kr.observations.visibility import parse_vis
from weather_kr.stations import stations
from weather_kr.transport import CGI

def make_vis(): return parse_vis(hub_text(CGI + "nph-aws2_min_vis", {"tm2": ymd(kst_now(3)), "stn": "0", "disp": "0", "help": "0"}, "vis"), stations("AWS"), stations("SFC"))


def make_cloud(): return parse_cloud(hub_text(CGI + "nph-aws2_min_cloud", {"tm2": ymd(kst_now(3)), "stn": "0", "disp": "0", "help": "0"}, "cloud"), stations("AWS"), stations("SFC"))
