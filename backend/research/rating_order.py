"""애널리스트 평가 정렬 기준."""


def rating_order(models, ticker):
    # TipRanks 화면에 나오는 순서 그대로 (최신순이고, 같은 날짜 안의 순서도 그쪽이 정해 준 대로). 그 순서표에 없는 것은 날짜순으로 뒤에 붙인다
    extra = next((s for s in models.get("stocks_extra") or [] if str(s.get("_id", "")).upper() == ticker), {})
    shown = {key: n for n, key in enumerate((extra.get("analysts") or {}).get("ratings") or [])}
    ratings = sorted(models.get("ratings") or [], key=lambda r: r.get("date") or "", reverse=True)
    return ratings, shown
