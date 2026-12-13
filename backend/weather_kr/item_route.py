"""기상청 자료 상세 경로."""
from fastapi import APIRouter, HTTPException

from weather_kr.catalog import catalog
from weather_kr.catalog_policy import allowed_params
from weather_kr.clock import kst_now, utc_now, ymd

router = APIRouter()

@router.get("/item/{item_id}")
def get_item(item_id: str):
    item = catalog()["items"].get(item_id)
    if not item: raise HTTPException(status_code=404, detail="없는 API")
    names = allowed_params(item)
    notes = {p[0]: [p[1], p[2]] for p in item.get("params", []) if p and p[0] in names}
    return {"id": item["id"], "cat": item["cat"], "sub": item["sub"], "group": item["group"], "name": item["name"], "kind": item["kind"], "path": item["path"],
            "params": [[n, item.get("sample", {}).get(n, ""), *(notes.get(n) or ["", ""])] for n in names], "outputs": item.get("outputs", []),
            "now": {"kst": ymd(kst_now()), "utc": ymd(utc_now())}}
