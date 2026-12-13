"""OCC 미결제약정 표 해석."""
from options.contracts import _opt_key


def open_interest(content, roots):
    out = {}
    for line in content.decode("utf-8", "replace").splitlines():
        p = [x.strip() for x in line.split("\t")]
        if len(p) < 10 or p[0] not in roots or not all(x.isdigit() for x in p[2:7]): continue
        strike = int(p[5]) + int(p[6]) / 10 ** len(p[6])
        for side, i in (("C", 8), ("P", 9)):
            if side in p[7] and p[i].replace(",", "").isdigit():
                key = _opt_key(p[0], p[2][2:], p[3].zfill(2), p[4].zfill(2), side, strike)
                if key is not None:
                    out[key] = int(p[i].replace(",", ""))
    return out
