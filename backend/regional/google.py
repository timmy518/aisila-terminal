"""지역 장중 보조 시세."""
import json

from regional.http import HTTP

# 게시용에서 웹 자동 수집 중지
# G_URL = "https://www.google.com/finance/_/GoogleFinanceUi/data/batchexecute?rpcids=xh8wxf&hl=en"


def g_quotes(pairs):
    # 게시용에서 웹 자동 수집 중지
    # """구글 파이낸스 일괄 조회: {(종목, 거래소): {price 현재가, pct 등락률(%), at 그 값의 시각(유닉스 초), name}}. 없는 종목은 빠진다"""
    # form = {"f.req": json.dumps([[["xh8wxf", json.dumps([[[None, list(pair)] for pair in pairs], 1]), None, "generic"]]])}
    # res = HTTP.post(G_URL, data=form, timeout=6)
    # res.raise_for_status()
    # body = json.loads(next(line for line in res.text.splitlines() if line.startswith("[[")))[0][2]
    # out = {}
    # for entry in (json.loads(body)[0] if body else []):
    #     item = entry[0] if entry and isinstance(entry[0], list) else entry
    #     if not item or len(item) < 12 or not item[1] or not item[5] or not isinstance(item[5][0], (int, float)): continue
    #     at = ((item[17] if len(item) > 17 else None) or item[11] or [0])[0]  # 17: 그 가격의 시각 (11은 마지막으로 고쳐진 때)
    #     out[tuple(item[1][:2])] = {"price": item[5][0], "pct": item[5][2] if len(item[5]) > 2 and isinstance(item[5][2], (int, float)) else None, "at": at or 0, "name": str(item[2] or "")}
    # return out
    return {}
