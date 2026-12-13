import unittest


class TradingDayTests(unittest.TestCase):
    def test_weekends_holidays_and_year_boundary(self):
        from datetime import date
        from options.trading_days import _easter, _us_open, _us_step

        self.assertEqual(_easter(2026), date(2026, 4, 5))
        self.assertFalse(_us_open(date(2026, 4, 3)))
        self.assertTrue(_us_open(date(2026, 4, 6)))
        self.assertEqual(_us_step(date(2026, 4, 6), -1), date(2026, 4, 2))
        self.assertEqual(_us_step(date(2026, 12, 31), 1), date(2027, 1, 4))


class NewYorkTests(unittest.TestCase):
    def test_dst_and_wall_time(self):
        from datetime import date, datetime, timezone
        from options.ny_time import _ny_now, _ny_ts

        for month, day, hour in [(3, 6, 21), (3, 9, 20), (10, 30, 20), (11, 2, 21)]:
            when = _ny_ts(date(2026, month, day), 16 * 3600)
            self.assertEqual(datetime.fromtimestamp(when, timezone.utc).hour, hour)
            self.assertEqual(_ny_now(when), datetime(2026, month, day, 16))


class SessionTests(unittest.TestCase):
    def test_provider_boundaries(self):
        from datetime import date
        from options.ny_time import _ny_ts
        from options.sessions import NY_OPEN, NY_CLOSE, _md_session, _live_session

        monday = date(2026, 12, 7)
        opening = _ny_ts(monday, NY_OPEN)
        self.assertFalse(_live_session(opening - 1)[1])
        self.assertTrue(_live_session(opening)[1])
        self.assertFalse(_live_session(_ny_ts(monday, NY_CLOSE))[1])
        self.assertEqual(_md_session(opening)[0], date(2026, 12, 3))
        self.assertEqual(_md_session(opening + 1)[0], date(2026, 12, 4))


class ContractTests(unittest.TestCase):
    def test_osi_variants(self):
        from options.contracts import _opt_parse_occ_symbol

        expected = ("SPXW", "2027-01-15", "P", 4500.125)
        self.assertEqual(_opt_parse_occ_symbol("O:SPXW  270115P04500125"), expected)
        self.assertIsNone(_opt_parse_occ_symbol("SPXW270115#04500125"))


class EnrichmentTests(unittest.TestCase):
    def test_preserve_observed_values(self):
        from options.enrichment import _opt_fill
        from options.iv30 import _opt_iv30

        key = ("X", "2026-12-18", "C", 100)
        row = [100, 1, 2, 1, 2, 0, .25, .4, 0, 0, 0]
        self.assertEqual(_opt_fill({key: row}, {key: 40}, 100, 0), {"oi": 0, "iv": 0, "greeks": 0})
        self.assertEqual(row[5:], [0, .25, .4, 0, 0, 0])
        self.assertIsNone(_opt_iv30([], 100, 0))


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


class OptionsProvidersMarketdataTests(unittest.TestCase):
    def test_marketdata(self):
        from unittest.mock import Mock, patch
        from options.providers import marketdata as md

        first = Mock(status_code=402)
        first.json.return_value = {"errmsg": "latest available is 2026-01-05"}
        second = Mock(status_code=203)
        second.json.return_value = {
            "s": "ok", "optionSymbol": ["TEST271217C00100000", "BAD"],
            "underlyingPrice": [99], "bid": [3], "updated": [42],
        }
        with patch.object(md.secret_vault, "get_secret", return_value=""), \
             patch.object(md.SESSION, "get", side_effect=[first, second]) as get, \
             patch.dict(md.OPT_SRC["marketdata"], {"pause": 0}), \
             patch.object(md.time, "time", return_value=1797000000):
            result = md._opt_marketdata("AAPL", ("TEST",))
            self.assertEqual(get.call_count, 2)
            self.assertEqual(get.call_args.kwargs["params"]["date"], "2026-01-05")
            self.assertEqual(result["spot"], 99)
            self.assertEqual(len(result["chain"]), 1)
            self.assertEqual(next(iter(result["chain"].values()))[:3], [100, 3, 0])


