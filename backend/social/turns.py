"""소셜 수집 순서 계산에만 사용하는 제공처별 지연 시간."""
from social.hosts import _host_val, _social_host


def turn_delay(url, turn, gaps):
    host = _social_host(url)
    step = _host_val(gaps, host, 0)
    index = turn.get(host, 0)
    turn[host] = index + 1
    return index * step
