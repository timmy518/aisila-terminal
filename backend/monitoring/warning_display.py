"""Turn active weather warnings into map rows without fetching data."""
from monitoring.warning_records import pick, stamp_kst

WRN_KO = {"W": "강풍", "R": "호우", "C": "한파", "D": "건조", "O": "폭풍해일", "N": "지진해일", "V": "풍랑", "T": "태풍", "S": "대설", "Y": "황사", "H": "폭염", "F": "안개"}
LVL_KO = {"1": "주의보", "2": "경보", "주의": "주의보", "예비": "예비특보"}
CMD_KO = {"1": "발표", "2": "해제", "3": "연장", "4": "변경", "5": "변경해제", "6": "정정", "7": "예비특보"}


def warning_rows(records, locate):
    rows, unplaced, taken = [], 0, {}
    for record in records:
        cmd = pick(record, "cmd")
        if cmd in ("2", "해제"):
            continue
        area = pick(record, "area")
        point = locate(area) or locate(record.get("REG_UP_KO"))
        if not point:
            unplaced += 1
            continue

        # Offset reports sharing a location, retaining the service's input order.
        index = taken.get(point, 0)
        taken[point] = index + 1
        raw_kind = pick(record, "kind")
        kind = WRN_KO.get(raw_kind) or raw_kind or "특보"
        raw_level = pick(record, "level")
        level = LVL_KO.get(raw_level, raw_level)
        rows.append([
            round(point[0] + 0.04 * index, 3),
            round(point[1] + 0.02 * (index % 2), 3),
            f"{area} {kind}{level}", kind, level, area,
            stamp_kst(pick(record, "fc")), stamp_kst(pick(record, "ef")),
            CMD_KO.get(cmd, cmd),
        ])
    return rows, unplaced
