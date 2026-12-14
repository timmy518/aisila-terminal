import unittest


class SeriesLabPathsTests(unittest.TestCase):
    def test_paths(self):
        from app_paths import BASE
        from pathlib import Path
        self.assertTrue((Path(BASE)/"lab_catalog.json").is_file())
        self.assertTrue((Path(BASE)/"main.py").is_file())


class SeriesLabPeriodTests(unittest.TestCase):
    def test_period(self):
        from series_lab.period import day_of
        for label, expected in [("1970",0),("1970-02",31),("1970-Q2",90),("1970S2",181),("1970-H2",181),("1970W01",-3)]:
            self.assertEqual(day_of(label),expected)
        for label in ("1970-02-30","1970-Q5","bad"):
            with self.assertRaises(ValueError):
                day_of(label)


class SeriesLabObservationsTests(unittest.TestCase):
    def test_observations(self):
        from series_lab.observations import series
        r = series("a","",[7,0,14],[2,1,3],extra={"x":[20,10,30]})
        self.assertEqual((r["t"],r["v"],r["x"],r["freq"]),([0,7,14],[1,2,3],[10,20,30],"W"))
        self.assertEqual([series("k","n",[0,n],[1,2])["freq"] for n in (4,5,9,10,35,36,100,101)], list("DWWMMQQA"))


class SeriesLabRequestTests(unittest.TestCase):
    def test_request(self):
        from series_lab.request import RE_KEY, BROWSER
        self.assertIn("User-Agent",BROWSER)
        for key in ("yahoo:^IXIC","dbn:A/B/C","wb:KR/A.B","yahoo:ABC-A"):
            self.assertIsNotNone(RE_KEY.fullmatch(key))
        self.assertIsNone(RE_KEY.fullmatch("a:b"))
        self.assertIsNone(RE_KEY.fullmatch("fred:"+"x"*121))


class SeriesLabCatalogTests(unittest.TestCase):
    def test_catalog(self):
        from series_lab.catalog import catalog
        one = catalog()
        other = catalog()
        self.assertIsNot(one,other)
        self.assertTrue(one["groups"])
        self.assertEqual(one,other)
        self.assertTrue(all("key" in i and "name" in i for g in one["groups"] for i in g["items"]))


class SeriesLabCacheTests(unittest.TestCase):
    def test_cache(self):
        from series_lab import cache as c
        from unittest.mock import patch, Mock
        from fastapi import HTTPException
        load = Mock(side_effect=[{"v":[2]},OSError(),LookupError("not found"),OSError()])
        with patch.dict(c.SOURCES,xx=(load,5)), patch.dict(c.CACHE,clear=True), patch.object(c.time,"time",return_value=100) as now:
            r = c.load_series("xx:A")
            self.assertIs(c.load_series("xx:A"),r)
            load.assert_called_once_with("A")
            now.return_value = 106
            self.assertIs(c.load_series("xx:A"),r)
            for name,status in (("xx:A",404),("xx:B",502),("bad",400)):
                with self.assertRaises(HTTPException) as err:
                    c.load_series(name)
                self.assertEqual(err.exception.status_code,status)


class SeriesLabConcurrentTests(unittest.TestCase):
    def test_concurrent(self):
        from series_lab import cache as c
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from unittest.mock import patch
        import gc
        gate = Barrier(2)
        calls = []
        def load(name):
            calls.append(name)
            if name in ("A","B"):
                gate.wait(timeout=5)
            return {"name":name}
        with patch.dict(c.SOURCES,xx=(load,60)), patch.dict(c.CACHE,clear=True):
            with ThreadPoolExecutor(max_workers=4) as pool:
                data = list(pool.map(c.load_series, ["xx:A","xx:B","xx:A","xx:B"]))
                list(pool.map(c.load_series, ["xx:"+str(n) for n in range(130)]))
            self.assertIs(data[0], data[2])
            self.assertIs(data[1], data[3])
            self.assertEqual(len(calls),132)
            self.assertEqual(len(c.CACHE),120)
            gc.collect()
            self.assertEqual(len(c.LOCKS),0)


