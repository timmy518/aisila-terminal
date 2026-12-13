"""실시간 시세 상태 보고."""
import secret_vault
from streaming.finnhub_filter import FH_CODES
from streaming.finnhub_symbols import _fh_wanted
from streaming.polling import POLL
from streaming.trades import FH


def stream_status(now):
    status = {}
    status["실시간시세"] = {"last_request_sec": round(now - FH["seen"]) if FH["seen"] else None, "queued": FH["seq"],  # 여러 출처의 새 값을 모아 화면에 넘기는 줄 (/trades)
                       "finnhub": {"key_set": secret_vault.has_secret("finnhub_key"), "state": FH["state"], "received": FH["count"], "dropped": FH.get("dropped", 0), "connected": bool(FH["thread"]), "symbols": len(_fh_wanted()),
                                   "codes": dict(sorted(FH_CODES.items(), key=lambda kv: -kv[1])[:12])},  # codes: 체결 조건 번호별로 받은 수
                       "google": {k: POLL["google"][k] for k in ("state", "count", "polls", "fails")}, "naver": {k: POLL["naver"][k] for k in ("state", "count", "polls", "fails")}}
    return status
