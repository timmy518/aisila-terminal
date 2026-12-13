"""동아시아 지표 보조 자료."""
from urllib.parse import quote

from regional.http import get

def em(report, sort="REPORT_DATE", size=36, flt=""):
    # 게시용에서 웹 자동 수집 중지
    # """이스트머니(중국의 금융 자료 사이트)의 자료 창구. 열쇠 없이 열려 있다. 최신 것부터 size줄"""
    # url = f"https://datacenter-web.eastmoney.com/api/data/v1/get?reportName={report}&columns=ALL&pageSize={size}&pageNumber=1&sortColumns={sort}&sortTypes=-1" + (f"&filter={quote(flt)}" if flt else "")
    # d = get(url, timeout=15).json()
    # rows = (d.get("result") or {}).get("data")
    # if not rows: raise RuntimeError("이스트머니: " + str(d.get("message"))[:60])
    # return rows
    return []


def em_points(rows, field, date="REPORT_DATE"):
    out = []
    for r in reversed(rows):
        try: out.append((str(r[date])[:7], float(r[field])))
        except (TypeError, ValueError, KeyError): pass
    return out
