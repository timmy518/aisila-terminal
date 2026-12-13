"""중국·미국 국채 자료."""
from regional.eastmoney import em
from regional.memo import memo

CN_YIELDS = {"2년": "EMM00588704", "5년": "EMM00166462", "10년": "EMM00166466", "30년": "EMM00166469", "미국 10년": "EMG00001310"}


def cn_yields():
    # 게시용에서 웹 자동 수집 중지
    # def load():
    #     rows = em("RPTA_WEB_TREASURYYIELD", sort="SOLAR_DATE", size=260)
    #     out = {}
    #     for name, field in CN_YIELDS.items():
    #         out[name] = []
    #         for r in reversed(rows):
    #             try: out[name].append((str(r["SOLAR_DATE"])[:10], float(r[field])))
    #             except (TypeError, ValueError, KeyError): pass
    #     return out
    # return memo("cn_yields", 3600, load)
    return {}
