"""배당 이력의 양수 합계. 자료 제공자와 무관한 계산만 수행한다."""


def positive_total(hist):
    if not hist.empty and "Dividends" in hist.columns:
        total = float(hist["Dividends"].sum())
        if total > 0:
            return total
    return 0.0
