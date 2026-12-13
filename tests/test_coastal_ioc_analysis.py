import unittest


class CoastalIocResidualsTests(unittest.TestCase):
    def test_residuals(self):
        from coastal.ioc.residuals import residual
        self.assertIsNone(residual([1]*105))
        self.assertIsNone(residual([1]*105+[None]))
        values=residual([None]+[1]*106)
        self.assertEqual(len(values),15)
        self.assertTrue(all(abs(x)<1e-8 for x in values))


class CoastalIocBaselineTests(unittest.TestCase):
    def test_baseline(self):
        from coastal.ioc import baseline as m
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp,patch.object(m,"DIR",tmp),patch.object(m,"STATE",{"base":None}),patch.object(m.time,"sleep"), \
             patch.object(m,"utcday",return_value="2025-01-01"),patch.object(m,"series",return_value=([1],1000)) as fetch, \
             patch.object(m,"calibrate",side_effect=[2.1,3.2]):
            items=[{"code":"a"}]
            self.assertEqual(m.baseline(items)["p999"],{"a":2.1})
            items.append({"code":"b"})
            self.assertEqual(m.baseline(items)["p999"],{"a":2.1,"b":3.2})
            m.STATE["base"]=None
            self.assertEqual(m.baseline(items)["tried"],["a","b"])
            self.assertEqual(fetch.call_count,2)


class CoastalIocEmptyTests(unittest.TestCase):
    def test_ioc_empty(self):
        from coastal.ioc import baseline as m
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp,patch.object(m,"DIR",tmp),patch.object(m,"STATE",{"base":None}),patch.object(m,"series") as source:
            self.assertEqual(m.baseline([]).get("p999",{}),{})
            source.assert_not_called()


class CoastalIocStationTests(unittest.TestCase):
    def test_station(self):
        from coastal.ioc import station as m
        from unittest.mock import patch
        from secrets import token_hex
        marker=token_hex(16)
        sample=dict(code="sample",name="sample",country="local",en="sample",lon=127,lat=36)
        with patch.object(m,"series",side_effect=[([1],10),([1],10000),([1],10000),([1],10000),OSError(marker)]), \
             patch.object(m,"residual",side_effect=[None,None,[0,4,-4,4],[0,4,-4,4]]),patch.object(m.time,"time",return_value=10000), \
             patch.object(m.tsunami_gate,"basis",side_effect=["","sample"]),patch.object(m.tsunami_gate,"weather",return_value="weather"):
            rows=[m.station(sample,{"sample":2}) for _ in range(5)]
            self.assertEqual([r["state"] for r in rows],["late","gap","anom","over","nodata"])
            self.assertEqual(rows[3]["run"],3)
            self.assertEqual(rows[3]["wx"],"weather")
            self.assertFalse(marker in str(rows))


class CoastalIocRefreshTests(unittest.TestCase):
    def test_refresh(self):
        from coastal.ioc import refresh as m
        from coastal.ioc import baseline as b
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        state={"busy":True,"base_at":0,"base":None,"rows":{}}
        with TemporaryDirectory() as tmp,patch.object(b,"DIR",tmp),patch.object(b,"STATE",state),patch.object(m,"STATE",state), \
             patch.object(m,"stations",side_effect=[[],[{"code":"sample"}]]),patch.object(m.time,"sleep"), \
             patch.object(m,"station",return_value={"error":""}) as station:
            m.refresh()
            self.assertFalse(state["busy"])
            self.assertEqual(state["error"],"관측소 목록을 받지 못함")
            station.assert_not_called()
            with patch.object(m,"baseline",return_value={"p999":{}}):
                m.refresh()
            self.assertEqual(state["error"],"")
            self.assertEqual(state["rows"],{"sample":{"error":""}})


class CoastalIocSnapshotTests(unittest.TestCase):
    def test_snapshot(self):
        from coastal.ioc import snapshot as m
        from unittest.mock import patch
        state={"busy":False,"at":0,"rows":{"a":{"name":"sample"}},"error":""}
        with patch.object(m,"STATE",state),patch.object(m,"key",side_effect=["",True,True]), \
             patch.object(m.threading,"Thread") as worker,patch.object(m.time,"time",return_value=10000):
            self.assertTrue(m.state()["need"])
            worker.assert_not_called()
            self.assertEqual(m.state()["rows"],[{"name":"sample"}])
            self.assertTrue(m.state()["busy"])
            worker.return_value.start.assert_called_once()


class CoastalIocCandidatesTests(unittest.TestCase):
    def test_candidates(self):
        from coastal.ioc import candidates as m
        from unittest.mock import patch
        with patch.object(m,"state",return_value={"rows":[{"state":"over"}]}):
            self.assertFalse(m.suspect())
            self.assertEqual(m.suspect(True),[{"state":"over"}])


class CoastalIocLayerTests(unittest.TestCase):
    def test_layer(self):
        from coastal.ioc import layer as m
        from unittest.mock import patch
        sample=dict(name="sample",code="a",lon=127,lat=37,tide=20,peak=3,state="normal",res=-2.2,lim=5,run=0,ts=100,en="Sample",country="local")
        with patch.object(m,"state",side_effect=[{"need":True},{"rows":[sample],"error":""}]):
            self.assertEqual(m.layer({})["need"],"ioc_slsmf_key")
            data=m.LAYERS["ioc_tide"]({})
            row,=data["rows"]
            self.assertEqual(len(row),len(data["cols"]))
            self.assertEqual(row[2],"-2")
            self.assertEqual(row[4:7],["sample","local","Sample"])


class CoastalIocTideTests(unittest.TestCase):
    def test_ioc_tide(self):
        from coastal.ioc import residuals,snapshot,candidates,layer
        from coastal import policy
        import ioc_tide as m
        self.assertEqual((m.FACTOR,m.RUN_MIN),(policy.FACTOR,policy.RUN_MIN))
        self.assertIs(m.residual,residuals.residual)
        self.assertIs(m.suspect,candidates.suspect)
        self.assertIs(m.state,snapshot.state)
        self.assertIs(m.LAYERS,layer.LAYERS)
