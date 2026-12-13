"""옵션 공급처별 호출 한도."""
from options.catalog import OPT_NAMES
from options.values import _i

OPT_SRC = {k: {"calls": 0, "ok": 0.0, "error": "", "pause": 0.0, "last": ""} for k in OPT_NAMES}  # 출처별 상태 (/options/status — 열쇠 값은 담지 않는다)
OPT_SRC["marketdata"].update(limit=None, remaining=None, reset=None, consumed=0, last_cost=None)
OPT_SRC["tradytics"].update(day_left=None, day_reset="")


def _md_budget(res):
    """MarketData.app 응답 머리의 크레딧을 적고 이번에 쓴 크레딧을 돌려준다 (열쇠 없이 부르면 모두 0 — 그때는 적지 않는다)"""
    st, h = OPT_SRC["marketdata"], res.headers
    lim, left, reset, used = (_i(h.get("X-Api-Ratelimit-" + k)) for k in ("Limit", "Remaining", "Reset", "Consumed"))
    if lim: st.update(limit=lim, remaining=left, reset=reset)
    if used: st.update(consumed=st["consumed"] + used, last_cost=used)
    return used
