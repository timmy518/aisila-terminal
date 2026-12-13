"""리서치 종목 코드 검사."""
import re

from fastapi import HTTPException

RE_SYMBOL = re.compile(r"^[A-Z^][A-Z0-9.\-]{0,9}$")


def clean_symbol(sym):
    sym = (sym or "").strip().upper().replace("/", "-")
    if not RE_SYMBOL.match(sym): raise HTTPException(status_code=400, detail="종목 코드 형식이 아닙니다")
    return sym
