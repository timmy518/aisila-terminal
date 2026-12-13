"""유로존 금리 패널."""
from regional.europe.yields import EU_CURVE, eu_yields
from regional.formats import period
from regional.rates import curve_panel, rate_row, spread_row

def eu_curve(ctx):
    r = eu_yields()
    return curve_panel([(name, r[name]) for name in EU_CURVE], period(r["10년"][-1][0]), "유로존 국채(AAA 등급) · 유럽중앙은행")


def eu_rate_rows(ctx):
    r = eu_yields()
    rows = [rate_row("국채 2년 (AAA)", r["2년"]), rate_row("국채 10년 (AAA)", r["10년"]), rate_row("국채 30년 (AAA)", r["30년"]), spread_row("장단기 금리차 (10년−2년)", r["10년"], r["2년"], "AAA 등급 국채 10년에서 2년을 뺀 값")]
    return {"kind": "rows", "sub": f"유럽중앙은행 · {period(r['10년'][-1][0])} 기준", "rows": [x for x in rows if x]}
