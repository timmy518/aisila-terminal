"""Bounded, direct HTTPS only. Provider code selects a host, never the browser."""
from http.client import HTTPException, HTTPSConnection
import json
import re
from time import monotonic
from urllib.parse import urlencode

from public_sources.errors import SourceError

HOSTS = {
    "ted": "api.ted.europa.eu",
    "spending": "api.usaspending.gov",
    "gdelt": "api.gdeltproject.org",
    "openalex": "api.openalex.org",
    "arxiv": "export.arxiv.org",
    "crossref": "api.crossref.org",
    "aeroapi": "aeroapi.flightaware.com",
    "fr24": "fr24api.flightradar24.com",
    "opencorporates": "api.opencorporates.com",
    "etherscan": "api.etherscan.io",
    "openweather": "api.openweathermap.org",
    "factcheck": "factchecktools.googleapis.com",
    "youtube": "youtube.googleapis.com",
    "nonprofit": "projects.propublica.org",
    "gleif": "api.gleif.org",
    "gazette": "gazette.gc.ca",
    "statcan": "www150.statcan.gc.ca",
    "companies": "api.company-information.service.gov.uk",
    "places": "secure.geonames.org",
    "datagov": "api.gsa.gov",
    "nyc": "data.cityofnewyork.us",
}
MAX_BODY = 1_500_000
TIMEOUT = 8
AUTH_HEADERS = frozenset({"Authorization", "X-Api-Key", "X-App-Token", "X-Goog-Api-Key", "Accept-Version", "x-apikey"})


def _body(response, deadline):
    status = response.status
    if status in (401, 403):
        raise SourceError("upstream_auth")
    if status == 404:
        raise SourceError("missing")
    if status == 429:
        raise SourceError("limit")
    if status != 200:
        # This includes redirects, which could leak a query string or an auth header.
        raise SourceError("unavailable")
    if response.getheader("Content-Encoding", "identity").lower() != "identity":
        raise SourceError("format")
    length = response.getheader("Content-Length")
    if length is not None and (not length.isdigit() or int(length) > MAX_BODY):
        raise SourceError("format")
    buf = bytearray()
    while len(buf) <= MAX_BODY:
        part = response.read1(min(65536, MAX_BODY + 1 - len(buf)))
        if monotonic() > deadline:
            raise SourceError("unavailable")
        if not part:
            if not buf or (length is not None and len(buf) != int(length)):
                raise SourceError("format")
            return bytes(buf)
        buf.extend(part)
    raise SourceError("format")


def fetch(service, path, *, params=None, post=None, auth=None):
    host = HOSTS.get(service)
    fixed = service == "factcheck" and path == "/v1alpha1/claims:search"
    if (not host or not (fixed or re.fullmatch(r"/[A-Za-z0-9][A-Za-z0-9_./-]{0,300}", path))
            or ".." in path or (auth and set(auth) - AUTH_HEADERS)):
        raise SourceError("input")
    target = path + ("?" + urlencode(params) if params else "")
    if len(target) > 2400:
        raise SourceError("input")
    headers = {"User-Agent": "AISiLa-Terminal/0.2 (public data reader)",
               "Accept-Encoding": "identity", "Connection": "close"}
    if auth:
        headers.update(auth)
    body = None
    if post is not None:
        body = json.dumps(post, allow_nan=False).encode("utf8")
        headers["Content-Type"] = "application/json"
    timeout = 18 if service in ("spending","gdelt") else TIMEOUT
    deadline = monotonic() + timeout * 2
    conn = HTTPSConnection(host, timeout=timeout)
    try:
        conn.request("GET" if body is None else "POST", target, body=body, headers=headers)
        with conn.getresponse() as response:
            return _body(response, deadline)
    except (OSError, HTTPException, ValueError, UnicodeError):
        raise SourceError("unavailable") from None
    finally:
        conn.close()


def fetch_json(*args, **kwargs):
    raw = fetch(*args, **kwargs)
    try:
        return json.loads(raw, parse_constant=_invalid)
    except (ValueError, RecursionError):
        raise SourceError("format") from None


def _invalid(value):
    raise ValueError("Nonfinite number")
