"""실시간 종목 코드 규칙."""
import re

RE_US_TICKER = re.compile(r"^[A-Z]{1,5}(-[A-Z])?$")
RE_KR_TICKER = re.compile(r"^\d{6}\.(KS|KQ)$")
