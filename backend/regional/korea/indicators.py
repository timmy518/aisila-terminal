"""국내 경제지표 카드."""
from datetime import datetime, timedelta

from regional.calendar_time import KST
from regional.cards import card
from regional.formats import period, sign
from regional.growth import yoy
from regional.korea.ecos import ecos, ecos_series
from regional.memo import memo

def kr_cards(ctx):
    """경제지표: ECOS '100대 통계지표'(한 번에 최신 값만 준다)에서 고른 것 + 물가·수출의 전년 같은 달 대비(월별 자료로 계산)"""
    stats = memo("kr_keystats", 3600, lambda: {r["KEYSTAT_NAME"]: r for r in ecos("KeyStatisticList", rows=200)})
    start, end = (datetime.now(KST) - timedelta(days=1150)).strftime("%Y%m"), datetime.now(KST).strftime("%Y%m")
    cpi = memo("kr_cpi", 3600, lambda: yoy(ecos_series("901Y009", "M", "0", start, end)))
    exports = memo("kr_exports", 3600, lambda: yoy(ecos_series("901Y118", "M", "T002", start, end)))
    pct1, pct2 = (lambda v: f"{v:.1f}%"), (lambda v: f"{v:.2f}%")

    def stat(key, name, fmt, tip=""):
        r = stats.get(key)
        try: return {"name": name, "value": fmt(float(r["DATA_VALUE"])), "note": period(r["CYCLE"]), "dir": 0, "tip": tip or key, "spark": None}
        except (TypeError, ValueError, KeyError): return None

    items = [stat("한국은행 기준금리", "기준금리", pct2), card("소비자물가 상승률", cpi, pct1, "소비자물가지수 총지수의 전년 같은 달 대비"), stat("실업률", "실업률", pct1), stat("고용률", "고용률", pct1),
             stat("경제성장률(실질, 계절조정 전기대비)", "경제성장률", lambda v: sign(v, 1, "%"), "실질 GDP, 계절조정, 전기 대비"), card("수출 증가율", exports, lambda v: sign(v, 1, "%"), "통관 수출금액의 전년 같은 달 대비"),
             stat("경상수지", "경상수지", lambda v: f"{v / 100:,.1f}억 달러"), stat("외환보유액", "외환보유액", lambda v: f"{v / 1e5:,.0f}억 달러"), stat("M2(광의통화, 평잔)", "통화량 M2", lambda v: f"{v / 1000:,.0f}조 원"),
             stat("가계신용", "가계신용", lambda v: f"{v / 1000:,.0f}조 원"), stat("가계대출연체율", "가계대출 연체율", pct2), stat("소비자심리지수", "소비자심리지수", lambda v: f"{v:.1f}", "100보다 높으면 낙관"),
             stat("경제심리지수", "경제심리지수", lambda v: f"{v:.1f}"), stat("선행지수순환변동치", "선행지수 순환변동치", lambda v: f"{v:.1f}", "100보다 높으면 앞으로의 경기를 좋게 본다는 뜻"),
             stat("투자자예탁금", "투자자 예탁금", lambda v: f"{v:.1f}조 원", "증시 대기 자금")]
    return {"kind": "cards", "sub": "한국은행 ECOS · 최근 발표치", "items": [x for x in items if x]}