class OptionsProvidersAlpacaTests(unittest.TestCase):
    def test_alpaca(self):
        from unittest.mock import Mock, patch
        from options.providers import alpaca as ap, alpaca_client

        symbol = "X271217C00100000"
        pages = [
            {"next_page_token": "second"},
            {"snapshots": {symbol: {"latestQuote": {"bp": 2, "ap": 4}}}},
            {"option_contracts": [{"symbol": symbol, "open_interest": "8"}]},
            {"latestTrade": {"p": 102}},
        ]
        with patch.object(ap.secret_vault, "get_secret", return_value="mock"), \
             patch.object(ap, "_alpaca_get", side_effect=pages) as get:
            result = ap._opt_alpaca("X", ("X",))
            self.assertEqual(get.call_count, 4)
            self.assertEqual(get.call_args_list[1].args[1]["page_token"], "second")
            self.assertEqual(result["spot"], 102)
            self.assertEqual(next(iter(result["chain"].values()))[5], 8)
        with patch.object(alpaca_client.SESSION, "get", return_value=Mock(status_code=429)), \
             patch.object(ap.time, "time", return_value=120), patch.dict(ap.OPT_SRC["alpaca"]):
            with self.assertRaises(RuntimeError):
                ap._alpaca_get("unused", {}, {})
            self.assertEqual(ap.OPT_SRC["alpaca"]["pause"], 180)


class OptionsProvidersTradyticsTests(unittest.TestCase):
    def test_tradytics(self):
        from unittest.mock import patch
        from options.providers import tradytics as tr

        rows = [{"type": "put", "strike": 100, "expiry": "2027-12-17", "iv": 35}]
        with patch.object(tr.secret_vault, "get_secret", return_value="mock"), \
             patch.object(tr, "_trady_get", side_effect=[{"data": rows, "next_cursor": "next"},
                                                        RuntimeError("limit")]) as fetch:
            result = tr._opt_tradytics("X", ("X",))
            self.assertEqual(fetch.call_count, 2)
            self.assertEqual(fetch.call_args.args[0]["cursor"], "next")
            self.assertAlmostEqual(next(iter(result["chain"].values()))[6], .35)
            self.assertIn("limit", result["note"])
            with patch.dict(tr.OPT_SRC["tradytics"], {"day_left": 1}):
                with self.assertRaises(tr.OptSkip):
                    tr._opt_tradytics("X", ("X",))
                self.assertEqual(fetch.call_count, 2)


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


class OptionsMarketdataErrorsTests(unittest.TestCase):
    def test_marketdata_errors(self):
        from options.providers import marketdata as m
        from unittest.mock import patch, Mock
        from urllib.parse import quote
        sample="sample value/with?query"
        for status in (401,403,404,500):
            result=Mock(status_code=status,headers={})
            result.json.return_value={"errmsg":sample+" "+quote(sample,safe="")}
            with self.subTest(status=status),patch.object(m.secret_vault,"get_secret",return_value=sample),patch.object(m.SESSION,"get",return_value=result),patch.dict(m.OPT_SRC["marketdata"],pause=0,error=""):
                with self.assertRaises((RuntimeError,m.OptSkip)) as exc:
                    m._opt_marketdata("X",("X",))
                self.assertIn(str(status),str(exc.exception))
                self.assertNotIn("sample",str(exc.exception))
                self.assertNotIn("sample",str(m.OPT_SRC["marketdata"]))


class OptionsTradyticsErrorsTests(unittest.TestCase):
    def test_tradytics_errors(self):
        from options.providers import tradytics_client as m
        from unittest.mock import patch,Mock
        from urllib.parse import quote
        sample="sample value/with?query"
        for value in (None,"","oops","2025-02-30","2025-12-01T00:00:00Z extra",sample,quote(sample,safe="")):
            self.assertEqual(m._reset_label(value),"")
        for value in ("1735689600","1735689600000","2025-01-01","2025-01-01T00:00:00Z","2025-01-01 09:00:00.123+09:00"):
            self.assertEqual(m._reset_label(value),value)
        for status in (401,403):
            result=Mock(status_code=status,headers={"X-RateLimit-Remaining-Day":"7","X-RateLimit-Reset-Day":sample})
            result.json.return_value={"error":{"code":sample+" "+quote(sample,safe="")}}
            with self.subTest(status=status),patch.object(m.TRADY_SESSION,"get",return_value=result),patch.dict(m.TRADY,last=0),patch.dict(m.OPT_SRC["tradytics"],pause=0,error=""):
                with self.assertRaises(RuntimeError) as exc:
                    m._trady_get({})
                self.assertEqual(str(exc.exception),f"열쇠·권한 문제 (HTTP {status})")
                self.assertEqual(m.OPT_SRC["tradytics"]["day_left"],7)
                self.assertEqual(m.OPT_SRC["tradytics"]["day_reset"],"")
                self.assertNotIn("sample",str(m.OPT_SRC["tradytics"]))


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


