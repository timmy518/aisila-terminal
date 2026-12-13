"""OpenSky 인증 요청."""
import requests

from monitoring.cache import cached
from monitoring.config import conf

def _opensky_token():
    cid, secret = conf("opensky_client_id"), conf("opensky_client_secret")
    if not (cid and secret): return None
    def make():
        res = requests.post("https://auth.opensky-network.org/auth/realms/opensky-network/protocol/openid-connect/token",
                            data={"grant_type": "client_credentials", "client_id": cid, "client_secret": secret}, timeout=20)
        res.raise_for_status()
        return res.json()["access_token"]
    return cached("opensky_token:" + cid[:6], 1500, make)


def _token():
    try: return _opensky_token()
    except Exception: return None
