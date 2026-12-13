"""국내 지수·환율 자료 요청."""
from regional.http import get

def naver(path):
    return get("https://m.stock.naver.com/api/" + path, headers={"Referer": "https://m.stock.naver.com/"}).json()


def naver_rt(kind, codes):
    """네이버의 국내 실시간 시세 (kind: index 또는 stock): {코드: 줄}. 서버의 실시간 통로(market.py의 _naver_once)가 쓰는 것과 같은 곳"""
    d = get(f"https://polling.finance.naver.com/api/realtime/domestic/{kind}/{','.join(codes)}", timeout=6, headers={"Referer": "https://m.stock.naver.com/"}).json()
    return {r.get("itemCode"): r for r in d.get("datas") or []}


def naver_fx():
    """원/달러: 하나은행 고시 환율 (네이버). 은행 영업시간에는 수십 초마다 새 회차가 나온다"""
    r = get("https://m.stock.naver.com/front-api/marketIndex/productDetail?category=exchange&reutersCode=FX_USDKRW", timeout=6, headers={"Referer": "https://m.stock.naver.com/"}).json()["result"]
    falling = str((r.get("fluctuationsType") or {}).get("name") or "").upper() in ("FALLING", "LOWER_LIMIT")
    return {"price": float(str(r["closePrice"]).replace(",", "")), "ratio": abs(float(str(r.get("fluctuationsRatio") or 0).replace(",", ""))) * (-1 if falling else 1), "at": str(r.get("localTradedAt") or "")[11:19]}
