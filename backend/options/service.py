"""옵션 체인 조합."""
import time
from datetime import datetime, timezone

from options.catalog import OPT_FIELDS, OPT_NAMES, OPT_ROOTS
from options.enrichment import _opt_fill, _opt_iv30
from options.fallback import OPT_FETCH, _opt_order
from options.ny_time import _ny_ts
from options.providers.occ import _opt_occ
from options.providers.spot import _opt_spot
from options.quota import OPT_SRC
from options.sessions import NY_CLOSE, _md_session
from options.values import OptSkip, _opt_err

def load_stock_options(sym):
    """옵션 체인 전체 (출처 넷을 차례대로 · 빈 칸은 서로 채움 — 맨 위 설명). 지표 계산은 화면이 한다"""
    code = sym.replace("-", "").replace(".", "").lstrip("^")
    roots = OPT_ROOTS.get(code, (code,))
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
    partial = []
    if base is None:
        if not occ: raise RuntimeError("옵션 자료를 주는 곳이 없음: " + " · ".join(t["src"] + " " + t["why"] for t in tried))
        base, used, partial = {"chain": {k: [k[3], 0.0, 0.0, 0.0, 0, v, None, None, None, None, None] for k, v in occ.items()}, "spot": None, "when": time.time(), "session": None, "live": False,
                               "next": min(time.time() + 3600, _md_session()[1]), "note": "OCC 미결제약정만 — 호가·거래량·IV·그릭스 없음"}, "occ", ["호가", "거래량", "IV", "그릭스"]
    spot = base["spot"] or _opt_spot(sym, code)
    if not spot: raise RuntimeError("기초자산 값을 받지 못함 (" + OPT_NAMES[used] + ")")
    when = base["when"] or time.time()
    fill = _opt_fill(base["chain"], occ, spot, when) if used != "occ" else {"oi": 0, "iv": 0, "greeks": 0}
    now, gone, expiries = time.time(), {}, {}
    for key, r in base["chain"].items():
        if key[1] not in gone: gone[key[1]] = _ny_ts(datetime.strptime(key[1], "%Y-%m-%d").date(), NY_CLOSE) <= now
        if gone[key[1]]: continue  # 끝난 만기(그날 16:00 ET 지남) — 직전 장 자료에는 그날·그 뒤 끝난 만기가 들어 있다 (예전 CBOE 체인도 장이 끝나면 그날 만기를 뺐다)
        row = [r[0], round(r[1], 4), round(r[2], 4), round(r[3], 4), int(r[4] or 0), int(r[5] or 0)] + [round(v or 0, d) for v, d in zip(r[6:], (4, 4, 5, 4, 4))]
        expiries.setdefault(key[1], {"C": [], "P": []})[key[2]].append(row)
    if not expiries: raise RuntimeError("남은 만기가 없음 (" + OPT_NAMES[used] + ")")
    exps = [{"date": day, "calls": sorted(v["C"]), "puts": sorted(v["P"])} for day, v in sorted(expiries.items())]
    OPT_SRC[used].update(ok=time.time(), last=sym + " " + str(len(base["chain"])) + "계약")
    if OPT_SRC[used]["pause"] <= time.time(): OPT_SRC[used]["error"] = ""  # 크레딧 과다로 쉬기로 한 글은 남긴다
    session = base["session"].isoformat() if base["session"] else ""
    return {"sym": sym, "spot": spot, "asof": datetime.fromtimestamp(when, timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), "iv30": None if partial else _opt_iv30(exps, spot, when), "iv30Change": None,
            "fields": OPT_FIELDS, "expiries": exps, "source": OPT_NAMES[used], "session": session, "live": bool(base["live"]), "next": round(base["next"]),
            "note": base["note"], "fill": fill, "partial": partial, "tried": tried}
