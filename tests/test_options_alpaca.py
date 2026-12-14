import unittest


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