class OptionsProvidersAlpacaClientTests(unittest.TestCase):
    def test_alpaca_client(self):
        from options.providers import alpaca_client as m
        from unittest.mock import patch,Mock
        with patch.dict(m.OPT_SRC["alpaca"],calls=0,pause=0) as state,patch.object(m.time,"time",return_value=100),patch.object(m.SESSION,"get") as get:
            for status in (401,403,404,422):
                get.return_value=Mock(status_code=status)
                with self.assertRaises(m.OptSkip if status in (404,422) else RuntimeError):
                    m._alpaca_get("test",{}, {})
            self.assertEqual(state["pause"],1900)
            get.return_value=Mock(status_code=200)
            get.return_value.json.return_value=[1]
            self.assertEqual(m._alpaca_get("test",{},{}),{})
            self.assertEqual(state["calls"],5)


class OptionsProvidersAlpacaSnapshotsTests(unittest.TestCase):
    def test_alpaca_snapshots(self):
        from options.providers.alpaca_snapshots import fetch_snapshots,OptSkip
        from unittest.mock import Mock
        fetch=Mock(side_effect=[dict(snapshots={"a":1},next_page_token="next"),dict(snapshots={"a":2,"b":5})])
        self.assertEqual(fetch_snapshots("X",{},fetch),{"a":2,"b":5})
        self.assertEqual(fetch.call_args.args[1]["page_token"],"next")
        with self.assertRaises(OptSkip):
            fetch_snapshots("X",{},Mock(return_value={}))


class OptionsProvidersAlpacaInterestTests(unittest.TestCase):
    def test_alpaca_interest(self):
        from options.providers import alpaca_interest as m
        from unittest.mock import Mock,patch
        from datetime import datetime
        fetch=Mock(side_effect=[{"option_contracts":[None,{"symbol":"X","open_interest":"0","open_interest_date":"2025-01-16"}],"next_page_token":"next"},{"option_contracts":[{"symbol":"Y"}]}])
        with patch.object(m,"_ny_now",return_value=datetime(2025,1,17)):
            data=m.fetch_contracts("X",{},fetch)
            self.assertEqual(data,{"X":(0,"2025-01-16"),"Y":(None,"")})
            params=fetch.call_args.args[1]
            self.assertEqual(params["expiration_date_gte"],"2025-01-17")
            self.assertEqual(params["page_token"],"next")


class OptionsProvidersAlpacaSpotTests(unittest.TestCase):
    def test_alpaca_spot(self):
        from options.providers.alpaca_spot import fetch_spot
        from unittest.mock import Mock,patch
        from requests import Timeout
        fetch=Mock(side_effect=[{"latestTrade":{"p":12},"dailyBar":{"c":11}},{"dailyBar":{"c":11}},Timeout("sample")])
        with patch("builtins.print") as log:
            self.assertEqual(fetch_spot("X",{},fetch),12)
            self.assertEqual(fetch_spot("X",{},fetch),11)
            self.assertIsNone(fetch_spot("X",{},fetch))
            self.assertNotIn("sample",repr(log.call_args))


class OptionsProvidersAlpacaChainTests(unittest.TestCase):
    def test_alpaca_chain(self):
        from options.providers.alpaca_chain import assemble_chain
        from datetime import date
        sym="X271217C00100000"
        snap={"dailyBar":{"t":"2025-01-17T10:00:00","v":41},"greeks":{"delta":0.5}}
        snaps={sym:snap,"Y271217C00100000":snap,"wrong":{}}
        chain,days=assemble_chain(snaps,("X",),{sym:(11,"2025-01-16")},date(2025,1,17))
        row,=chain.values()
        self.assertEqual((row[0],row[4],row[5],row[7]),(100,41,11,0.5))
        self.assertEqual(days,{"2025-01-16"})
        chain,_=assemble_chain(snaps,("X",),{},date(2025,1,18))
        row,=chain.values()
        self.assertEqual((row[4],row[5]),(0,None))


class OptionsProvidersMarketdataRowsTests(unittest.TestCase):
    def test_marketdata_rows(self):
        from options.providers.marketdata_rows import _md_parse
        body={"optionSymbol":["X271217C00100000","Y271217C00100000","X271217P00100000"],"bid":[1],"underlyingPrice":[100],"updated":[10,200,20],"openInterest":[0],"volume":1}
        out=_md_parse(body,("X",))
        a,b=out["chain"].values()
        self.assertEqual((out["when"],out["spot"]),(20,100))
        self.assertEqual((a[1],b[1],a[5],b[5]),(1,0,0,None))
        self.assertIsNone(a[4])
        self.assertEqual(_md_parse({},("X",))["chain"],{})


