import unittest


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
