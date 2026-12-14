"""Frequency and units are supplied by the agency, including for one point."""
import math
from datetime import date

from public_sources.errors import SourceError

FREQUENCIES = {"D":"일간", "W":"주간", "2W":"격주", "M":"월간", "2M":"격월",
               "Q":"분기", "H":"반기", "Y":"연간", "other":"기타 주기"}


def number(value):
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise SourceError("format")
    try:
        x = float(value)
    except (ValueError, OverflowError, TypeError):
        raise SourceError("format") from None
    if not math.isfinite(x) or abs(x) > 1e100:
        raise SourceError("format")
    return x


def series(key, label, unit, frequency, rows, url, *, source, detail=""):
    if not rows or frequency not in FREQUENCIES:
        raise SourceError("format")
    latest = {}
    for point in rows:
        ref = date.fromisoformat(point["date"]).isoformat()
        if ref != point["date"]:
            raise SourceError("format")
        old = latest.get(ref)
        if not old or old.get("release","") <= point.get("release",""):
            latest[ref] = point
    results = []
    for ref, point in sorted(latest.items(), reverse=True):
        value = number(point["value"])
        decimals = min(10, max(0, int(point.get("decimals", 2))))
        text = "값 없음" if value is None else f"{value:,.{decimals}f} {unit}"
        fields = {"기준 기간": point.get("period") or ref, "관측값":text,
                  "수록 시각":point.get("release",""), "표시":point.get("flag","")}
        results.append({"key":key+":"+ref, "date":ref, "title":label, "url":url, "fields":fields,
                        "value":value, "release":point.get("release",""), "flag":point.get("flag","")})
    return {"records":results, "caption":source+" · "+label,
            "series":{"id":key, "label":label, "frequency":frequency,
                      "period":FREQUENCIES[frequency], "unit":unit, "detail":detail}}
