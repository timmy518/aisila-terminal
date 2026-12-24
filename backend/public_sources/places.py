"""Populate regional context from GeoNames populated places, never street addresses."""
from public_sources.errors import SourceError
from public_sources.labels import label
from public_sources.observations import number
from public_sources.transport import fetch_json


def lookup(query, credential):
    data = fetch_json("places", "/searchJSON", params={"name":query, "username":credential, "lang":"ko",
                      "maxRows":10, "featureClass":"P", "style":"MEDIUM"})
    if "status" in data:
        code = data["status"].get("value")
        if code in (18, 19, 20):
            raise SourceError("limit")
        raise SourceError("upstream_auth" if code == 10 else "format")
    if not isinstance(data.get("geonames"), list):
        raise SourceError("format")
    rows = []
    for r in data["geonames"][:10]:
        if r.get("fcl") != "P" or type(r.get("geonameId")) is not int:
            continue
        lon, lat = number(r.get("lng")), number(r.get("lat"))
        if lon is None or lat is None or abs(lon)>180 or abs(lat)>90:
            continue
        key, title = str(r["geonameId"]), label(r.get("name"))
        if not title:
            continue
        center = [round(lon,2), round(lat,2)]
        rows.append({"key":key, "title":title, "url":"https://www.geonames.org/"+key+"/",
                     "date":"", "center":center,
                     "fields":{"국가":label(r.get("countryName")), "국가 코드":label(r.get("countryCode")),
                               "행정구역":label(r.get("adminName1")), "지명 번호":key,
                               "지역 중심":f"{center[1]:.2f}, {center[0]:.2f}"}})
    return {"records":rows, "caption":"GeoNames · CC BY 4.0 · 도시와 마을 중심 근삿값"}
