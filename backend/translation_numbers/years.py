"""Candidate years for short calendar, fiscal and decade labels."""


def year_candidates(raw, before, attached, suffix):
    if len(raw) != 2 or not raw.isdigit():
        return None
    decade = attached and suffix == "s"
    if not (decade or before.endswith(("'", "’", "‘")) or before in ("fy", "cy")):
        return None
    # FY27 can begin in 2026. Keep the literal number as a possible reading.
    value = int(raw)
    return [value, 1900 + value, 2000 + value, 1999 + value]
