"""Whitespace-normalized labels and allowlisted query shapes for public records."""
from datetime import date
import re

TEXT_PATTERN = r"[^\W_][\w .,()&'’·+\-]{1,79}"
PLACE_PATTERN = r"[^\W\d_][^\W\d_ ]*(?:[ .'\-·’][^\W\d_]+){0,7}"


def label(value, limit=160):
    if not isinstance(value, str):
        return ""
    return " ".join(re.sub(r"[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]", " ", value).split())[:limit]


def day(value):
    if not isinstance(value, str):
        return ""
    try:
        return date.fromisoformat(value[:10]).isoformat()
    except ValueError:
        return ""
