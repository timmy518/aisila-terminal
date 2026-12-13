"""종목 시세의 거래 시간대."""


def session_label(price):
    state = price.get("marketState") or ""
    ext = "pre" if state.startswith("PRE") else "post" if state.startswith("POST") or state == "CLOSED" else ""
    return state, ext
