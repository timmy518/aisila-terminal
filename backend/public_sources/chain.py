"""Etherscan mainnet gas and utilization estimates. Never submit wallet identifiers."""
from public_sources.errors import SourceError
from public_sources.observations import number
from public_sources.transport import fetch_json


def lookup(query, credential):
    if query!="gas":
        raise SourceError("input")
    data = fetch_json("etherscan","/v2/api",params={
        "chainid":1,"module":"gastracker","action":"gasoracle","apikey":credential,
    })
    if str(data.get("status"))!="1":
        if "rate limit" in str(data.get("result","")).lower():
            raise SourceError("limit")
        raise SourceError("upstream_auth")
    item=data["result"]
    height=str(item["LastBlock"])
    if not height.isdigit() or len(height)>14:
        raise SourceError("format")
    fields={"기준 블록":height}
    for k, desc in [("SafeGasPrice","낮음"),("ProposeGasPrice","표준"),("FastGasPrice","빠름"),
                    ("suggestBaseFee","기본 수수료")]:
        value=number(item.get(k))
        if value is not None and value>=0:
            fields[desc]=f"{value:.9f}".rstrip("0").rstrip(".")+" Gwei"
    ratios=[]
    for part in (item.get("gasUsedRatio") or "").split(",")[:12]:
        n=number(part)
        if n is not None and 0<=n<=1:
            ratios.append(f"{n*100:.1f}%")
    if ratios:
        fields["최근 블록 사용 비율"]=" · ".join(ratios)
    return {"caption":"Etherscan · Ethereum 메인넷 · 수수료 추정치",
            "records":[{"key":height,"date":"","title":"네트워크 집계","fields":fields,
                        "url":"https://etherscan.io/gastracker"}]}