class SeriesLabSymbolSearchTests(unittest.TestCase):
    def test_symbol_search(self):
        from series_lab import symbol_search as s
        from unittest.mock import patch
        with patch.object(s.requests,"get") as get:
            get.return_value.json.return_value = {"quotes":[{},{"symbol":"ABC","shortname":"X","exchDisp":"Y"}]}
            self.assertEqual(s.symbol_rows("ABC"),[{"key":"yahoo:ABC","name":"X","note":"Y"}])
            get.side_effect=OSError()
            self.assertEqual(s.symbol_rows("ABC"),[])


class SeriesLabDatasetSearchTests(unittest.TestCase):
    def test_dataset_search(self):
        from series_lab import dataset_search as s
        from unittest.mock import patch
        with patch.object(s.requests,"get") as get:
            get.return_value.json.return_value = {"results":{"docs":[{"provider_code":"P","code":"X","nb_series":23}]}}
            row, = s.dataset_rows("abc")
            self.assertEqual(row["dataset"],"P/X")
            self.assertIn("23",row["note"])
            get.side_effect=OSError()
            self.assertEqual(s.dataset_rows("abc"),[])


class SeriesLabObservationsApiTests(unittest.TestCase):
    def test_observations_api(self):
        from series_lab import observations_api as a
        from unittest.mock import patch
        source = {"key":"x","name":"n","unit":"USD"}
        cat = {"groups":[{"items":[{"key":"x","name":"X"}]}]}
        with patch.object(a,"catalog",return_value=cat),patch.object(a,"load_series",return_value=source) as load:
            self.assertEqual(a.get_series(" x "),dict(source,name="X"))
            load.assert_called_once_with("x")
            self.assertEqual(source["name"],"n")


class SeriesLabCatalogApiTests(unittest.TestCase):
    def test_catalog_api(self):
        from series_lab.catalog_api import get_catalog
        r = get_catalog()
        self.assertTrue(r["groups"])
        self.assertEqual(r["sources"],["yahoo","fred","dbn","wb","fin"])


class SeriesLabSearchApiTests(unittest.TestCase):
    def test_search_api(self):
        from series_lab import search_api as s
        from unittest.mock import patch
        with patch.object(s,"symbol_rows",return_value=[1]) as syms, patch.object(s,"dataset_rows",return_value=[2]) as datasets:
            self.assertEqual(s.search(" a "), {"rows":[]})
            self.assertEqual(s.search("  "+"a"*80), {"rows":[1,2]})
            syms.assert_called_once_with("a"*60)
            datasets.assert_called_once_with("a"*60)


class SeriesLabDatasetApiTests(unittest.TestCase):
    def test_dataset_api(self):
        from series_lab import dataset_api as d
        from fastapi import HTTPException
        from unittest.mock import patch
        with patch.object(d.requests,"get") as call:
            with self.assertRaises(HTTPException):
                d.dataset("x/y/z")
            call.assert_not_called()
            call.return_value.status_code=200
            call.return_value.json.return_value={"series":{"docs":[{"series_code":"A","@frequency":"M"}]}}
            self.assertEqual(d.dataset("X/Y","x"*80), {"rows":[{"key":"dbn:X/Y/A","name":"A","note":"M"}]})
            self.assertEqual(call.call_args.kwargs["params"]["q"], "x"*60)


class SeriesLabFilesTests(unittest.TestCase):
    def test_files(self):
        from series_lab.files import lab_file
        from fastapi import HTTPException
        self.assertTrue(lab_file("lab.css").headers["content-type"].startswith("text/css"))
        with self.assertRaises(HTTPException) as err:
            lab_file("atlas.js")
        self.assertEqual(err.exception.status_code,404)


class SeriesLabMountTests(unittest.TestCase):
    def test_mount(self):
        from lab import router
        self.assertEqual([r.path for r in router.routes],["/lab/"+p for p in ("series","catalog","search","dataset","file/{name}")])
