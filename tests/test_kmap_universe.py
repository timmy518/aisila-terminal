import unittest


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


class KmapSectorCacheTests(unittest.TestCase):
    def test_sector_cache(self):
        from kmap import sector_cache as m
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as tmp, patch.dict(m.SECT, data=None, tried=0, error=None, busy=False), \
             patch.object(m, "DATA_DIR", tmp), patch.object(m, "SECT_FILE", str(Path(tmp, "sample.json"))), \
             patch.object(m, "build_sectors", return_value={"ts": 1000}), patch.object(m.time, "time", return_value=1500) as now, \
             patch.object(m.threading, "Thread") as thread:
            m._refresh_sectors()
            self.assertFalse(Path(m.SECT_FILE + ".tmp").exists())
            m.SECT["data"] = None
            m.ensure_sectors()
            thread.assert_not_called()
            self.assertEqual(m.SECT["data"], {"ts": 1000})
            now.return_value += m.SECT_TTL
            m.ensure_sectors()
            m.ensure_sectors()
            thread.return_value.start.assert_called_once()


class KmapConstituentsTests(unittest.TestCase):
    def test_constituents(self):
        from kmap import constituents as c
        from unittest.mock import patch
        import main
        with patch.object(c.HTTP, "get") as send:
            sample = {"pdf": {"gijunYMD": "2026.01.02", "list": [{"itmNo": f"{n:06d}"} for n in range(200)] + [{"itmNo": "CASH"}]}}
            send.return_value.json.return_value = sample
            value = c.fetch_cons("k200")
            if len(main.app.routes) == 86:
                self.assertEqual((value["date"], len(value["codes"])), ("2026-01-02", 200))
                sample["pdf"]["list"] = []
                with self.assertRaises(ValueError):
                    c.fetch_cons("k200")
            else:
                self.assertIsNone(value)
                send.assert_not_called()


class KmapMembershipCacheTests(unittest.TestCase):
    def test_membership_cache(self):
        from kmap import membership_cache as m
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from pathlib import Path
        import main
        enabled = len(main.app.routes) == 86
        with TemporaryDirectory() as tmp, patch.object(m, "DATA_DIR", tmp), patch.object(m, "CONS_FILE", str(Path(tmp, "sample.json"))), \
             patch.dict(m.CONS, data=None, busy=set(), tried={}, error={}), patch.object(m.threading, "Thread") as thread, \
             patch.object(m, "fetch_cons", return_value={"codes": {"000001": "A"}}) as read:
            m.ensure_cons("k200")
            if enabled:
                thread.return_value.join.assert_called_once_with(5)
            else:
                thread.assert_not_called()
            m._refresh_cons("k200")
            self.assertEqual(Path(m.CONS_FILE).exists(), enabled)
            self.assertEqual(m.cons_of("k200"), read.return_value if enabled else None)


class KmapSelectionTests(unittest.TestCase):
    def test_selection(self):
        from kmap import selection as s
        from unittest.mock import patch
        import main
        data = {"sectors": {"x": dict(name="S", cap=15)}, "universe": {"KOSPI": {"A":"A","B":"B","D":"D"}, "KOSDAQ": {"C":"C"}},
                "members": {"A": dict(cap=5, d0=["x"], d1=[])}, "extra_caps": {"B":10,"C":20}}
        with patch.dict(s.SECT, data=data), patch.dict(s.CONS, error={}, busy=set()):
            self.assertEqual([v["sym"] for v in s.pick("k200")], ["B", "A"])
            actual = {"codes": {"A":"A","C":"C"}}
            row, = s.pick("k200", actual)
            self.assertEqual((row["sym"], row["sector"]), ("A", "S"))
            self.assertEqual(s._basis("k200", actual, [row])["listed"], 2)
            self.assertEqual("게시본" in s._basis("k200", None, [])["why"], len(main.app.routes) == 81)


class KmapSectorsTests(unittest.TestCase):
    def test_sectors(self):
        from kmap import sectors as s
        from unittest.mock import patch
        data = dict(members={"A":{"d1":[1,2]}}, universe={"K":["A"]}, sectors={k:dict(name=k,depth=0,n=2,cap=i) for i,k in enumerate("ab")})
        with patch.object(s, "ensure_sectors"), patch.dict(s.SECT, data=data):
            out = s.get_kmap_sectors()
            self.assertEqual(out["d1_per_stock"], {"2":1})
            self.assertEqual(out["top_depth0"][0], ["b",2,1])
            self.assertEqual(out["sectors"], {"depth0":2,"depth1":0,"depth2":0})


class KmapMembersTests(unittest.TestCase):
    def test_members(self):
        from kmap import members as m
        from unittest.mock import patch
        items=[{"sectorId":5,"depth":0},{"sectorId":7,"depth":1}]
        progress={}
        with patch.object(m.toss,"get",side_effect=[{"stocks":[{"symbol":"A"},{"symbol":"B","marketCapitalization":"4"}]},{"stocks":[{"symbol":"A","marketCapitalization":"7"},{}]}]):
            members, sizes=m.sector_members(items,progress)
            self.assertEqual(members["A"],{"name":"A","cap":7,"d0":["5"],"d1":["7"]})
            self.assertEqual(sizes,{"5":[2,4],"7":[2,7]})
            self.assertIn("2/2",progress["progress"])


class KmapUniverseTests(unittest.TestCase):
    def test_universe(self):
        from kmap import universe as m
        from unittest.mock import patch
        with patch.object(m.toss,"get",side_effect=[[{"symbol":"A"},{}],[{"symbol":"C","name":"CC"}]]) as request:
            self.assertEqual(m.common_stocks({}),{"KOSPI":{"A":"A"},"KOSDAQ":{"C":"CC"}})
            self.assertEqual([c.args[1] for c in request.call_args_list],[{"market":v,"securityType":"STOCK","commonShare":"true"} for v in ("KOSPI","KOSDAQ")])


class KmapUnclassifiedTests(unittest.TestCase):
    def test_unclassified(self):
        from kmap import unclassified as m
        from unittest.mock import patch
        universe={"KOSPI":dict.fromkeys(str(i) for i in range(202))}
        with patch.object(m.toss,"get",side_effect=[[{"symbol":"1","sharesOutstanding":"4"},{"symbol":"2","sharesOutstanding":3}],[{"symbol":"1","lastPrice":10},{"symbol":"3","lastPrice":15}],[],[]]) as request:
            self.assertEqual(m.outside_caps(universe,{"0":{}},{}),{"1":40})
            self.assertEqual([len(c.args[1]["symbols"].split(",")) for c in request.call_args_list],[200,200,1,1])
            self.assertEqual(request.call_args.args[1]["symbols"],"201")
