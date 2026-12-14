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


class OptionsProvidersOccTests(unittest.TestCase):
    def test_occ(self):
        from unittest.mock import Mock, patch
        from options.providers import occ

        line = b"X\t\t2027\t1\t5\t101\t25\tCP\t1,200\t0\n"
        response = Mock(content=b"invalid\n" + line + b"Y" + line)
        with patch.object(occ.SESSION, "get", return_value=response), patch.dict(occ.OPT_SRC["occ"]):
            out = occ._opt_occ("X", ("X",))
            self.assertEqual(out, {("X", "2027-01-05", "C", 101.25): 1200,
                                   ("X", "2027-01-05", "P", 101.25): 0})
            with self.assertRaises(occ.OptSkip):
                occ._opt_occ("Z", ("Z",))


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


class OptionsSymbolsTests(unittest.TestCase):
    def test_symbols(self):
        from options.symbols import contract_roots
        self.assertEqual(contract_roots("^SPX"),("SPX",("SPX","SPXW")))
        self.assertEqual(contract_roots("BRK.B"),("BRKB",("BRKB",)))
        self.assertEqual(contract_roots("BRK-B"),("BRKB",("BRKB",)))


class OptionsSelectionTests(unittest.TestCase):
    def test_selection(self):
        from options import selection as m
        from unittest.mock import Mock,patch
        from requests import Timeout
        data={"chain":{"x":[1]}}
        calls={"alpaca":Mock(side_effect=Timeout("private")),"marketdata":Mock(return_value={"chain":{}}),"tradytics":Mock(return_value=data)}
        with patch.object(m,"_opt_order",return_value=list(calls)),patch.dict(m.OPT_FETCH,calls),patch.dict(m.OPT_SRC["alpaca"]),patch("builtins.print") as report:
            tried,base,used=m.choose_chain("X","X",("X",))
            self.assertEqual([x["state"] for x in tried],["fail","skip","ok"])
            self.assertIs(base,data)
            self.assertEqual(used,"tradytics")
            self.assertNotIn("private",repr(tried))
            self.assertNotIn("private",str(report.call_args))


class OptionsInterestTests(unittest.TestCase):
    def test_interest(self):
        from options import interest as m
        from unittest.mock import patch
        a=dict(chain={"k":[1,1,1,1,1,0]})
        tried=[]
        with patch.object(m,"_opt_occ",return_value={"k":5}) as occ,patch.dict(m.OPT_SRC["occ"]):
            self.assertIsNone(m.fetch_interest("X","X",("X",),a,tried))
            occ.assert_not_called()
            a["chain"]["k"][5]=None
            self.assertEqual(m.fetch_interest("X","X",("X",),a,tried),{"k":5})
            self.assertEqual(tried[-1]["state"],"ok")
            occ.side_effect=m.OptSkip("skip")
            self.assertIsNone(m.fetch_interest("X","X",("X",),None,tried))
            self.assertEqual(tried[-1]["state"],"skip")
            occ.side_effect=ValueError()
            self.assertIsNone(m.fetch_interest("X","X",("X",),a,tried))
            self.assertEqual(tried[-1]["state"],"fail")


class OptionsInterestOnlyTests(unittest.TestCase):
    def test_interest_only(self):
        from options import interest_only as m
        from unittest.mock import patch
        key=("X","2031-05-12","P",95)
        with patch.object(m.time,"time",return_value=100),patch.object(m,"_md_session",return_value=(None,300)):
            base,name,partial=m.with_interest_fallback(None,"",{key:17},[])
            self.assertEqual((name,base["chain"][key][5],base["next"]),("occ",17,300))
            self.assertIn("IV",partial)
            self.assertEqual(m.with_interest_fallback(base,"a",{},[]),(base,"a",[]))
            with self.assertRaisesRegex(RuntimeError,"OCC"):
                m.with_interest_fallback(None,"",{},[dict(src="OCC",why="skip")])


class OptionsExpirationRowsTests(unittest.TestCase):
    def test_expiration_rows(self):
        from options.expiration_rows import option_row
        row=[95,1.23456,2,0,None,4,0.123456,None,0.123456,None,1]
        self.assertEqual(option_row(row),[95,1.2346,2,0,0,4,0.1235,0,0.12346,0,1])
        self.assertIsNone(row[4])


class OptionsExpirationsTests(unittest.TestCase):
    def test_expirations(self):
        from options import expirations as m
        from unittest.mock import patch
        from datetime import date
        end=m._ny_ts(date(2025,1,17),m.NY_CLOSE)
        def row(k):
            return [k]+[0]*10
        chain={("X","2025-01-17","C",k):row(k) for k in (120,85)}
        chain[("X","2025-01-24","P",90)]=row(90)
        with patch.object(m.time,"time",return_value=end-1) as now:
            exp=m.active_expirations(chain,"occ")
            self.assertEqual([r[0] for r in exp[0]["calls"]],[85,120])
            now.return_value=end
            self.assertEqual(len(m.active_expirations(chain,"occ")),1)
            now.return_value=end+14*86400
            with self.assertRaisesRegex(RuntimeError,"OCC"):
                m.active_expirations(chain,"occ")


class OptionsSuccessTests(unittest.TestCase):
    def test_success(self):
        from options import success as m
        from unittest.mock import patch
        with patch.object(m.time,"time",return_value=100),patch.dict(m.OPT_SRC["marketdata"],pause=200,error="quota") as state:
            m.track_success("marketdata","X",{1:None})
            self.assertEqual((state["ok"],state["error"],state["last"]),(100,"quota","X 1계약"))
            state["pause"]=100
            m.track_success("marketdata","X",{})
            self.assertEqual(state["error"],"")


class OptionsProvidersOccRowsTests(unittest.TestCase):
    def test_occ_rows(self):
        from options.providers.occ_rows import open_interest
        data=b"wrong\nX\t\t2027\t1\t5\t101\t25\tCP\t1,200\t0\n"
        self.assertEqual(open_interest(data,("X",)),{("X","2027-01-05","C",101.25):1200,("X","2027-01-05","P",101.25):0})
        self.assertEqual(open_interest(data,("Y",)),{})


class OptionsInvalidExpiryTests(unittest.TestCase):
    def test_invalid_expiry(self):
        from options.contracts import _opt_parse_occ_symbol
        from options.expirations import active_expirations
        from options.providers.occ_rows import open_interest
        from options.providers.marketdata_rows import _md_parse
        from options.providers.tradytics_contracts import contract_key
        from unittest.mock import patch
        self.assertIsNone(_opt_parse_occ_symbol("X990230P00100000"))
        self.assertIsNone(_opt_parse_occ_symbol("X270229P00100000"))
        self.assertEqual(_opt_parse_occ_symbol("X280229P00100000")[1],"2028-02-29")
        self.assertIsNone(contract_key("X",{"expiry":"2099-13-01","type":"put","strike":100}))
        data=b"X\t\t2099\t2\t30\t100\t00\tCP\t2\t1\nX\t\t2099\t12\t18\t100\t00\tC\t3\t1\n"
        self.assertEqual(open_interest(data,("X",)),{("X","2099-12-18","C",100):3})
        body={"optionSymbol":["X990230P00100000","X991218C00100000"]}
        rows=_md_parse(body,("X",))["chain"]
        with patch("options.expirations.time.time",return_value=1700000000):
            item,=active_expirations(rows,"marketdata")
        self.assertEqual(item["date"],"2099-12-18")
        self.assertEqual(len(item["calls"]),1)
