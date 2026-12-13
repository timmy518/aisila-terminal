"""국내 해양 관측 조회."""
from weather_kr.clock import kst_now, ymd
from weather_kr.hub import hub_text
from weather_kr.observations.sea import parse_sea
from weather_kr.observations.ships import parse_kship
from weather_kr.transport import T01

def make_sea(): return parse_sea(hub_text(T01 + "sea_obs.php", {"stn": "0", "help": "0"}, "sea"))


def make_kship():
    """정시를 기준으로 그 앞 한 시간의 자료를 준다 (분 단위 시각을 주면 비어 온다). 이번 정시 것이 아직 없으면 그 앞 정시 것"""
    for back in (0, 60):
        body = parse_kship(hub_text(T01 + "kma_kship.php", {"tm": ymd(kst_now(back, 60)), "stn": "0", "help": "0"}, "kship"))
        if body["rows"]: return body
    return body