class OptionsProvidersMarketdataCostTests(unittest.TestCase):
    def test_marketdata_cost(self):
        from options.providers import marketdata_cost as m
        from unittest.mock import patch
        st=dict(pause=0,reset=200,error="")
        body={"optionSymbol":["test"]*4000}
        with patch.object(m.time,"time",return_value=100):
            m.check_cost(body,15,st,300)
            self.assertEqual(st["pause"],0)
            m.check_cost(body,16,st,300)
            self.assertEqual(st["pause"],200)
            self.assertIn("4000",st["error"])
            st["reset"]=75
            m.check_cost({},11,st,300)
            self.assertEqual(st["pause"],300)


class OptionsProvidersMarketdataDatesTests(unittest.TestCase):
    def test_marketdata_dates(self):
        from options.providers.marketdata_dates import retry_day
        from datetime import date
        session=date(2025,1,13)
        previous=date(2025,1,10)
        msg="latest available is 2025-01-10"
        self.assertEqual(retry_day(402,{},msg,session,set()),previous)
        self.assertIsNone(retry_day(402,{},msg,session,{previous}))
        self.assertEqual(retry_day(404,{"s":"no_data"},"Closed",session,set()),previous)
        self.assertIsNone(retry_day(200,{},"ok",session,set()))


class OptionsProvidersMarketdataErrorsTests(unittest.TestCase):
    def test_marketdata_errors(self):
        from options.providers import marketdata_errors as m
        from unittest.mock import patch
        st=dict(pause=0,reset=200)
        with patch.object(m.time,"time",return_value=100):
            with self.assertRaises(RuntimeError):
                m.raise_error(429,{},st,350)
            self.assertEqual(st["pause"],200)
            with self.assertRaisesRegex(RuntimeError,"401"):
                m.raise_error(401,{},st,350)
            self.assertEqual(st["pause"],1900)
            with self.assertRaises(m.OptSkip):
                m.raise_error(404,{},st,350)


class OptionsProvidersTradyticsClientTests(unittest.TestCase):
    def test_tradytics_client(self):
        from options.providers import tradytics_client as m
        from unittest.mock import patch
        from requests import Timeout
        with patch.dict(m.TRADY,last=100),patch.object(m.time,"time",return_value=105),patch.object(m.time,"sleep") as pause,patch.dict(m.OPT_SRC["tradytics"],calls=0),patch.object(m.TRADY_SESSION,"get",side_effect=Timeout("sample address")):
            with self.assertRaises(RuntimeError) as exc:
                m._trady_get({})
            self.assertEqual(str(exc.exception),"Timeout")
            self.assertEqual(m.OPT_SRC["tradytics"]["calls"],1)
            pause.assert_called_once_with(7.5)


class OptionsProvidersTradyticsLimitsTests(unittest.TestCase):
    def test_tradytics_limits(self):
        from options.providers import tradytics_limits as m
        from unittest.mock import patch
        st={"day_left":2,"pause":0}
        with patch.object(m.time,"time",return_value=86402):
            with self.assertRaisesRegex(RuntimeError,"분당"):
                m.check_limits(429,{},st)
            self.assertEqual(st["pause"],0)
            with self.assertRaisesRegex(RuntimeError,"00:00"):
                m.check_limits(429,{"error":{"code":"quota_exceeded"}},st)
            self.assertEqual(st["pause"],2*86400)
            with self.assertRaises(m.OptSkip):
                m.check_limits(404,{},st)
            self.assertIsNone(m.check_limits(200,{},st))


class OptionsProvidersTradyticsPagesTests(unittest.TestCase):
    def test_tradytics_pages(self):
        from options.providers.tradytics_pages import fetch_pages
        from unittest.mock import Mock
        fetch=Mock(side_effect=[{"data":{"rows":[{"a":1},None],"next_cursor":"two"}},{"data":[{"b":2}],"pagination":{"next_cursor":"three"},"meta":{"as_of":"2025-01-01"}},RuntimeError("limit")])
        self.assertEqual(fetch_pages("X","mock",fetch),([{"a":1},{"b":2}],"limit","2025-01-01"))
        self.assertEqual([c.args[0].get("cursor") for c in fetch.call_args_list],[None,"two","three"])
        with self.assertRaises(RuntimeError):
            fetch_pages("X","mock",Mock(side_effect=RuntimeError("limit")))


