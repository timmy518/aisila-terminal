"""옵션 체인 제공처 선택."""
from options.catalog import OPT_NAMES
from options.fallback import OPT_FETCH, _opt_order
from options.quota import OPT_SRC
from options.values import OptSkip, _opt_err


def choose_chain(sym, code, roots):
    tried, base, used = [], None, ""
    for src in _opt_order():
        try:
            got = OPT_FETCH[src](code, roots)
            if not got["chain"]: raise OptSkip("그 종목 옵션 없음")
            base, used = got, src
            tried.append({"src": OPT_NAMES[src], "state": "ok", "why": str(len(got["chain"])) + "계약"})
            break
        except OptSkip as e:
            tried.append({"src": OPT_NAMES[src], "state": "skip", "why": str(e)[:160]})
        except Exception as e:
            why = _opt_err(e)
            OPT_SRC[src]["error"] = why
            tried.append({"src": OPT_NAMES[src], "state": "fail", "why": why})
            print("[market] 옵션 " + OPT_NAMES[src] + " " + sym + " 실패: " + why)
    return tried, base, used
