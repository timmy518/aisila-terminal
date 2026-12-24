"""Read one public Statistics Canada WDS vector per request."""
from datetime import datetime
import re

from public_sources.errors import SourceError
from public_sources.observations import series
from public_sources.transport import fetch_json

INDICATORS = {
    "41690973":"소비자물가 · 전체 · 원계열",
    "41690914":"소비자물가 · 전체 · 계절조정",
    "41690915":"소비자물가 · 식품 · 계절조정",
    "41690918":"소비자물가 · 의류 및 신발 · 계절조정",
    "41690921":"소비자물가 · 여가·교육·독서 · 계절조정",
    "2062815":"실업률 · 15세 이상 · 계절조정",
    "2062816":"경제활동참가율 · 15세 이상 · 계절조정",
    "2062817":"고용률 · 15세 이상 · 계절조정",
    "62305752":"지출 기준 실질 GDP · 계절조정 연율",
    "62305753":"실질 국내 최종 수요 · 계절조정 연율",
    "62305750":"실질 서비스 수입 · 계절조정 연율",
    "65201210":"산업별 실질 GDP · 전체 산업 · 계절조정 연율",
}
ROOT = "/t1/wds/rest/"
FREQ = {1:"D", 2:"W", 4:"2W", 6:"M", 7:"2M", 9:"Q", 11:"H", 12:"Y"}
STATUS = {0:"", 1:"미제공", 2:"0으로 반올림", 3:"품질 A", 4:"품질 B", 5:"품질 C", 6:"품질 D",
          7:"주의", 8:"공표 불가", 9:"해당 없음", 10:"검출한계 미만"}
UNIT = {17:"지수", 239:"%", 81:"CAD"}


def _read(method, vector, **params):
    raw = fetch_json("statcan", ROOT + method, post=[{"vectorId":vector, **params}])
    if not isinstance(raw, list) or len(raw) != 1 or raw[0].get("status") != "SUCCESS":
        raise SourceError("missing")
    data = raw[0]["object"]
    if data.get("vectorId") != vector or data.get("responseStatusCode") != 0:
        raise SourceError("format")
    return data


def _point(raw, frequency, scale):
    if raw["frequencyCode"] != frequency or raw["scalarFactorCode"] != scale:
        raise SourceError("format")
    status, symbol = raw["statusCode"], raw["symbolCode"]
    value = raw.get("value")
    flags = [STATUS.get(status, "상태 코드 확인"), {0:"",1:"잠정",3:"수정"}.get(symbol, "기호 확인")]
    if raw.get("securityLevelCode") != 0:
        value, flags = None, ["비공개"]
    if status not in (0, 3, 4, 5, 6, 7):
        value = None
    release = raw.get("releaseTime") or ""
    if release:
        release = datetime.fromisoformat(release).isoformat(timespec="minutes")
    return {"date":raw["refPer"], "period":" ~ ".join(filter(None,[raw["refPer"],raw.get("refPer2")])),
            "value":value, "decimals":raw["decimals"], "flag":" · ".join(filter(None, flags)), "release":release}


def lookup(query, credential):
    if not re.fullmatch("[1-9][0-9]{0,9}", query):
        raise SourceError("input")
    meta = _read("getSeriesInfoFromVector", int(query))
    obs = _read("getDataFromVectorsAndLatestNPeriods", int(query), latestN=60)
    code, scale = meta["frequencyCode"], meta["scalarFactorCode"]
    product = str(meta["productId"])
    if (not re.fullmatch("[0-9]{8}", product) or obs.get("productId") != meta["productId"]
            or type(scale) is not int or not 0 <= scale <= 9):
        raise SourceError("format")
    label = INDICATORS.get(query) or str(meta["SeriesTitleEn"])[:150]
    unit_id = meta["memberUomCode"]
    unit = UNIT.get(unit_id, "단위 코드 " + str(unit_id))
    if scale:
        unit = ("백만 " if scale == 6 else "10^"+str(scale)+" ") + unit
    points = [_point(x, code, scale) for x in obs["vectorDataPoint"][:60]]
    desc = f"v{query} · 표 {product} · 원주기 코드 {code} · " + str(meta["SeriesTitleEn"])[:220]
    if meta.get("terminated"):
        desc += " · 공표 종료"
    url = "https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=" + product + "01"
    return series("v"+query, label, unit, FREQ.get(code,"other"), points, url,
                  source="Statistics Canada", detail=desc)
