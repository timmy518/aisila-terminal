"""주간 순유동성."""
from datetime import datetime, timedelta, timezone

from macro.fred import fred_series
from markets.cache import Cache

def load_liquidity():
    """순유동성 = 연준 총자산 - 재무부 일반계정 - 역레포 (조 달러). 늘면 시중에 돈이 풀리는 방향으로 읽는다."""
    start = (datetime.now(timezone.utc) - timedelta(days=750)).strftime("%Y-%m-%d")
    data = fred_series(["WALCL", "WTREGEN", "RRPONTSYD", "WRESBAL"], start)  # 앞의 둘과 마지막은 백만 달러(수요일 기준 주간), 역레포는 십억 달러(일간)
    tga, reserves, repo = dict(data["WTREGEN"]), dict(data["WRESBAL"]), data["RRPONTSYD"]
    rows = []
    for date, assets in data["WALCL"]:
        if date not in tga: continue
        rrp = next((v for d, v in reversed(repo) if d <= date), 0.0)  # 그 주 수요일까지 나온 마지막 값
        rows.append({"date": date, "assets": assets / 1e6, "tga": tga[date] / 1e6, "rrp": rrp / 1e3, "reserves": reserves.get(date, 0) / 1e6})
    if len(rows) < 14: raise RuntimeError("유동성 자료 부족")
    net = [round(r["assets"] - r["tga"] - r["rrp"], 3) for r in rows]
    part = lambda key, name: {"name": name, "value": round(rows[-1][key], 4), "chg13": round(rows[-1][key] - rows[-14][key], 4)}
    return {"asof": rows[-1]["date"], "net": net[-1], "chg4": round(net[-1] - net[-5], 3), "chg13": round(net[-1] - net[-14], 3), "spark": net,
            "parts": [part("assets", "연준 총자산"), part("tga", "재무부 일반계정"), part("rrp", "역레포"), part("reserves", "은행 지급준비금")]}


LIQUIDITY = Cache("유동성", load_liquidity, 6 * 3600, keep="fred_liquidity.json")
