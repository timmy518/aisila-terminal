"""태풍 이름과 이동 경로 조회."""
from weather_kr.clock import utc_now, ymd
from weather_kr.hooks import cached
from weather_kr.hub import hub_text
from weather_kr.observations.typhoons import parse_typ, parse_typ_names
from weather_kr.transport import T01

def make_typ():
    """지금 살아 있는 태풍의 지나온 길과 예측 (지난 12시간 안에 발표된 것). 이름은 올해 태풍 목록에서"""
    names = cached("kma:typ_names", 21600, lambda: parse_typ_names(hub_text(T01 + "typ_lst.php", {"YY": str(utc_now().year), "disp": "0", "help": "0"}, "typ")))
    points, track = parse_typ(hub_text(T01 + "typ_now.php", {"tm": ymd(utc_now()), "mode": "1", "disp": "0", "help": "0"}, "typ"), names)
    return {"points": points, "track": track}
