"""유로존 국채 시계열."""
from regional.europe.ecb import ecb
from regional.memo import memo

EU_CURVE = {"1년": "SR_1Y", "2년": "SR_2Y", "5년": "SR_5Y", "10년": "SR_10Y", "20년": "SR_20Y", "30년": "SR_30Y"}


def eu_yields():
    def load():
        raw = ecb("YC/B.U2.EUR.4F.G_N_A.SV_C_YM." + "+".join(EU_CURVE.values()), 260)
        return {name: next((s for key, s in raw.items() if key.endswith("." + tail)), []) for name, tail in EU_CURVE.items()}
    return memo("eu_yields", 3 * 3600, load)
