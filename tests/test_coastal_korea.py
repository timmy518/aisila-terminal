import unittest


class CoastalKoreaStationsTests(unittest.TestCase):
    def test_stations(self):
        from coastal.korea.stations import STATIONS,SHOW_ONLY
        self.assertEqual(len(STATIONS),18)
        self.assertEqual(len(SHOW_ONLY),2)
        self.assertTrue(SHOW_ONLY.issubset(STATIONS))
        for name,lon,lat in STATIONS.values():
            self.assertTrue(name)
            self.assertTrue(120<lon<135 and 30<lat<40)


class CoastalKoreaClockTests(unittest.TestCase):
    def test_clock(self):
        from coastal.korea import clock as m
        from datetime import datetime
        from unittest.mock import patch
        with patch.object(m,"datetime") as clock:
            clock.now.return_value=datetime(2025,1,1,0,30,tzinfo=m.KST)
            self.assertEqual(m.kday(1),"20241231")
            self.assertEqual(m.kday(),"20250101")
            clock.now.assert_called_with(m.KST)


class CoastalKoreaStateTests(unittest.TestCase):
    def test_state(self):
        from coastal.korea.state import LOCK,STATE
        with LOCK:
            self.assertTrue({"rows","base","base_at","busy","at","error"}.issubset(STATE))


class CoastalKoreaProviderTests(unittest.TestCase):
    def test_provider(self):
        from coastal.korea import provider as m
        from secrets import token_hex
        from unittest.mock import patch
        value=token_hex(16)
        sample=[{"obsrvnDt":"b","bscTdlvHgt":"3.5"},{"obsrvnDt":"a","bscTdlvHgt":0},{"obsrvnDt":"c","bscTdlvHgt":None}]
        with patch.object(m,"HTTP") as client,patch.object(m,"key",side_effect=["",value,value]):
            with self.assertRaises(m.TideError):
                m.fetch("sample","20250101")
            client.get.assert_not_called()
            response=client.get.return_value
            response.status_code=200
            response.json.side_effect=[{"body":{"items":{"item":sample}}},{"header":{"resultCode":"1","resultMsg":value}}]
            self.assertEqual(m.fetch("sample","20250101"),[("a",0),("b",3.5)])
            with self.assertRaises(m.TideError) as err:
                m.fetch("sample","20250101")
            self.assertFalse(value in str(err.exception))


class CoastalKoreaRecentTests(unittest.TestCase):
    def test_recent(self):
        from coastal.korea import recent as m
        from unittest.mock import patch
        with patch.object(m,"kday",side_effect=lambda back=0:1-back),patch.object(m,"fetch",side_effect=[[2],[1],[3]*110]) as fetch:
            self.assertEqual(m.series("sample"),[1,2])
            self.assertEqual(m.series("sample"),[3]*110)
            self.assertEqual([c.args[1] for c in fetch.call_args_list],[1,0,1])


class CoastalKoreaHistoryTests(unittest.TestCase):
    def test_history(self):
        from coastal.korea import history as m
        from unittest.mock import patch
        with patch.object(m,"kday",side_effect=lambda back:back),patch.object(m.time,"sleep"), \
             patch.object(m,"fetch",side_effect=[[("b",2),("a",1)],[("b",3),("c",4)]]) as fetch:
            self.assertEqual(m.baseline_series("sample"),[1,3,4])
            self.assertEqual([c.args[1] for c in fetch.call_args_list],[2,1])


class CoastalKoreaBaselineTests(unittest.TestCase):
    def test_baseline(self):
        from coastal.korea import baseline as m
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from unittest.mock import patch
        with TemporaryDirectory() as tmp,patch.object(m,"BASE_FILE",str(Path(tmp)/"test.json")),patch.object(m,"STATE",{"base":None}), \
             patch.object(m,"STATIONS",{"sample":()}),patch.object(m,"kday",return_value="20250101"),patch.object(m,"calibrate",return_value=1.5), \
             patch.object(m,"baseline_series",return_value=[1]) as source:
            self.assertEqual(m.baseline()["p999"],{"sample":1.5})
            self.assertEqual(m.baseline()["day"],"20250101")
            m.STATE["base"]=None
            self.assertEqual(m.baseline()["p999"]["sample"],1.5)
            source.assert_called_once()


