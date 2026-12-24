"""Same-origin JSON actions. The main app still authenticates every request."""
import json
from urllib.parse import urlsplit
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from public_sources.errors import SourceError


def result(data, status=200):
    return JSONResponse(data, status_code=status, headers={"Cache-Control":"private, no-store"})


def failed(exc):
    return result({"error":exc.code, "message":exc.message}, exc.status)


def _check(request):
    h = request.headers
    if (h.get("x-aisila-source") != "1" or h.get("sec-fetch-site", "same-origin") != "same-origin"
            or h.get("content-type", "").split(";")[0].strip().lower() != "application/json"):
        raise SourceError("origin")
    if "origin" in h:
        try:
            origin = urlsplit(h["origin"])
            if (origin.scheme not in ("https", "http") or origin.netloc.lower() != h.get("host","").lower()
                    or origin.path or origin.query or origin.fragment or origin.username is not None):
                raise SourceError("origin")
        except ValueError:
            raise SourceError("origin") from None


async def action(request, fn, keys):
    try:
        _check(request)
        buf = bytearray()
        async for chunk in request.stream():
            if len(buf) + len(chunk) > 1024:
                raise SourceError("input")
            buf.extend(chunk)
        try:
            body = json.loads(buf)
        except (ValueError, RecursionError):
            raise SourceError("input") from None
        if not isinstance(body, dict) or set(body) != set(keys):
            raise SourceError("input")
        return result(await run_in_threadpool(fn, **body))
    except SourceError as exc:
        return failed(exc)
    except Exception:
        # A provider, middleware or parser may include a raw query in its message.
        return failed(SourceError("unavailable"))
