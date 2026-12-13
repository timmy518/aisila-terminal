"""기상청 자료실 요청 인자 선택."""
from weather_kr.catalog_policy import RE_VALUE, allowed_params


def query(item, request):
    q, names = dict(request.query_params), allowed_params(item)
    raw_as = q.get("_as", "")
    params = {k: v for k, v in q.items() if k in names and RE_VALUE.match(v)}
    skipped = sorted(k for k in q if k not in params and k != "_as")
    return raw_as, params, skipped
