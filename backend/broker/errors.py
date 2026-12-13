"""토스 오류 형식."""
import time

class TossError(Exception):
    def __init__(self, step, code, message, tip=""):
        super().__init__(message)
        self.step, self.code, self.message, self.tip = step, code, message, tip


def stamp(e):
    return time.strftime("%H:%M:%S") + " " + type(e).__name__ + ": " + str(getattr(e, "message", "") or e)[:120]
