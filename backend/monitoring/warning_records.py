"""기상특보 응답 해석."""
import json
import re
from datetime import datetime, timedelta, timezone

FIELD_NAMES = {"area": ("REG_KO", "REG_NM", "AREA_NM", "STN_KO", "STN_NM", "NAME", "REG_UP_KO", "AREA"), "kind": ("WRN", "WRN_ID", "WRN_KO", "WRN_NM", "KIND"), "level": ("LVL", "WRN_LVL", "LEVEL"),
               "cmd": ("CMD", "CMD_KO"), "fc": ("TM_FC", "TM", "TM_IN"), "ef": ("TM_EF", "TM_ST", "TM_EF_ST")}


def pick(rec, field):
    for name in FIELD_NAMES[field]:
        if name in rec and str(rec[name]).strip() not in ("", "-"): return str(rec[name]).strip()
    return ""


def kma_records(text):
    """기상청 응답을 레코드 목록으로: JSON이면 그 안의 첫 dict 목록, 글이면 '#' 머리줄의 열 이름(없으면 문서의 열 순서)으로 쉼표 줄을 나눈다"""
    s = text.strip()
    if s[:1] in "[{":
        try:
            body = json.loads(s)
            def dig(x):
                if isinstance(x, list) and x and all(isinstance(i, dict) for i in x): return x
                if isinstance(x, dict):
                    for v in x.values():
                        found = dig(v)
                        if found: return found
                return None
            return dig(body) or []
        except ValueError: pass
    header, out = None, []
    for line in s.splitlines():
        row = line.strip()
        if not row: continue
        if row.startswith("#"):
            tokens = [t.strip() for t in row.lstrip("#").split(",") if t.strip()]
            if len(tokens) >= 4 and sum(1 for t in tokens if re.fullmatch(r"[A-Z][A-Z0-9_]{1,15}", t)) >= 3: header = tokens  # 열 이름 줄
            continue
        parts = [p.strip() for p in row.split(",")]
        if parts and parts[-1] == "": parts.pop()
        if header and len(parts) >= min(len(header), 5): out.append(dict(zip(header, parts)))
        elif len(parts) >= 9: out.append(dict(zip(["REG_UP", "REG_UP_KO", "REG_ID", "REG_KO", "TM_FC", "TM_EF", "WRN", "LVL", "CMD", "ED_TM"], parts)))
    return out


def stamp_kst(text, pattern="%Y%m%d%H%M"):
    try: return int(datetime.strptime(str(text).strip()[:len(pattern) + 2], pattern).replace(tzinfo=timezone(timedelta(hours=9))).timestamp())
    except (TypeError, ValueError): return 0
