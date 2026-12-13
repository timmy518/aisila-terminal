"""SEC 공시 목록."""
import time

from research.sec import SEC, sec_get
from research.sec_tickers import sec_cik

SEC_ITEMS = {"1.01": "중요 계약 체결", "1.02": "중요 계약 해지", "1.03": "파산·법정관리", "1.05": "사이버보안 사고", "2.01": "자산 인수·처분 완료", "2.02": "실적 발표", "2.03": "채무 발생",
             "2.04": "채무 조기상환 사유", "2.05": "구조조정 비용", "2.06": "자산 손상", "3.01": "상장 유지 요건 미달", "3.02": "미등록 주식 발행", "3.03": "주주 권리 변경", "4.01": "감사인 변경",
             "4.02": "재무제표 신뢰 불가", "5.01": "지배권 변동", "5.02": "임원·이사 변동", "5.03": "정관 변경", "5.07": "주주총회 표결 결과", "7.01": "공정공시", "8.01": "기타 주요 사항"}  # 8-K 항목 번호


def load_sec_filings(sym, count=60):
    cik = sec_cik(sym)
    if not cik: raise RuntimeError("SEC 종목 목록에 없음")
    recent = (sec_get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json").get("filings") or {}).get("recent") or {}
    column = lambda key, i: (recent.get(key) or [])[i] if i < len(recent.get(key) or []) else ""
    rows = []
    for i, form in enumerate((recent.get("form") or [])[:count]):
        number, doc = column("accessionNumber", i), column("primaryDocument", i)
        folder = f"https://www.sec.gov/Archives/edgar/data/{cik}/{number.replace('-', '')}"
        items = [x.strip() for x in (column("items", i) or "").split(",") if x.strip() and x.strip() != "9.01"]  # 9.01(첨부)은 거의 모든 8-K에 붙어 있어 뺀다
        rows.append({"form": form, "filed": column("filingDate", i), "period": column("reportDate", i) or None, "by": "",
                     "note": " · ".join(SEC_ITEMS.get(x, x) for x in items), "link": f"{folder}/{doc}" if doc else f"{folder}/{number}-index.htm"})
    SEC["ok"], SEC["error"] = time.time(), None
    return rows
