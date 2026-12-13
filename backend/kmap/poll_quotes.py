"""국내 지도 보조 현재가."""
import toss
from kmap.clock import _ms_day, _today
from kmap.poll_list import _rest_want
from kmap.state import LIVE, REST_BATCH
from kmap.ticks import push
from kmap.values import _num

def _rest_once():
    """현재가 한 바퀴: 오늘 체결이고 가격이나 체결 시각이 달라진 것만 지도 전용 줄에 넣는다(push) — 넣은 줄 [(Yahoo 꼴, 가격, 시각 ms, 수량 0, 't')] 을 돌려준다.
    오늘 체결이 아직 없는 종목(어제 값)은 보내지 않는다. 묶음(200종목)마다 받는 대로 넣고 그 묶음의 기록(LIVE['last'])만 고친다
    — 뒤 묶음이 실패해도 앞 묶음 값은 이미 넣었고, 실패한 묶음은 다음 바퀴에 다시 본다 (검토 지적 두 번)"""
    want, out, today = _rest_want(), [], _today()
    codes = list(want)
    LIVE["rest_syms"] = len(codes)
    for i in range(0, len(codes), REST_BATCH):
        rows, seen = [], {}
        for p in toss.get("/api/v1/prices", {"symbols": ",".join(codes[i:i + REST_BATCH])}) or []:
            if not isinstance(p, dict): continue
            code, price, ms = str(p.get("symbol") or ""), _num(p.get("lastPrice")), toss.iso_ms(p.get("timestamp"))
            if code not in want or not price > 0 or not ms or _ms_day(ms) != today or LIVE["last"].get(code) == (price, ms): continue
            seen[code] = (price, ms)
            rows.append((want[code], price, ms, 0, "t"))
        push(rows)
        LIVE["last"].update(seen)
        out += rows
    if len(LIVE["last"]) > 2000: LIVE["last"].clear()
    return out
