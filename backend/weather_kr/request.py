"""기상청 자료실 조회 및 응답 재사용."""
import time

from fastapi import HTTPException

from weather_kr.catalog_policy import CAPS
from weather_kr.errors import KmaError
from weather_kr.hub import hub
from weather_kr.responses import LAB_LOCK, LAB_MEM
from weather_kr.usage import usage


def request_data(item_id, item, params, kind, raw_as):
    memo = item_id + "?" + "&".join(f"{k}={params[k]}" for k in sorted(params))
    with LAB_LOCK:
        for k in [k for k, v in LAB_MEM.items() if time.time() - v[0] > 120]: del LAB_MEM[k]
        hit = LAB_MEM.get(memo)
    if hit: body, ctype, cut = hit[1], hit[2], hit[3]
    else:
        try: body, ctype, cut = hub(item["path"], params, "자료실", lab=True, cap=CAPS.get(kind, 3_000_000), timeout=60)
        except KmaError as e:
            if raw_as: raise HTTPException(status_code=502, detail=str(e))
            return {"kind": "error", "note": str(e), "usage": usage()}
        if len(body) <= 12_000_000:
            with LAB_LOCK:
                LAB_MEM[memo] = (time.time(), body, ctype, cut)
                while len(LAB_MEM) > 6: LAB_MEM.pop(next(iter(LAB_MEM)))
    return body, ctype, cut
