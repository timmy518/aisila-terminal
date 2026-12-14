import unittest


class SeriesLabYahooTests(unittest.TestCase):
    def test_yahoo(self):
        from series_lab import yahoo as y
        from unittest.mock import patch
        q = {"open":[1,None,1],"high":[2,None,1],"low":[1,None,1],"close":[1,3,None],"volume":[10,None,1]}
        item = {"meta":{"currency":"USD"},"timestamp":[1,23,86400],"indicators":{"quote":[q]}}
        with patch.object(y.requests,"get") as call:
            call.return_value.json.return_value = {"chart":{"result":[item]}}
            r = y.src_yahoo("ABC")
            self.assertEqual((r["t"],r["v"],r["o"],r["vol"],r["unit"]), ([0],[3],[3],[0],"USD"))
            call.return_value.json.return_value = {"chart":{}}
            with self.assertRaises(LookupError):
                y.src_yahoo("ABC")


class SeriesLabFredTests(unittest.TestCase):
    def test_fred(self):
        from series_lab import fred as f
        from unittest.mock import patch
        with patch.object(f.requests,"get") as get:
            get.return_value.status_code=200
            get.return_value.text="DATE,X\n1970-01-01,1\n1970-01-02,.\n1970-01-03\nbad,3\n1970-01-04,5"
            out = f.src_fred("X")
            self.assertEqual((out["t"],out["v"]), ([0,3],[1,5]))
            get.return_value.status_code=404
            with self.assertRaises(LookupError):
                f.src_fred("X")


class SeriesLabDbnomicsTests(unittest.TestCase):
    def test_dbnomics(self):
        from series_lab import dbnomics as d
        from unittest.mock import patch
        doc = {"period":["1970Q1","1970Q2","1970Q3"],"value":[1,2,"NA"],"dimensions":{"UNIT_MEASURE":"pct"}}
        with patch.object(d.requests,"get") as get:
            get.return_value.status_code=200
            get.return_value.json.return_value={"series":{"docs":[doc]}}
            r = d.src_dbn("A/B/C")
            self.assertEqual((r["t"],r["v"],r["freq"],r["unit"]),([0,90],[1,2],"Q","pct"))


class SeriesLabWorldBankTests(unittest.TestCase):
    def test_world_bank(self):
        from series_lab import world_bank as w
        from unittest.mock import patch
        row = {"country":{"value":"A"},"indicator":{"value":"B"}}
        with patch.object(w.requests,"get") as get:
            get.return_value.status_code=200
            get.return_value.json.return_value=[{},[dict(row,date="1972",value=2),dict(row,date="1971",value=None),dict(row,date="1970",value=1)]]
            r = w.src_wb("AA/X")
            self.assertEqual((r["name"],r["t"],r["v"]), ("A · B",[0,730],[1,2]))


class SeriesLabFinancialsTests(unittest.TestCase):
    def test_financials(self):
        from series_lab import financials as f
        from unittest.mock import patch
        item = {"asOfDate":"1970-01-01","reportedValue":{"raw":15}}
        row = {"meta":{"currency":"USD"},"quarterlyTotalRevenue":[None,{},item]}
        with patch.object(f.requests,"get") as get:
            with self.assertRaises(LookupError):
                f.src_fin("A")
            get.assert_not_called()
            get.return_value.status_code=200
            get.return_value.json.return_value={"timeseries":{"result":[row]}}
            r = f.src_fin("A/quarterlyTotalRevenue")
            self.assertEqual((r["unit"],r["v"]),("USD",[15]))
            self.assertIn("분기",r["name"])


class SeriesLabProvidersTests(unittest.TestCase):
    def test_providers(self):
        from series_lab.providers import SOURCES
        self.assertEqual(list(SOURCES),["yahoo","fred","dbn","wb","fin"])
        self.assertEqual([t for _,t in SOURCES.values()],[1800,21600,43200,86400,21600])
        for name,(loader,_) in SOURCES.items():
            self.assertEqual(loader.__name__,"src_"+name)
