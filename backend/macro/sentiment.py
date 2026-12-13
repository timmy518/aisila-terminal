"""주식·암호화폐 심리 지표."""
import requests

from markets.cache import Cache
from markets.http import HEADERS

# CNN 지수를 이루는 7개 항목: (응답의 키, 이름, 설명)
FG_PARTS = [
    ("market_momentum_sp500", "시장 모멘텀", "S&P 500이 125일 이동평균보다 얼마나 위에 있나"),
    ("stock_price_strength", "주가 강도", "52주 신고가 종목 수와 신저가 종목 수의 차이"),
    ("stock_price_breadth", "주가 폭", "오르는 종목과 내리는 종목의 거래량 차이"),
    ("put_call_options", "풋·콜 옵션", "하락에 거는 옵션과 상승에 거는 옵션의 비율"),
    ("market_volatility_vix", "변동성", "VIX가 50일 평균보다 얼마나 높은가"),
    ("junk_bond_demand", "정크본드 수요", "투기등급 회사채와 우량 회사채의 금리 차이"),
    ("safe_haven_demand", "안전자산 수요", "최근 20일 주식 수익률과 국채 수익률의 차이"),
]


def load_feargreed():
    out = {"stock": None, "crypto": None, "parts": []}
    # 게시용에서 웹 자동 수집 중지
    # try:
    #     res = requests.get("https://production.dataviz.cnn.io/index/fearandgreed/graphdata", headers=HEADERS, timeout=8)
    #     body = res.json()
    #     fg = body["fear_and_greed"]
    #     out["stock"] = {"score": round(fg["score"]), "rating": fg["rating"], "prev": round(fg["previous_close"]),
    #                     "week": round(fg["previous_1_week"]), "month": round(fg["previous_1_month"])}
    #     out["parts"] = [{"name": name, "note": note, "score": round(body[key]["score"]), "rating": body[key]["rating"]}
    #                     for key, name, note in FG_PARTS if key in body]
    # except Exception as e:
    #     print(f"[market] CNN 공포·탐욕 실패: {e}")
    try:
        res = requests.get("https://api.alternative.me/fng/?limit=31", headers=HEADERS, timeout=8)  # 하루에 한 값, 오늘부터 거꾸로
        days = res.json()["data"]
        fg, past = days[0], lambda n: int(days[n]["value"]) if len(days) > n else None
        out["crypto"] = {"score": int(fg["value"]), "rating": fg["value_classification"].lower(), "prev": past(1), "week": past(7), "month": past(30)}
    except Exception as e:
        print(f"[market] 크립토 공포·탐욕 실패: {e}")
    if not out["stock"] and not out["crypto"]: raise RuntimeError("공포·탐욕 소스 모두 실패")
    return out


FEARGREED = Cache("공포탐욕", load_feargreed, 1800)
