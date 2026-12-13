"""Offline baseline recorded from the original simulation endpoint using fixed quotes."""
import unittest
from cashflow.simulator import simulate
from itertools import product
from types import SimpleNamespace as Record
import hashlib
import json


def manual(kind, frequency, tax, health):
    return Record(asset_type=kind, name="연금" if kind == "other" and tax else "sample",
                  principal=126400, annual_rate=0.047, payment_frequency=frequency,
                  interest_type="compound" if health else "simple", apply_tax=tax, apply_health=health)


def cases():
    assets, stocks = [], []
    yield Record(manual_assets=[], stocks=[])
    for args in product(("deposit", "bond", "other"), (1, 2, 4, 12), (True, False), (True, False)):
        asset = manual(*args)
        assets.append(asset)
        yield Record(manual_assets=[asset], stocks=[])
    for market, tax, health in product(("KR", "US"), (True, False), (True, False)):
        stock = Record(ticker="test", shares=2.5, market=market, apply_tax=tax, apply_health=health)
        stocks.append(stock)
        yield Record(manual_assets=[], stocks=[stock])
    yield Record(manual_assets=assets, stocks=stocks)


def get_stock_data_us(ticker):
    return 37.27, 2.31


def get_stock_data_kr(ticker):
    return 25400, 1040


def get_usd_krw_rate():
    return 1321.2


def fingerprint(results):
    values = json.dumps(results, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(values.encode()).hexdigest()


class CashflowRegressionTests(unittest.TestCase):
    def test_preserve_all_report_fields(self):
        reports = [simulate(p, get_usd_krw_rate(), get_stock_data_us, get_stock_data_kr) for p in cases()]
        self.assertEqual(len(reports), 58)
        self.assertEqual(fingerprint(reports), "3629e8c25e75a22da7b176c02f2c4cc2e4fa9431b6713930bbbbe8a96dd34a96")
