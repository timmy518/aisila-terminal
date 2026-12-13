"""국내 금리 곡선과 차이."""
from regional.formats import period
from regional.korea.yields import kr_rates
from regional.rates import curve_panel, rate_row, spread_row

def kr_curve(ctx):
    r = kr_rates()
    return curve_panel([(name, r[name]) for name in ("1년", "2년", "3년", "5년", "10년", "20년", "30년")], period(r["10년"][-1][0]), "국고채 · 한국은행 ECOS")


def kr_rate_rows(ctx):
    r = kr_rates()
    rows = [rate_row("한국은행 기준금리", r["기준"]), rate_row("콜금리 (1일)", r["콜"]), rate_row("CD (91일)", r["CD"]), rate_row("국고채 3년", r["3년"]), rate_row("국고채 10년", r["10년"]),
            rate_row("회사채 3년 AA-", r["AA-"]), spread_row("장단기 금리차 (10년−3년)", r["10년"], r["3년"], "국고채 10년에서 3년을 뺀 값. 0 아래면 장단기 역전"),
            spread_row("신용 스프레드 (AA-−국고 3년)", r["AA-"], r["3년"], "회사채 AA- 3년에서 국고채 3년을 뺀 값. 벌어지면 기업 자금 사정이 나빠진다는 신호"),
            spread_row("하이일드 스프레드 (BBB-−AA-)", r["BBB-"], r["AA-"], "회사채 BBB-에서 AA-를 뺀 값")]
    return {"kind": "rows", "sub": f"한국은행 ECOS · {period(r['3년'][-1][0])} 기준", "rows": [x for x in rows if x]}