class CoastalKoreaStationTests(unittest.TestCase):
    def test_station(self):
        from coastal.korea import station as m
        from unittest.mock import patch
        from secrets import token_hex
        marker=token_hex(16)
        with patch.object(m,"series",return_value=[("2025-01-01 12:00",25)]) as source,patch.object(m,"residual",return_value=[0,4,-4,4]), \
             patch.object(m.tsunami_gate,"basis",side_effect=["","sample"]) as evidence,patch.object(m.tsunami_gate,"weather",return_value="weather"):
            lookup=lambda code:m.station(code,"example",128,36,{code:2})
            self.assertEqual(lookup("sample")["state"],"anom")
            active=lookup("sample")
            self.assertEqual((active["state"],active["run"],active["wx"]),("over",3,"weather"))
            self.assertEqual(lookup(next(iter(m.SHOW_ONLY)))["state"],"show")
            self.assertEqual(evidence.call_count,2)
            source.side_effect=ValueError(marker)
            row=lookup("sample")
            self.assertFalse(marker in str(row))
            self.assertEqual(row["state"],"nodata")


class CoastalKoreaRefreshTests(unittest.TestCase):
    def test_refresh(self):
        from coastal.korea import refresh as m
        from unittest.mock import patch
        state={"at":0,"base":None,"base_at":0,"busy":True}
        with patch.object(m,"STATE",state),patch.object(m,"STATIONS",{"a":("a",128,37),"b":("b",128,36)}), \
             patch.object(m,"baseline",return_value={"p999":{"a":1}}),patch.object(m.time,"sleep"), \
             patch.object(m,"station",side_effect=[{"error":"unavailable"},{"error":""},{"error":"a"},{"error":"b"}]):
            m.refresh()
            self.assertFalse(state["busy"])
            self.assertEqual(state["error"],"")
            self.assertEqual(set(state["rows"]),{"a","b"})
            m.refresh()
            self.assertEqual(state["error"],"b")


class CoastalKoreaSnapshotTests(unittest.TestCase):
    def test_snapshot(self):
        from coastal.korea import snapshot as m
        from unittest.mock import patch
        state={"at":0,"busy":False,"rows":{"a":{"name":"sample"}},"error":""}
        with patch.object(m,"STATE",state),patch.object(m.threading,"Thread") as worker,patch.object(m.time,"time",return_value=1000):
            self.assertEqual(m.state()["rows"],[{"name":"sample"}])
            self.assertTrue(m.state()["busy"])
            worker.return_value.start.assert_called_once()


class CoastalKoreaSelectionTests(unittest.TestCase):
    def test_selection(self):
        from coastal.korea import selection as m
        from unittest.mock import patch
        with patch.object(m,"state",return_value={"rows":[{"state":"anom"}]}):
            self.assertEqual(m.suspect(),[])
            self.assertEqual(m.suspect(True),[{"state":"anom"}])


class CoastalKoreaLayerTests(unittest.TestCase):
    def test_layer(self):
        from coastal.korea import layer as m
        from unittest.mock import patch
        sample=dict(name="sample",code="a",lon=127,lat=37,tide=20,state="normal",res=2.2,lim=5,run=0,ts=100)
        with patch.object(m,"state",side_effect=[{"rows":[],"error":""},{"rows":[sample],"error":""}]):
            self.assertIn("note",m.layer({}))
            data=m.LAYERS["kr_tide"]({})
            row,=data["rows"]
            self.assertEqual(len(row),len(data["cols"]))
            self.assertEqual(row[2],"+2")
            self.assertEqual(row[-1],"평소")


class CoastalKrTideTests(unittest.TestCase):
    def test_kr_tide(self):
        from coastal import smoothing,residuals
        from coastal.korea import snapshot,selection,layer
        import kr_tide as m
        self.assertIs(m.med3,smoothing.med3)
        self.assertIs(m.residual,residuals.residual)
        self.assertIs(m.suspect,selection.suspect)
        self.assertIs(m.state,snapshot.state)
        self.assertIs(m.LAYERS,layer.LAYERS)
