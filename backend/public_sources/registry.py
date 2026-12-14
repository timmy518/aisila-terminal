"""List of explicit adapters. Registering a source never connects to it."""
from public_sources import gazette
from public_sources.spec import Provider

_ADAPTERS = (
    Provider("gazette", "C76-03", "Canada Gazette", "부문을 골라 발행 목록을 확인합니다.",
             gazette.lookup, choices=gazette.PARTS, per_hour=18,
             docs="https://gazette.gc.ca/rss/sc-rb-eng.html"),
)
PROVIDERS = {spec.name:spec for spec in _ADAPTERS}
if len(PROVIDERS) != len(_ADAPTERS):
    raise RuntimeError("Duplicate public source")
