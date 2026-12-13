"""기상청 자료실 인자 규칙."""
import re

RE_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,39}$")
RE_VALUE = re.compile(r"^[0-9A-Za-z가-힣_.,:+\-/ ]{0,80}$")
DENY = {"authkey", "servicekey"}
CAPS = {"text": 3_000_000, "json": 3_000_000, "xml": 2_000_000, "image": 12_000_000, "imgurl": 12_000_000, "file": 40_000_000}


def allowed_params(item):
    names = [k for k in item.get("sample", {})]
    for p in item.get("params", []):
        if p and p[0] not in names: names.append(p[0])
    return [n for n in names if RE_NAME.match(n) and n.lower() not in DENY]
