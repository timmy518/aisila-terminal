"""고층 기상과 연직 바람 조회."""
from datetime import timedelta

from weather_kr.clock import utc_now, ymd
from weather_kr.hub import hub_text
from weather_kr.observations.upper import parse_upper
from weather_kr.observations.wind_profile import parse_wpf
from weather_kr.stations import stations
from weather_kr.transport import T01

def make_wpf(): return parse_wpf(hub_text(T01 + "kma_wpf.php", {"tm": ymd(utc_now(15, 60)), "stn": "0", "mode": "L", "help": "0"}, "wpf"), stations("WPF"))


def make_upper():
    """레윈존데는 하루 두 번(00·12 UTC) 띄운다. 가장 새 회차를 받고, 아직 안 들어왔으면 그 앞 회차를 받는다"""
    t = utc_now(150, 60)
    t = t.replace(hour=t.hour - t.hour % 12)
    upp = stations("UPP")
    for back in (0, 12):
        body = parse_upper(hub_text(T01 + "upp_temp.php", {"tm": ymd(t - timedelta(hours=back)), "stn": "0", "pa": "0", "help": "0"}, "upper"), upp)
        if body["rows"]: return body
    return body
