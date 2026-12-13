"""기업 리서치 상태 보고."""
import secret_vault
from research.sec import SEC
from research.tipranks import TIPRANKS, tipranks_key
from research.tipranks_site import TR_SITE


def research_status(now):
    status = {}
    status["TipRanks"] = {"site_last_ok_sec": round(now - TR_SITE["ok"]) if TR_SITE["ok"] else None, "site_resting": TR_SITE["skip"] > now, "site_error": TR_SITE["error"],
                          "key_set": bool(tipranks_key()), "cached_symbols": len(TIPRANKS["cache"]), "usage": TIPRANKS["usage"], "error": TIPRANKS["error"]}
    status["SEC"] = {"contact_set": secret_vault.has_secret("sec_contact"), "last_ok_sec": round(now - SEC["ok"]) if SEC["ok"] else None,
                     "resting_min": max(0, round((SEC["skip"] - now) / 60)), "refused": SEC["fails"], "error": SEC["error"]}  # 공시 직접 조회. 연락처가 없거나 실패하면 나스닥 경유
    return status
