"""시장 진단 항목의 등급 경계."""

def _grade(value, cuts):
    """오름차순 기준값 4개로 1~5점을 매긴다."""
    return 1 + sum(value >= c for c in cuts)


def scaled(factor, *values):
    return [value * factor for value in values]
