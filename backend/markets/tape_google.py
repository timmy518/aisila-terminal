"""미국 체결 테이프의 Google 조회."""
import json

from markets.http import SESSION
from markets.tape_symbols import TAPE_STOCKS

def _tape_google():
    # 게시용에서 웹 자동 수집 중지
    # """구글 파이낸스 화면이 쓰는 일괄 조회로 전 종목을 한 번에 받는다 (비공식 경로)."""
    # pairs = [[None, [sym.replace("-", "."), exchange]] for sym, exchange in TAPE_STOCKS.items()]
    # form = {"f.req": json.dumps([[["xh8wxf", json.dumps([pairs, 1]), None, "generic"]]])}
    # res = SESSION.post("https://www.google.com/finance/_/GoogleFinanceUi/data/batchexecute?rpcids=xh8wxf&hl=en", data=form, timeout=6)
    # res.raise_for_status()
    # line = next(l for l in res.text.splitlines() if l.startswith("[["))
    # rows = []
    # for entry in json.loads(json.loads(line)[0][2])[0]:
    #     item = entry[0] if isinstance(entry[0], list) else entry
    #     extended = item[16][0] if len(item) > 16 and item[16] else None  # 프리마켓·애프터마켓 가격
    #     rows.append({"sym": item[1][0].replace(".", "-"), "price": item[5][0], "ext": extended, "prev": item[7]})
    # if len(rows) < len(TAPE_STOCKS) // 2: raise RuntimeError(f"구글 응답 종목 부족: {len(rows)}개")
    # return rows
    return []
