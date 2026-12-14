import unittest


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
