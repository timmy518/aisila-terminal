# """기사 보관 재시도와 대기."""
# import time

# import requests

# from news_archive.state import HOST_BLOCKS, HOST_FAILS, HOST_REST, STATE


# def failed_item(item, host, e):
#     refused = isinstance(e, (requests.ConnectionError, requests.Timeout)) or str(e)[:1] == "5"
#     if refused: HOST_FAILS[host] = HOST_FAILS.get(host, 0) + 1
#     if str(e) in ("403", "429", "401") or (refused and HOST_FAILS[host] >= 4):  # 막거나 연결을 계속 받아 주지 않는 사이트는 30분 쉰다. 쉬고 나서도 또 막히면 두 배씩 더 쉰다
#         HOST_BLOCKS[host] = HOST_BLOCKS.get(host, 0) + 1
#         HOST_REST[host] = time.time() + min(1800 * 2 ** (HOST_BLOCKS[host] - 1), 12 * 3600)
#     if refused and item.get("_tries", 0) < 2:  # 잠깐의 연결 문제일 수 있다: 목록에 적지 않고 10분 뒤에 다시
#         item["_tries"], item["_after"] = item.get("_tries", 0) + 1, time.time() + 600
#         return None
#     result = "받지 못함: " + (type(e).__name__ if not isinstance(e, IOError) or not str(e) else str(e))[:60]
#     STATE["failed"] += 1
#     return result
