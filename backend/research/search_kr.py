"""국내 증시 종목 검색."""
import re

from markets.http import SESSION


def add_korean_listings(q, rows, seen):
    try:
        res = SESSION.get("https://ac.stock.naver.com/ac", params={"q": q, "target": "stock,index"}, headers={"Referer": "https://m.stock.naver.com/"}, timeout=6)
        for item in res.json().get("items") or []:
            code, board = str(item.get("code") or ""), item.get("typeCode")
            if item.get("nationCode") != "KOR" or board not in ("KOSPI", "KOSDAQ") or not re.match(r"^\d{6}$", code): continue
            sym = code + (".KS" if board == "KOSPI" else ".KQ")
            seen.add(sym); rows.append({"sym": sym, "name": "", "ko": item.get("name") or "", "exch": board, "type": "EQUITY"})
            if len(rows) >= 8: break
    except Exception as e: print(f"[market] 국내 종목 이름 찾기 실패: {e}")
