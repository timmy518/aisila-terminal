"""현물 ETF 자금 흐름."""
import re
from datetime import datetime

from bs4 import BeautifulSoup

from regional.formats import sign
from regional.http import get
from regional.memo import memo

def crypto_etf(ctx):
    # 게시용에서 웹 자동 수집 중지
    # """미국 비트코인 현물 ETF의 하루 순유입 (파사이드의 표: 날짜 줄의 마지막 칸이 합계, 단위 백만 달러, 괄호는 마이너스)"""
    # def load():
    #     soup = BeautifulSoup(get("https://farside.co.uk/btc/", timeout=20).content, "lxml")
    #     out = []
    #     for tr in soup.select("table.etf tr"):
    #         cells = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
    #         if len(cells) < 3 or not re.fullmatch(r"\d{1,2} \w{3} \d{4}", cells[0]): continue
    #         text = cells[-1].replace(",", "")
    #         if not re.fullmatch(r"\(?-?\d+(\.\d+)?\)?", text) or not any(re.search(r"\d", c) for c in cells[1:-1]): continue  # 아직 집계되지 않은 날: 펀드 칸이 전부 '-'
    #         value = -float(text.strip("()")) if text.startswith("(") else float(text)
    #         out.append((datetime.strptime(cells[0], "%d %b %Y").strftime("%m/%d"), value))
    #     if not out: raise RuntimeError("표를 읽지 못함")
    #     return out
    # days = memo("farside_btc", 3 * 3600, load)
    # last = days[-12:]
    # return {"kind": "bars", "sub": f"파사이드 · 최근 5일 합계 {sign(sum(v for _, v in days[-5:]), 0)} · 20일 합계 {sign(sum(v for _, v in days[-20:]), 0)} (백만 달러)", "unit": "백만$",
    #         "cols": ["순유입"], "rows": [{"name": d, "vals": [round(v, 1)]} for d, v in reversed(last)]}
    return {"kind": "bars", "rows": [], "cols": []}
