import unittest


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
