"""항공 등록 자료 표시 항목."""
import requests

from monitoring.http import BROWSER


def registration_details(hexid):  # hexdb.io의 공개 API: 제작사·기종·등록·운항사 부호 (소유자 이름은 싣지 않는다)
    res = requests.get(f"https://hexdb.io/api/v1/aircraft/{hexid}", headers=BROWSER, timeout=15)
    d = res.json() if res.status_code == 200 else {}
    return {"maker": d.get("Manufacturer"), "type": d.get("Type"), "code": d.get("ICAOTypeCode"), "reg": d.get("Registration"), "operator": d.get("OperatorFlagCode")}
