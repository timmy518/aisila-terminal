"""Check 2,714 deterministic inputs against the pre-extraction outputs."""
import collections
import datetime as dt
import hashlib
import itertools
import json
import unittest

from options import contracts, enrichment, pricing, sessions


def samples():
    cases=collections.defaultdict(list)
    for kind,S,K,days,iv in itertools.product("CP",[80,100,120],[85,100,115],[0,.001,1,20,90,365],[.05,.25,1.5]):
        t=days/365; val=pricing._bs_price(kind,S,K,t,iv)
        cases['pricing'].append((val,pricing._bs_greeks(kind,S,K,t,iv) if t else None,pricing._bs_iv(kind,S,K,t,val)))
    for date,shift in itertools.product(range(365),[48600,48601,52200,52201,72000,75600]):
        stamp=dt.datetime(2026,1,1,tzinfo=dt.timezone.utc).timestamp()+date*86400+shift
        cases['clock'].append((sessions._md_session(stamp),sessions._live_session(stamp)))
    for sample in [None,'','AAPL261218C00345000','AAPL  261218C00345000','O:AAPL261218P00345750','INVALID','O:SPXW270115P04500000','AA260618X00100000']:
        cases['contract'].append(contracts._opt_parse_occ_symbol(sample))
    for k,exp,spot,oi,iv,gamma,bid in itertools.product('CP',['2026-11-13','2026-12-18'],[0,100],[None,0,10],[None,.3],[0,None],[0,5]):
        key=('TEST',exp,k,100)
        rows={key:[100,bid,6,5,9,oi,iv,None,gamma,None,None]}
        when=dt.datetime(2026,11,17,16,tzinfo=dt.timezone.utc).timestamp()
        stats=enrichment._opt_fill(rows,{key:42},spot,when)
        interpolation=enrichment._opt_iv30([dict(date=exp,calls=list(rows.values()),puts=list(rows.values()))],spot,when)
        cases['chain'].append((stats,rows,interpolation))
    return cases

def clean(v):
    if isinstance(v, float):return round(v,8)
    if isinstance(v, (list, tuple)):return [clean(x) for x in v]
    if isinstance(v, dict):return sorted((str(k),clean(x)) for k,x in v.items())
    return v
def digest(v):
    return hashlib.sha256(json.dumps(clean(v),default=str).encode()).hexdigest()


class OptionRegression(unittest.TestCase):
    def test_reference_values(self):
        expected = {
            "pricing": (324, "cb5287661c9de33b6cad38d7223b4a4f2d4e517c76722d768d83876dddcb6530"),
            "clock": (2190, "196c628ddd98bc8d6e69edb35d285fd6d0c8d9d5a5c285717d0a7c7f9a7a73f8"),
            "contract": (8, "cb5abe130442f61d3a45a053117bf5014fd3f83f169b93c7d90a0bd5cb87d5ea"),
            "chain": (192, "2d21f5bd957a1e6e67bbfa59d2113b120d43ab08c770d3b4e493537856dea182"),
        }
        actual = samples()
        self.assertEqual(actual.keys(), expected.keys())
        for name, rows in actual.items():
            with self.subTest(group=name):
                self.assertEqual((len(rows), digest(rows)), expected[name])

    def test_intrinsic_value_and_iv_limits(self):
        self.assertEqual(pricing._bs_price("P", 95, 100, 0, .2), 5)
        self.assertIsNone(pricing._bs_iv("C", 100, 100, 1, 0))
        price = pricing._bs_price("C", 100, 105, .5, .33)
        self.assertEqual(pricing._bs_iv("C", 100, 105, .5, price), .33)
