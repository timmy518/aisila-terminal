"""선박의 고정 제원과 명칭."""


def apply_static(ship, p):
    size = p.get("Dimension") or {}
    ship.update(type=p.get("Type") or 0, dest=(p.get("Destination") or "").strip(), name=(p.get("Name") or ship.get("name") or "").strip(), imo=p.get("ImoNumber") or 0, call=(p.get("CallSign") or "").strip(),
                length=(size.get("A") or 0) + (size.get("B") or 0), beam=(size.get("C") or 0) + (size.get("D") or 0), draught=p.get("MaximumStaticDraught") or 0)
