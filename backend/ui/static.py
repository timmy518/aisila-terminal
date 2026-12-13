"""Return the fixed catalog of laboratory and map assets through the existing routes."""
from fastapi import HTTPException
from fastapi.responses import Response

from ui.assets import ATLAS, LAB, content


def asset_response(name, *, atlas=False):
    if name not in (ATLAS if atlas else LAB):
        raise HTTPException(status_code=404)
    try:
        body = content(("atlas_assets/" if atlas else "") + name)
    except FileNotFoundError:
        raise HTTPException(status_code=404) from None
    mime = "text/css" if name.endswith(".css") else "application/javascript"
    return Response(body, media_type=mime + "; charset=utf-8", headers={"Cache-Control": "no-cache"})
