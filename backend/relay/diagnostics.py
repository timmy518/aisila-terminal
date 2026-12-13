"""중계 연결 상태 API."""
import time

from fastapi import APIRouter

from relay.state import EXTRA, GOOGLE, LAST, LOCK, STATE

router = APIRouter()

@router.get("/yrelay/status")
def yrelay_status():
    with LOCK:
        conns = [{"syms": len(c.syms), "state": c.state, "idle_s": round(time.time() - c.used)} for c in STATE["conns"] if c.alive]
        return {"conns": conns, "msgs": STATE["msgs"], "errors": STATE["errors"], "error": STATE["error"], "symbols_seen": len(LAST),
                "google": {"on": GOOGLE["thread"] is not None, "polls": GOOGLE["polls"], "rows": GOOGLE["rows"], "error": GOOGLE["error"], "exchanges": len(GOOGLE["exch"] or {})},
                "extra": {name: {"last_sec": round(time.time() - v[0]), "rows": v[1]} for name, v in EXTRA.items()}}
