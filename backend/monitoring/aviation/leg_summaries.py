"""비행 구간 요약."""
from monitoring.aviation.legs import past_legs


def leg_summaries(hexid): return {"flights": [{k: v for k, v in leg.items() if k != "path"} for leg in past_legs(hexid)]}
