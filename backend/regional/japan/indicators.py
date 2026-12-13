"""일본 경제지표 조합."""
from datetime import datetime, timedelta, timezone

from macro.fred import fred_series
from regional.cards import card, thin
from regional.eastmoney import em, em_points
from regional.japan.yields import jgb
from regional.memo import memo

JP_STATS = [("EMG00342252", "정책금리", "일본은행 금융정책결정회의의 결정", 2), ("EMG00005004", "소비자물가 상승률", "전국 CPI, 전년 같은 달 대비", 1), ("EMG00158099", "근원 물가 상승률", "신선식품을 뺀 CPI, 전년 같은 달 대비", 1),
            ("EMG00005047", "실업률", "계절조정", 1), ("EMG00005117", "경기선행지수", "경기동향지수 선행 종합지수", 1)]


def jp_cards(ctx):
    def load():
        pct = lambda digits: (lambda v: f"{v:.{digits}f}%")
        items = []
        # 게시용에서 웹 자동 수집 중지
        # for code, name, tip, digits in JP_STATS:
        #     try: items.append(card(name, em_points(em("RPT_ECONOMICVALUE_JPAN", flt=f'(INDICATOR_ID="{code}")'), "VALUE"), (lambda v: f"{v:.1f}") if code == "EMG00005117" else pct(digits), tip))
        #     except Exception as e: print(f"[regions] 일본 {name} 실패: {type(e).__name__}")
        try:
            assets = fred_series(["JPNASSETS"], (datetime.now(timezone.utc) - timedelta(days=1500)).strftime("%Y-%m-%d"))["JPNASSETS"]
            items.append(card("일본은행 자산", [(d[:7], v) for d, v in assets], lambda v: f"{v / 1e4:,.0f}조 엔", "일본은행 총자산 (FRED JPNASSETS)"))
        except Exception as e: print(f"[regions] 일본은행 자산 실패: {type(e).__name__}")
        return [x for x in items if x]
    items = memo("jp_cards", 3 * 3600, load)
    r = jgb()
    ten = card("국채 10년 금리", thin(r["10년"], 5), lambda v: f"{v:.2f}%", "재무성 고시 금리", prev=False)
    if not items and not ten: raise RuntimeError("지표를 받지 못함")
    return {"kind": "cards", "sub": "재무성 · FRED", "items": items + ([ten] if ten else [])}
