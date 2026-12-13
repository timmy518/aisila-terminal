"""낙뢰와 지진 목록 조회."""
from weather_kr.clock import kst_now, ymd
from weather_kr.hub import hub_text
from weather_kr.observations.lightning import parse_lgt
from weather_kr.observations.quakes import parse_eqk
from weather_kr.transport import T01

def make_lgt(): return parse_lgt(hub_text(T01 + "lgt_kma_nx1.php", {"tm1": ymd(kst_now(60)), "tm2": ymd(kst_now()), "help": "0"}, "lgt"))


def make_eqk(): return parse_eqk(hub_text(T01 + "eqk_list.php", {"tm1": ymd(kst_now(30 * 1440)), "tm2": ymd(kst_now()), "disp": "0", "help": "0"}, "eqk"))
