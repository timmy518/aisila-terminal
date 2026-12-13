"""소셜 제공처별 설정."""
from urllib.parse import urlparse

def _social_host(url):
    return (urlparse(url).hostname or "").lower()


def _host_val(table, host, default):
    return next((v for h, v in table.items() if host == h or host.endswith("." + h)), default)