class OptionsProvidersTradyticsVolatilityTests(unittest.TestCase):
    def test_tradytics_volatility(self):
        from options.providers.tradytics_volatility import uses_percent
        self.assertFalse(uses_percent([]))
        self.assertFalse(uses_percent([{"iv":3},{"iv":0},{}]))
        self.assertTrue(uses_percent([{"iv":"35"},{"iv":0.2},{"iv":"20"}]))


class OptionsProvidersTradyticsContractsTests(unittest.TestCase):
    def test_tradytics_contracts(self):
        from options.providers.tradytics_contracts import contract_key
        r={"type":"put","strike":"101.25","expiry":"2027-02-19"}
        self.assertEqual(contract_key("X",r),("X","2027-02-19","P",101.25))
        self.assertEqual(contract_key("X",dict(r,contract="X271217C00100000")),("X","2027-12-17","C",100))
        self.assertIsNone(contract_key("X",{}))
        self.assertIsNone(contract_key("X",dict(r,type="wrong")))


class OptionsProvidersTradyticsChainTests(unittest.TestCase):
    def test_tradytics_chain(self):
        from options.providers.tradytics_chain import assemble_chain
        r={"contract":"X271217C00100000","iv":25,"underlying_price":"99","updated_at":"2025-01-11T12:01:00"}
        rows=[r,dict(r,contract="Y271217C00100000",updated_at="2025-01-13")]
        chain,spot,last=assemble_chain("X",("X",),rows,True)
        row,=chain.values()
        self.assertEqual((row[6],spot,last),(0.25,99,"2025-01-11"))
        self.assertEqual(assemble_chain("X",("X",),[],False),({},None,""))


class OptionsProvidersTradyticsSessionTests(unittest.TestCase):
    def test_tradytics_session(self):
        from options.providers import tradytics_session as m
        from unittest.mock import patch
        from datetime import date,datetime
        with patch.object(m,"_ny_now",return_value=datetime(2025,1,13)):
            self.assertEqual(m.session_date("2025-01-09","2025-01-10"),date(2025,1,9))
            self.assertEqual(m.session_date("","2025-01-10"),date(2025,1,10))
            self.assertEqual(m.session_date("",""),date(2025,1,10))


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


class OptionsMaturityTests(unittest.TestCase):
    def test_maturity(self):
        from options.maturity import years_remaining
        from datetime import datetime,timezone
        for month,hour in ((1,21),(7,20)):
            close=datetime(2025,month,17,hour,tzinfo=timezone.utc)
            key=close.date().isoformat()
            self.assertEqual(years_remaining(key,close.timestamp()),0)
            self.assertEqual(years_remaining(key,close.timestamp()-86400),1/365)
            self.assertLess(years_remaining(key,close.timestamp()+1),0)


class OptionsVarianceTests(unittest.TestCase):
    def test_variance(self):
        from options.variance import interpolate_iv30
        self.assertIsNone(interpolate_iv30([]))
        self.assertEqual(interpolate_iv30([(30/365,0.225)]),22.5)
        self.assertEqual(interpolate_iv30([(20/365,0.20),(40/365,0.40)]),34.64)
        self.assertEqual(interpolate_iv30([(50/365,0.40),(45/365,0.2)]),20)


class OptionsIv30Tests(unittest.TestCase):
    def test_iv30(self):
        from options.iv30 import _opt_iv30
        from datetime import datetime,timezone
        when=datetime(2025,1,1,21,tzinfo=timezone.utc).timestamp()
        def row(k,v):
            return [k,0,0,0,0,0,v]
        a={"date":"2025-01-31","calls":[row(99,0.1),row(102,0.35)],"puts":[row(98,0.15),row(102,0.25)]}
        self.assertEqual(_opt_iv30([a],99,when),30)
        self.assertIsNone(_opt_iv30([dict(a,date="2025-01-02")],99,when))
        self.assertIsNone(_opt_iv30([dict(a,puts=[])],99,when))


class OptionsGreeksTests(unittest.TestCase):
    def test_greeks(self):
        from options import greeks as m
        from unittest.mock import patch
        key=("X","2030-02-15","C",100)
        values=[100,1,3,0,0,None,None,0.3,None,0.7,0.8]
        count={"iv":0,"greeks":0}
        with patch.object(m,"_bs_iv",return_value=0.35) as iv,patch.object(m,"_bs_greeks",return_value=(0.5,0.1,0.4,0.2)):
            m.fill_greeks(key,values,101,0.1,count)
            iv.assert_called_once_with("C",101,100,0.1,2.0)
            self.assertEqual(values[6:],[0.35,0.3,0.1,0.7,0.8])
            self.assertEqual(count,{"iv":1,"greeks":1})
