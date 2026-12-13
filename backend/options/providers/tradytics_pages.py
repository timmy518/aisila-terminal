"""Tradytics 연속 페이지와 중간 결과."""


def fetch_pages(code, key, request_page):
    rows, cursor, cut, as_of = [], None, "", ""
    for _ in range(80):  # 한 번에 1,000계약 · 부르는 사이 12.5초 — 큰 체인은 몇 분 걸린다
        params = {"symbol": code, "limit": 1000, "apiKey": key}
        if cursor: params["cursor"] = cursor
        try: body = request_page(params)
        except RuntimeError as e:
            if not rows: raise
            cut = str(e)  # 받은 데까지는 쓴다 (만기 앞쪽부터 온다)
            break
        data, meta = body.get("data"), body.get("meta") if isinstance(body.get("meta"), dict) else {}
        items = data if isinstance(data, list) else ((data.get("contracts") or data.get("rows") or []) if isinstance(data, dict) else [])
        rows += [r for r in items if isinstance(r, dict)]
        as_of = str(meta.get("as_of") or as_of)
        page = body.get("pagination") if isinstance(body.get("pagination"), dict) else {}
        cursor = body.get("next_cursor") or meta.get("next_cursor") or page.get("next_cursor") or (data.get("next_cursor") if isinstance(data, dict) else None)
        if not cursor or not items: break
    return rows, cut, as_of
