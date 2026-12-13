"""종목 기호 비교."""
import re

def ticker_key(ticker):
    """BRK.B, BRK-B, BRK/B, BRKB를 같은 종목으로 맞춘다."""
    return re.sub(r"[^A-Z0-9]", "", ticker.upper())
