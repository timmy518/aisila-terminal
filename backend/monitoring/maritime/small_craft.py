"""소형 선박의 분할 제원 수신."""


def apply_report(ship, p):
    a, b = p.get("ReportA") or {}, p.get("ReportB") or {}
    if (a.get("Name") or "").strip(): ship["name"] = a["Name"].strip()
    if b.get("ShipType"): ship["type"] = b["ShipType"]
    if (b.get("CallSign") or "").strip(): ship["call"] = b["CallSign"].strip()
