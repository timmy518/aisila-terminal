"""기상청 자료실 호출 경로."""
from fastapi import APIRouter, HTTPException, Request

from weather_kr.catalog import catalog
from weather_kr.download import download
from weather_kr.preview import preview
from weather_kr.query import query
from weather_kr.request import request_data

router = APIRouter()

@router.get("/call/{item_id}")
def get_call(item_id: str, request: Request):
    """목록의 API 하나를 부른다. 인자는 그 API의 안내에 있는 이름만, 값은 글자·숫자·몇 가지 기호만 받는다. _as=img|file 이면 받은 것을 그대로(그림·파일) 내준다"""
    item = catalog()["items"].get(item_id)
    if not item: raise HTTPException(status_code=404, detail="없는 API")
    raw_as, params, skipped = query(item, request)
    kind = item["kind"]
    if kind == "file" and raw_as != "file": return {"kind": "file", "note": "파일을 내려받는 API입니다. '파일 받기'를 누르면 40MB까지 받습니다 (받은 크기만큼 하루 용량에서 나갑니다)."}
    result = request_data(item_id, item, params, kind, raw_as)
    if isinstance(result, dict):
        return result
    body, ctype, cut = result
    base = ctype.split(";")[0].strip().lower()
    is_image = base.startswith("image/")
    if raw_as in ("img", "file"):
        return download(item_id, item, raw_as, body, base, cut, is_image)
    return preview(body, base, cut, skipped, is_image)
