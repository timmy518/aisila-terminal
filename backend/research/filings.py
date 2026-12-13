"""미국 공시 출처 전환."""
from concurrent.futures import ThreadPoolExecutor

from research.filing_items import FILING_ITEMS_PER, filing_items
from research.nasdaq_filings import nasdaq_filings
from research.sec import SEC, SecResting
from research.sec_filings import SEC_ITEMS, load_sec_filings
from research.values import _us_date

def load_stock_filings(sym):
    try: return {"rows": load_sec_filings(sym), "source": "sec"}
    except SecResting: pass  # 아래 나스닥 경유로 넘어간다. 마지막 실제 오류는 그대로 남겨 둔다
    except Exception as e: SEC["error"] = f"{type(e).__name__}: {e}"[:160]
    rows = []
    for r in nasdaq_filings(sym):
        view = r.get("view") or {}
        link = view.get("htmlLink") or view.get("docLink") or view.get("pdfLink") or ""
        rows.append({"form": r.get("formType"), "filed": _us_date(r.get("filed")), "period": _us_date(r.get("period")), "by": r.get("reportingOwner") or "", "note": "", "link": link if link.startswith("https://") else ""})
    # 게시용에서 웹 자동 수집 중지
    # eights = [r for r in rows if str(r["form"] or "").upper().startswith("8-K") and r["link"]][:FILING_ITEMS_PER]
    # if eights:  # 8-K 항목 설명 (SEC 직접 조회 때와 같은 꼴로)
    #     with ThreadPoolExecutor(max_workers=4) as pool:
    #         for r, items in zip(eights, pool.map(lambda r: filing_items(r["link"]), eights)):
    #             r["note"] = " · ".join(SEC_ITEMS.get(x, x) for x in items if x != "9.01")
    return {"rows": rows, "source": "nasdaq"}
