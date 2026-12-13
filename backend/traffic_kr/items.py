"""교통정보 응답 항목 해석."""

def _items(body):
    for path in (("body", "items"), ("response", "body", "items"), ("body", "data"), ("data",), ("items",)):
        cur = body
        for p in path: cur = cur.get(p) if isinstance(cur, dict) else None
        if cur is not None:
            if isinstance(cur, dict): cur = cur.get("item") or []
            return cur if isinstance(cur, list) else [cur]
    return []
