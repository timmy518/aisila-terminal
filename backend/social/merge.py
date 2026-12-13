"""여러 계정의 소셜 글 병합."""


def merge_posts(states):
    seen, items = set(), []
    for it in sorted((i for s in list(states.values()) for i in s["items"]), key=lambda i: -i["ts"]):
        if it["id"] in seen: continue
        seen.add(it["id"])
        items.append(it)
    return items
