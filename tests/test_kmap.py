import unittest


class KmapValuesTests(unittest.TestCase):
    def test_values(self):
        from kmap.values import _num, INDEXES
        self.assertEqual(INDEXES["k200"][:2], ("KOSPI", 200))
        self.assertEqual(INDEXES["q150"][:2], ("KOSDAQ", 150))
        self.assertEqual([_num(v) for v in [None, "bad", "12.5"]], [0, 0, 12.5])


class KmapClockTests(unittest.TestCase):
    def test_clock(self):
        from kmap import clock as c
        from datetime import datetime
        from unittest.mock import patch
        start = datetime(2026, 1, 5, tzinfo=c.KST).timestamp() * 1000
        self.assertEqual([c._ms_day(v) for v in [None, start - 1, start]], ["", "2026-01-04", "2026-01-05"])
        with patch.object(c, "datetime") as mock:
            for day, hour, expected in [(4, 10, False), (5, 7, False), (5, 8, True), (5, 19, True), (5, 20, False)]:
                mock.now.return_value = datetime(2026, 1, day, hour, tzinfo=c.KST)
                self.assertEqual(c._kr_open(), expected)
                self.assertEqual(c._today(), f"2026-01-{day:02d}")


class KmapFilesTests(unittest.TestCase):
    def test_files(self):
        from kmap.files import SECT_FILE, CONS_FILE
        from pathlib import Path
        import secret_vault
        self.assertNotEqual(SECT_FILE, CONS_FILE)
        self.assertEqual({Path(p).parent for p in (SECT_FILE, CONS_FILE)}, {Path(secret_vault.data_dir())})


class KmapTransportTests(unittest.TestCase):
    def test_transport(self):
        from kmap.transport import HTTP, NAVER_RT
        import requests
        self.assertIsInstance(HTTP, requests.Session)
        self.assertTrue(HTTP.headers["User-Agent"].startswith("Mozilla/"))
        self.assertTrue(NAVER_RT)


class KmapSectorSourceTests(unittest.TestCase):
    def test_sector_source(self):
        from kmap import sector_source as m
        from unittest.mock import patch
        with patch.dict(m.SECT), patch.object(m.toss, "get") as read:
            read.side_effect = [
                {"sectors": [{"sectorId": 1, "depth": 0, "name": "S"}]},
                {"stocks": [{"symbol": "A", "marketCapitalization": "4"}]},
                [{"symbol": "A"}, {"symbol": "B"}], [], [{"symbol": "B", "sharesOutstanding": 3}], [{"symbol": "B", "lastPrice": 5}],
            ]
            result = m.build_sectors()
            self.assertEqual(result["members"]["A"]["d0"], ["1"])
            self.assertEqual(result["sectors"]["1"]["cap"], 4)
            self.assertEqual(result["extra_caps"], {"B": 15})
