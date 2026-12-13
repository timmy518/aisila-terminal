"""조위 근거 자료 현황."""
from coastal.signals.cache import refresh
from coastal.signals.rules import RULE

def status():
    c = refresh()
    return {"official": c["official"], "quakes": len(c["quakes"]), "wx": len(c["wx"]), "errors": c["errors"], "rule": RULE}
