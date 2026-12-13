"""중국 금리 패널."""
from regional.china.yields import cn_yields
from regional.formats import period
from regional.rates import curve_panel, rate_row, spread_row

def cn_curve(ctx):
    # 게시용에서 웹 자동 수집 중지
    # r = cn_yields()
    # return curve_panel([(name, r[name]) for name in ("2년", "5년", "10년", "30년")], period(r["10년"][-1][0]), "중국 국채 · 이스트머니")
    return None


def cn_rate_rows(ctx):
    # 게시용에서 웹 자동 수집 중지
    # r = cn_yields()
    # rows = [rate_row("국채 2년", r["2년"]), rate_row("국채 10년", r["10년"]), rate_row("국채 30년", r["30년"]), spread_row("장단기 금리차 (10년−2년)", r["10년"], r["2년"], "국채 10년에서 2년을 뺀 값"),
    #         spread_row("중국−미국 10년 금리차", r["10년"], r["미국 10년"], "중국 국채 10년에서 미국 국채 10년을 뺀 값. 깊은 마이너스는 위안화 약세 압력")]
    # return {"kind": "rows", "sub": f"이스트머니 · {period(r['10년'][-1][0])} 기준", "rows": [x for x in rows if x]}
    return None
