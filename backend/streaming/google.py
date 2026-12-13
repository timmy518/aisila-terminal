"""미국 지수 보조 시세."""
import json

from markets.http import SESSION
from markets.instruments import RE_US_TICKER
from markets.tape_symbols import TAPE_STOCKS
from streaming.trades import _watched

# 게시용에서 웹 자동 수집 중지
# G_URL = "https://www.google.com/finance/_/GoogleFinanceUi/data/batchexecute?rpcids=xh8wxf&hl=en"
G_EXCHANGES = ("NASDAQ", "NYSE", "NYSEARCA", "NYSEAMERICAN", "BATS")
# Yahoo식 종목 -> 구글의 (종목, 거래소). 여기 없는 미국 종목은 처음 볼 때 후보 거래소를 대 보고 기억한다 (못 찾으면 None).
# VIX·달러지수·선물·국내 종목은 구글도 10~20분 늦은 값이라 넣지 않았다
G_IDS = {sym: (sym.replace("-", "."), exchange) for sym, exchange in TAPE_STOCKS.items()}
G_IDS.update({"^GSPC": (".INX", "INDEXSP"), "^NDX": ("NDX", "INDEXNASDAQ"), "^DJI": (".DJI", "INDEXDJX"), "^IXIC": (".IXIC", "INDEXNASDAQ"), "^RUT": ("RUT", "INDEXRUSSELL"), "^SOX": ("SOX", "INDEXNASDAQ")})


def _g_quotes(pairs):
    # 게시용에서 웹 자동 수집 중지
    # """구글 파이낸스 화면이 쓰는 일괄 조회 (비공식 경로). [((종목, 거래소), 가격, 그 가격의 시각(초))] — 장외 시간에는 장외 가격. 없는 종목은 빠진다"""
    # form = {"f.req": json.dumps([[["xh8wxf", json.dumps([[[None, list(p)] for p in pairs], 1]), None, "generic"]]])}
    # res = SESSION.post(G_URL, data=form, timeout=6)
    # res.raise_for_status()
    # body = json.loads(next(l for l in res.text.splitlines() if l.startswith("[[")))[0][2]
    # out = []
    # for entry in (json.loads(body)[0] if body else []):
    #     item = entry[0] if entry and isinstance(entry[0], list) else entry
    #     if not item or len(item) < 12 or not item[1] or not item[5]: continue
    #     price, at = item[5][0], ((item[17] if len(item) > 17 else None) or item[11] or [0])[0]  # 17: 정규장 가격의 시각 (11은 마지막으로 고쳐진 때라 장외 시간에도 새로워진다)
    #     if len(item) > 18 and item[16] and item[18] and item[18][0] > at: price, at = item[16][0], item[18][0]  # 장외 가격이 더 새로우면 그것
    #     out.append((tuple(item[1][:2]), price, at))
    # return out
    return []


def _google_once(P):
    # 게시용에서 웹 자동 수집 중지
    # syms = [s for s in _watched() if s in G_IDS or RE_US_TICKER.match(s)]
    # unknown = [s for s in syms if s not in G_IDS][:8]
    # if unknown:  # 거래소를 모르는 종목: 후보 거래소를 한꺼번에 물어 맞는 것을 기억한다
    #     found = {ident[0]: ident for ident, _, _ in _g_quotes([(s.replace("-", "."), e) for s in unknown for e in G_EXCHANGES])}
    #     for s in unknown: G_IDS[s] = found.get(s.replace("-", "."))
    # back = {G_IDS[s]: s for s in syms if G_IDS.get(s)}
    # rows = []
    # for ident, price, at in _g_quotes(list(back)):
    #     sym = back.get(ident)
    #     if sym and price and P["last"].get(sym) != (price, at):
    #         P["last"][sym] = (price, at)
    #         rows.append((sym, price, at * 1000, 0, "g"))
    # return rows
    return []
