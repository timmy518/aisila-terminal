"""일본 금리 곡선과 차이."""
from regional.formats import period
from regional.japan.yields import JGB_COLS, jgb
from regional.rates import curve_panel, rate_row, spread_row

def jp_curve(ctx):
    r = jgb()
    return curve_panel([(name, r[name]) for name in JGB_COLS], period(r["10년"][-1][0]), "일본 국채 · 재무성")


def jp_rate_rows(ctx):
    r = jgb()
    rows = [rate_row("국채 2년", r["2년"]), rate_row("국채 10년", r["10년"]), rate_row("국채 30년", r["30년"]), spread_row("장단기 금리차 (10년−2년)", r["10년"], r["2년"], "국채 10년에서 2년을 뺀 값")]
    return {"kind": "rows", "sub": f"재무성 · {period(r['10년'][-1][0])} 기준", "rows": [x for x in rows if x]}
