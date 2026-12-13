"""기상청 자료실 파일과 이미지 응답."""
import re

from fastapi import HTTPException
from fastapi.responses import Response


def download(item_id, item, raw_as, body, base, cut, is_image):
    if raw_as == "img":
        if not is_image: raise HTTPException(status_code=502, detail="그림이 아닙니다")
        return Response(body, media_type=base, headers={"Cache-Control": "private, max-age=60"})
    if raw_as == "file":
        if cut: raise HTTPException(status_code=502, detail="파일이 40MB보다 큽니다. 인자를 좁혀 주세요")
        name = re.sub(r"[^\w.-]", "_", item["path"].rsplit("/", 1)[-1])[:40] or "kma"
        return Response(body, media_type=base or "application/octet-stream", headers={"Content-Disposition": f'attachment; filename="{item_id}_{name}"', "Cache-Control": "no-store"})
