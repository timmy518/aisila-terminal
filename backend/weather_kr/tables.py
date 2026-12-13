"""기상청 자료 표와 안내문."""

def table(cols, rows, **extra): return {"cols": cols, "rows": rows, **{k: v for k, v in extra.items() if v not in ("", None)}}


def odd(text, rows):
    """자료 줄을 하나도 못 읽었을 때 응답 앞머리를 알림으로 (꼴이 바뀌었거나 그 시각의 자료가 아직 없을 때 원인을 볼 수 있게)"""
    return "" if rows else "읽은 자료가 없습니다: " + " ".join(text.split())[:140]
