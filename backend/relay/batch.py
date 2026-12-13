"""중계용 보조 묶음 조회."""
import json

# 게시용에서 웹 자동 수집 중지
# GOOGLE_URL = "https://www.google.com/finance/_/GoogleFinanceUi/data/batchexecute?rpcids=xh8wxf&hl=en"


def google_ask(pairs):
    # 게시용에서 웹 자동 수집 중지
    # """구글 일괄 조회 한 번 → [(종목, 거래소, 정규장 값, 시간외 값)]. 틀린 거래소 짝은 빈 줄로 온다"""
    # req = __import__("urllib.request").request
    # form = "f.req=" + __import__("urllib.parse").parse.quote(json.dumps([[["xh8wxf", json.dumps([[[None, p] for p in pairs], 1]), None, "generic"]]]))
    # r = req.Request(GOOGLE_URL, data=form.encode(), headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"})
    # with req.urlopen(r, timeout=15) as res: text = res.read().decode("utf-8", "replace")
    # line = next(l for l in text.splitlines() if l.startswith("[["))
    # out = []
    # for entry in json.loads(json.loads(line)[0][2])[0]:
    #     item = entry[0] if entry and isinstance(entry[0], list) else entry
    #     if not isinstance(item, list) or len(item) < 8 or not item[5] or not isinstance(item[1], list) or len(item[1]) < 2: continue
    #     ext = item[16][0] if len(item) > 16 and item[16] else None
    #     out.append((str(item[1][0]).replace(".", "-"), item[1][1], float(item[5][0]), float(ext) if ext else None))
    # return out
    return []
