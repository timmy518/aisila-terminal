"""보관함 오류 중복 처리."""

_LAST_ERROR = ""


def _record_error(msg):
    global _LAST_ERROR
    if _LAST_ERROR != msg:
        _LAST_ERROR = msg
        if msg:
            print(f"[secret_vault] {msg}")
