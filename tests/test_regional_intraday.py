import unittest


class RegionalIntradaySymbolsTests(unittest.TestCase):
    def test_symbols(self):
        from regional.intraday.symbols import G_LIVE
        self.assertEqual(set(G_LIVE), {"jp", "cn", "eu"})
        self.assertEqual(len(G_LIVE["jp"]["sectors"]), 17)
        for spec in G_LIVE.values():
            self.assertTrue(any(r[3] == "fx" for r in spec["rows"]))
            self.assertTrue(all(len(row) == 5 for row in spec["rows"]))


class RegionalIntradayQuotesTests(unittest.TestCase):
    def test_quotes(self):
        from regional.intraday import quotes as q
        from markets.quotes import QUOTES
        from regional.memo import MEMO
        from unittest.mock import patch
        with patch.dict(MEMO, clear=True), patch.object(q, "g_quotes", return_value={}) as quote, \
             patch.object(QUOTES, "get", return_value={"JPY=X": {"price": 125, "prev": 100}}):
            data = q.live_now("jp")
            self.assertEqual(data["JPY=X"]["pct"], 25)
            self.assertIs(q.live_now("jp"), data)
            symbols = quote.call_args.args[0]
            self.assertEqual(len(symbols), len(set(symbols)))
            self.assertNotIn("JPY=X", symbols)


class RegionalIntradayMarketTests(unittest.TestCase):
    def test_market(self):
        from regional.intraday import market as m
        from unittest.mock import patch
        with patch.object(m, "in_session", return_value=True), patch.object(m.time, "time", return_value=1000):
            row = m.live_row("fx", {"at": 880, "price": 2}, 2, "fx")
            self.assertIn("지연 2분", row["name"])
            self.assertTrue(row["live"])
        with patch.object(m, "live_now", return_value={}), patch("builtins.print"):
            result = m.live_market("jp", {"px": {"^N225": [(1, 30000)]}})
            self.assertEqual(result["rows"][0]["value"], "30,000.00")


class RegionalIntradayPerformanceTests(unittest.TestCase):
    def test_performance(self):
        from regional.intraday import performance as p
        from unittest.mock import patch
        quotes = {("NI225", "INDEXNIKKEI"): {"pct": 2}, ("1618", "TYO"): {"pct": 3}}
        ctx = {"px": {k: [(i, 1) for i in range(25)] for k in ("^N225", "1617.T", "1618.T")}}
        with patch.object(p, "live_now", return_value=quotes):
            self.assertEqual(p.live_perf("jp", ctx)["rows"][0]["vals"][:2], [2, 0])
            rows = p.live_sectors("jp", ctx, [("1617.T", "a"), ("1618.T", "b")], "sub")["rows"]
            self.assertEqual([v["sym"] for v in rows], ["1618.T", "1617.T"])


class RegionalIntradayOverviewTests(unittest.TestCase):
    def test_overview(self):
        from regional.intraday import overview as o
        from unittest.mock import patch
        with patch.object(o, "live_market", return_value={"live": True}), patch.object(o, "live_perf", side_effect=RuntimeError), \
             patch.object(o, "live_sectors", return_value={}) as sectors, patch("builtins.print"):
            self.assertEqual(set(o.region_live("jp", {})["panels"]), {"market", "sectors"})
            self.assertEqual(set(o.region_live("eu", {})["panels"]), {"market"})
            self.assertEqual(sectors.call_count, 1)
