# """국내 기사 대기열."""


# def enqueue(get_items, now, seen, queue):
#     for item in get_items() or []:
#         if item.get("lang") != "ko" or item["id"] in seen: continue
#         seen[item["id"]] = now
#         queue.append(item)
#     if len(queue) > 4000: del queue[:len(queue) - 4000]  # 너무 밀리면 오래된 것부터 버린다
