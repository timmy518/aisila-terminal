"""중국 경제지표 조합."""
from regional.cards import card
from regional.eastmoney import em, em_points
from regional.memo import memo

CN_STATS = [("RPT_ECONOMY_CPI", "NATIONAL_SAME", "소비자물가 상승률", "전년 같은 달 대비", "{:.1f}%"), ("RPT_ECONOMY_PPI", "BASE_SAME", "생산자물가 상승률", "전년 같은 달 대비", "{:.1f}%"),
            ("RPT_ECONOMY_PMI", "MAKE_INDEX", "제조업 PMI", "국가통계국. 50 위면 확장", "{:.1f}"), ("RPT_ECONOMY_PMI", "NMAKE_INDEX", "비제조업 PMI", "국가통계국. 50 위면 확장", "{:.1f}"),
            ("RPT_ECONOMY_GDP", "SUM_SAME", "GDP 성장률", "연초부터의 누계, 전년 같은 기간 대비", "{:.1f}%"), ("RPT_ECONOMY_INDUS_GROW", "BASE_SAME", "산업생산 증가율", "전년 같은 달 대비", "{:.1f}%"),
            ("RPT_ECONOMY_TOTAL_RETAIL", "RETAIL_TOTAL_SAME", "소매판매 증가율", "전년 같은 달 대비", "{:.1f}%"), ("RPT_ECONOMY_CUSTOMS", "EXIT_BASE_SAME", "수출 증가율", "전년 같은 달 대비", "{:.1f}%"),
            ("RPT_ECONOMY_CUSTOMS", "IMPORT_BASE_SAME", "수입 증가율", "전년 같은 달 대비", "{:.1f}%"), ("RPT_ECONOMY_CURRENCY_SUPPLY", "BASIC_CURRENCY_SAME", "통화량 M2 증가율", "전년 같은 달 대비", "{:.1f}%")]


def cn_cards(ctx):
    # 게시용에서 웹 자동 수집 중지
    # def load():
    #     items, got = [], {}
    #     for report, field, name, tip, fmt in CN_STATS:
    #         try:
    #             rows = got.get(report) or got.setdefault(report, em(report))
    #             items.append(card(name, em_points(rows, field), fmt.format, tip))
    #         except Exception as e: print(f"[regions] 중국 {name} 실패: {type(e).__name__}")
    #     try:
    #         rows = em("RPTA_WEB_RATE", sort="TRADE_DATE", size=24)
    #         for field, name in (("LPR1Y", "대출우대금리 1년"), ("LPR5Y", "대출우대금리 5년")):
    #             items.append(card(name, em_points(rows, field, "TRADE_DATE"), "{:.2f}%".format, "LPR. 인민은행이 매달 고시하는 사실상의 기준금리 (5년은 주택담보대출 기준)", spark=False))
    #     except Exception as e: print(f"[regions] 중국 LPR 실패: {type(e).__name__}")
    #     if not [x for x in items if x]: raise RuntimeError("지표를 받지 못함")
    #     return [x for x in items if x]
    # return {"kind": "cards", "sub": "이스트머니 자료 창구 (국가통계국·인민은행 발표치)", "items": memo("cn_cards", 3 * 3600, load)}
    return {"kind": "cards", "items": []}
