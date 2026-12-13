"""Nasdaq 일정 조회."""
from markets.http import SESSION

def _nasdaq(path):
    res = SESSION.get("https://api.nasdaq.com/api/calendar/" + path, timeout=15)
    res.raise_for_status()
    return res.json().get("data") or {}
