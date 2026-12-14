import unittest


class OptionsValuesTests(unittest.TestCase):
    def test_values(self):
        from options.values import _f, _i, _opt_err
        import requests
        self.assertEqual(_i("12.8"), 12)
        self.assertEqual(_f(0), 0)
        for bad in (None, "", "nan", "inf"):
            self.assertIsNone(_f(bad))
        self.assertEqual(_opt_err(requests.Timeout("details")), "Timeout")


class OptionsCatalogTests(unittest.TestCase):
    def test_catalog(self):
        from options.catalog import OPT_ROOTS, OPT_FIELDS, OPT_KEYS
        self.assertEqual(OPT_ROOTS["SPX"], ("SPX", "SPXW"))
        self.assertEqual(OPT_FIELDS[5:8], ["oi", "iv", "delta"])
        self.assertEqual(set(OPT_KEYS.values()), {"marketdata", "alpaca", "tradytics"})


class OptionsQuotaTests(unittest.TestCase):
    def test_quota(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from options.quota import OPT_SRC, _md_budget
        with patch.dict(OPT_SRC["marketdata"], {"consumed": 4}):
            self.assertIsNone(_md_budget(SimpleNamespace(headers={})))
            headers = {"X-Api-Ratelimit-Consumed": "2", "X-Api-Ratelimit-Limit": "10"}
            self.assertEqual(_md_budget(SimpleNamespace(headers=headers)), 2)
            self.assertEqual(OPT_SRC["marketdata"]["consumed"], 6)
            self.assertEqual(OPT_SRC["marketdata"]["limit"], 10)


class OptionsProvidersSpotTests(unittest.TestCase):
    def test_spot(self):
        from unittest.mock import Mock, patch
        from options.providers import spot

        good = Mock(status_code=200)
        good.json.return_value = {"chart": {"result": [{"meta": {"regularMarketPrice": 88}}]}}
        with patch.object(spot.SESSION, "get", side_effect=[Mock(status_code=404), good]) as get:
            self.assertEqual(spot._opt_spot("SPX", "SPX"), 88)
            self.assertEqual(get.call_count, 2)
            self.assertTrue(get.call_args_list[0].args[0].endswith("%5ESPX"))


class OptionsFallbackTests(unittest.TestCase):
    def test_fallback(self):
        from unittest.mock import patch
        from options import fallback
        with patch.object(fallback, "settings", return_value={"options_order": ["alpaca", "none", "alpaca"]}):
            self.assertEqual(fallback._opt_order(), ["alpaca", "marketdata", "tradytics"])


class OptionsServiceTests(unittest.TestCase):
    def test_service(self):
        from unittest.mock import Mock, patch
        from options import service as svc, selection, interest

        key = ("X", "2099-12-18", "C", 100)
        chain = {key: [100, 1, 2, 1, 4, 0, .25, .4, 0, 0, 0]}
        result = dict(chain=chain, spot=101, when=1700000000, next=1700000300,
                      note="test", live=False, session=None)
        calls = {"marketdata": Mock(side_effect=selection.OptSkip("none")), "alpaca": Mock(return_value=result)}
        with patch.dict(selection.OPT_FETCH, calls), patch.object(interest, "_opt_occ") as occ, \
             patch.dict(selection.OPT_SRC["alpaca"]), patch.object(selection, "_opt_order", return_value=list(calls)):
            data = svc.load_stock_options("X")
            self.assertEqual([row["state"] for row in data["tried"]], ["skip", "ok"])
            self.assertEqual(data["expiries"][0]["calls"][0][5], 0)
            occ.assert_not_called()


class OptionsCacheTests(unittest.TestCase):
    def test_cache(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        from options.cache import _opt_ttl, STOCK_CACHE
        with patch.dict(STOCK_CACHE, {}, clear=True):
            self.assertEqual(_opt_ttl("X"), 60)
            item = SimpleNamespace(data={"next": 500}, ts=200)
            STOCK_CACHE[("옵션", "X")] = item
            self.assertEqual(_opt_ttl("X"), 300)
            item.data["next"] = 199
            self.assertEqual(_opt_ttl("X"), 60)


class OptionsRoutesTests(unittest.TestCase):
    def test_routes(self):
        from fastapi import HTTPException
        from options.routes import options_status, options_put_key, router
        self.assertEqual(len(router.routes), 3)
        with self.assertRaises(HTTPException):
            options_put_key({"name": "not-a-provider"})
        self.assertTrue(all(type(value) is bool for value in options_status()["keys"].values()))


class OptionRequestTests(unittest.TestCase):
    def test_same_symbol_reuses_option_data(self):
        from unittest.mock import patch
        from fastapi import HTTPException
        from options import routes
        sample = {"rows": [1]}
        with patch.dict(routes.STOCK_CACHE, {}, clear=True), \
                patch.object(routes, "load_stock_options", return_value=sample) as read, \
                patch.object(routes, "_opt_ttl", return_value=60):
            self.assertEqual(routes.get_stock_options(" brk/b "), sample)
            self.assertEqual(routes.get_stock_options("BRK-B"), sample)
            with self.assertRaises(HTTPException) as error:
                routes.get_stock_options("invalid symbol")
            self.assertEqual(error.exception.status_code, 400)
            read.assert_called_once_with("BRK-B")

    def test_option_failure_detail_is_bounded(self):
        from unittest.mock import Mock, patch
        from fastapi import HTTPException
        from options import routes
        cached = Mock()
        cached.get.return_value = None
        cached.stale.side_effect = [{"error": "delay " * 200}, None]
        with patch.dict(routes.STOCK_CACHE, {("옵션", "XYZ"): cached}, clear=True):
            with self.assertRaises(HTTPException) as failure:
                routes.get_stock_options("xyz")
            self.assertEqual(failure.exception.status_code, 502)
            self.assertEqual(len(failure.exception.detail), 600)
            self.assertIn("delay", failure.exception.detail)
            with self.assertRaises(HTTPException) as second:
                routes.get_stock_options("XYZ")
            self.assertNotIn("delay", second.exception.detail)
