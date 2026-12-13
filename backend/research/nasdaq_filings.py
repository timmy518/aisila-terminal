"""Nasdaq 보조 공시 목록."""
import re

from research.nasdaq import nasdaq_api, nasdaq_symbol

def nasdaq_filings(sym):
    """나스닥의 공시 목록. 종류주(BRK.B 등)는 나스닥이 공시를 한 종류에만 달아 두어 0건이 나온다 — 같은 회사의 다른 종류(A↔B)로 다시 묻는다"""
    ask = lambda code: (nasdaq_api(f"company/{code}/sec-filings?limit=40&sortColumn=filed&sortOrder=desc&IsQuoteMedia=true") or {}).get("rows") or []
    code = nasdaq_symbol(sym)
    rows = ask(code)
    if not rows and re.fullmatch(r"[A-Z]+\.[AB]", code):
        try: rows = ask(code[:-1] + ("A" if code.endswith("B") else "B"))
        except Exception: pass
    return rows
