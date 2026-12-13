"""유럽 경제지표 조합."""
from datetime import datetime, timedelta, timezone

from macro.fred import fred_series
from regional.cards import card, thin
from regional.europe.ecb import ecb
from regional.europe.eurostat import eurostat
from regional.formats import sign
from regional.growth import yoy
from regional.memo import memo

def eu_cards(ctx):
    def load():
        items = []
        def add(name, fn):
            try: items.append(fn())
            except Exception as e: print(f"[regions] 유럽 {name} 실패: {type(e).__name__}")
        add("예금금리", lambda: card("예금금리 (정책금리)", thin(next(iter(ecb("FM/D.U2.EUR.4F.KR.DFR.LEV", 400).values())), 20), "{:.2f}%".format, "유럽중앙은행 예금금리(DFR)", prev=False))
        def hicp():
            idx = fred_series(["CP0000EZ19M086NEST"], (datetime.now(timezone.utc) - timedelta(days=1500)).strftime("%Y-%m-%d"))["CP0000EZ19M086NEST"]
            return card("소비자물가 상승률", yoy([(d[:7].replace("-", ""), v) for d, v in idx]), "{:.1f}%".format, "유로존 HICP, 전년 같은 달 대비 (FRED의 지수로 계산)")
        add("물가", hicp)
        add("실업률", lambda: card("실업률", eurostat("une_rt_m", "geo=EA21&s_adj=SA&age=TOTAL&sex=T&unit=PC_ACT&lastTimePeriod=36"), "{:.1f}%".format, "유로존, 계절조정 (Eurostat)"))
        def gdp():
            for geo in ("EA21", "EA20"):
                pts = eurostat("namq_10_gdp", f"geo={geo}&unit=CLV_PCH_PRE&s_adj=SCA&na_item=B1GQ&lastTimePeriod=12")
                if pts: return card("경제성장률", pts, lambda v: sign(v, 1, "%"), "유로존 실질 GDP, 전기 대비 (Eurostat)")
            raise RuntimeError("자료 없음")
        add("성장률", gdp)
        add("자산", lambda: card("유럽중앙은행 자산", next(iter(ecb("ILM/W.U2.C.T000000.Z5.Z01", 160).values())), lambda v: f"{v / 1e6:,.2f}조 유로", "유로시스템 총자산 (주간)"))
        add("스트레스", lambda: card("금융 스트레스 지수", thin(next(iter(ecb("CISS/D.U2.Z0Z.4F.EC.SS_CIN.IDX", 260).values())), 5), "{:.3f}".format, "CISS. 0~1, 높을수록 금융시장 불안이 크다 (유럽중앙은행)", prev=False))
        if not [x for x in items if x]: raise RuntimeError("지표를 받지 못함")
        return [x for x in items if x]
    return {"kind": "cards", "sub": "유럽중앙은행 · Eurostat · FRED", "items": memo("eu_cards", 3 * 3600, load)}
