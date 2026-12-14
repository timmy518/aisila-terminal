"""Recognize times before interpreting quantities in translated headlines."""
import re


def is_clock_component(text, start):
    if start > 0 and text[start - 1] == ":":
        return True
    if re.match(r"\d{1,2}:\d{2}", text[start:start + 5]):
        return True
    return bool(re.match(r"\d{1,2}h(\d{2})?\b", text[start:start + 6]))
