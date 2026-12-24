"""NYC DEP citywide totals only. The client cannot submit SoQL or arbitrary datasets."""
import re

from public_sources.errors import SourceError
from public_sources.observations import series
from public_sources.transport import fetch_json

DATASET = "ia2d-e54m"
COLUMNS = {
    "daily":("하루 물 사용량","nyc_consumption_million_gallons_per_day","백만 갤런/일", 2),
    "per_capita":("1인당 하루 물 사용량","per_capita_gallons_per_person_per_day","갤런/인/일", 2),
    "population":("뉴욕시 인구","new_york_city_population","명", 0),
}
CHOICES = {key:row[0] for key,row in COLUMNS.items()}


def lookup(query, credential):
    if query not in COLUMNS:
        raise SourceError("input")
    label, column, unit, digits = COLUMNS[query]
    raw = fetch_json("nyc", "/resource/" + DATASET + ".json", params={
        "$select":"year," + column, "$order":"year DESC", "$limit":60,
    })
    if not isinstance(raw, list):
        raise SourceError("format")
    points = []
    for item in raw[:60]:
        year = str(item["year"])
        if not re.fullmatch(r"(19|20)[0-9][0-9]", year):
            raise SourceError("format")
        points.append({"date":year+"-01-01", "period":year, "value":item.get(column), "decimals":digits})
    return series("nyc-"+query, label, unit, "Y", points,
                  "https://data.cityofnewyork.us/d/"+DATASET, source="NYC Open Data",
                  detail="NYC DEP · 뉴욕시 연간 집계 · 기준연도를 1월 1일에 표시합니다.")
