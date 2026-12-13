"""옵션 미결제약정 보완 조회."""
import time

from options.providers.occ import _opt_occ
from options.quota import OPT_SRC
from options.values import OptSkip, _opt_err


def fetch_interest(sym, code, roots, base, tried):
    occ = None
    if base is None or any(r[5] is None for r in base["chain"].values()):
        try:
            occ = _opt_occ(code, roots)
            OPT_SRC["occ"].update(ok=time.time(), error="", last=sym + " " + str(len(occ)) + "계약")
            tried.append({"src": "OCC", "state": "ok", "why": "미결제약정 " + str(len(occ)) + "계약"})
        except OptSkip as e: tried.append({"src": "OCC", "state": "skip", "why": str(e)})
        except Exception as e:
            OPT_SRC["occ"]["error"] = _opt_err(e)
            tried.append({"src": "OCC", "state": "fail", "why": _opt_err(e)})
    return occ
