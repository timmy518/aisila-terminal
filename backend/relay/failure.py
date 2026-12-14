"""Keep timestamps and useful status codes without echoing exception details."""
import re
import time


def label(error):
    message = type(error).__name__
    if isinstance(error, ConnectionError):
        match = re.fullmatch(r"웹소켓 연결 거절: HTTP ([0-9]{3})", str(error))
        if match:
            message += " HTTP " + match.group(1)
    status = getattr(error, "code", None)
    if isinstance(status, int) and 100 <= status <= 599:
        message += f" HTTP {status:d}"
    return time.strftime("%H:%M:%S") + " " + message
