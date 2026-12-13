"""기상청 레이어 갱신 정책."""
import time

from weather_kr.errors import KmaError
from weather_kr.hooks import cached, conf
from weather_kr.tables import table

BAD = {}  # 레이어 이름 -> (시각, 오류 글). 받다가 실패하면 5분 동안은 기상청을 다시 부르지 않는다 (화면은 30초마다 다시 묻는다: 고장 난 주소 하나가 호출을 태우지 않게)


def guarded(name, ttl, make):
    def run():
        bad = BAD.get(name)
        if bad and time.time() - bad[0] < 300: raise KmaError(bad[1])
        try: return make()
        except KmaError as e:
            BAD[name] = (time.time(), str(e))
            raise
    return cached("kma:" + name, ttl, run)


def layer(name, ttl, make, cols):
    def live(q):
        if not conf("kma_key"): return table(cols, [], need="kma_key")
        return guarded(name, ttl, make)
    return live
