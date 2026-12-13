import unittest


class CoastalJapanLatestTests(unittest.TestCase):
    def test_latest(self):
        from coastal.japan.latest import latest
        first=dict(eid="a",json="a_VTSE41_1.json",rdt="2025-01-01T01:00:00Z")
        later=dict(first,rdt="2025-01-01T02:00:00Z",ift="取消")
        other=dict(first,json="a_VTSE51_1.json")
        self.assertEqual(latest([later,first,{},other]),{("a","VTSE41"):later,("a","VTSE51"):other})
        self.assertEqual(latest(None),{})


class CoastalJapanActiveTests(unittest.TestCase):
    def test_active(self):
        from coastal.japan.active import active_areas
        area={"Area":{"Name":"sample","Code":"110"},"Category":{"Kind":{"Code":"51"}},"MaxHeight":{"TsunamiHeight":3}}
        body={"Tsunami":{"Forecast":{"Item":[{},area]}}}
        item,=active_areas(body,"e1")
        self.assertEqual((item["code"],item["lvl"],item["height"],item["eid"]),("110",3,"3m","e1"))
        self.assertEqual(active_areas({},"e1"),[])


class CoastalJapanEventsTests(unittest.TestCase):
    def test_events(self):
        from coastal.japan.events import add_event
        st={"events":[]}
        body={"Earthquake":{"Hypocenter":{"Area":{"Name":"sample"}},"Magnitude":{"value":"7.2"}}}
        add_event(st,{"Head":{"Title":"event"}},{"anm":"other"},body,[{"lvl":2},{"lvl":4}],"e1",500,700)
        event,=st["events"]
        self.assertEqual((event["anm"],event["mag"],event["title"],event["top"]),("sample","7.2","event",4))


class CoastalJapanSupplementsTests(unittest.TestCase):
    def test_supplements(self):
        from coastal.japan import supplements as m
        from unittest.mock import patch
        st={"obs":[],"offshore":[],"estimate":[]}
        last={("a","VTSE51"):{"ift":"取消"},("a","VTSE52"):{"json":"example"},("b","VTSE51"):{"json":"other"}}
        with patch.object(m,"detail",return_value={}) as detail,patch.object(m,"observed",return_value=[1]),patch.object(m,"estimated",return_value=[2]):
            m.add_observations(st,last,"a")
            self.assertEqual(st,{"obs":[],"offshore":[1],"estimate":[2]})
            self.assertTrue(all(c.args==("example",) for c in detail.call_args_list))


class CoastalJapanExtentTests(unittest.TestCase):
    def test_extent(self):
        from coastal.japan import extent as m
        from unittest.mock import patch
        geometry={"110":{"bbox":[130,30,131,31],"label":[130.5,30.5]},"999":{"bbox":[140,39,141,40]}}
        areas={"110":{"lvl":3,"kcode":"51","code":"110"},"999":{"lvl":1,"kcode":"71","code":"999"}}
        st={"obs":[{"h":1},{"h":3}],"offshore":[]}
        with patch.object(m,"areas",return_value=geometry):
            m.apply_extent(st,areas)
        self.assertEqual(st["key"],"110:51")
        self.assertEqual(st["east_key"],st["key"])
        self.assertEqual(st["east_bbox"],[130,30,131,31])
        self.assertEqual(st["bbox"],st["east_bbox"])
        self.assertEqual(st["obs"][0]["h"],3)


class CoastalJapanCombineTests(unittest.TestCase):
    def test_combine(self):
        from coastal.japan import combine as m
        from unittest.mock import patch
        now="2025-01-01T00:00:00Z"
        latest={(str(i),"VTSE41"):{"rdt":now,"json":str(i)} for i in range(4)}
        latest[("0","VTSE41")]["ift"]="取消"
        def record(name):
            if name=="1":
                return {"Head":{"ValidDateTime":"2024-12-31T23:55:00Z"}}
            category="62" if name=="2" else "51"
            item={"Area":{"Code":"110"},"Category":{"Kind":{"Code":category}}}
            return {"Body":{"Tsunami":{"Forecast":{"Item":[item]}}}}
        st={"events":[],"error":""}
        with patch.object(m.time,"time",return_value=1735689600),patch.object(m,"detail",side_effect=record) as lookup:
            result=m.combine(st,latest)
            self.assertEqual(result["110"]["lvl"],3)
            self.assertEqual(lookup.call_count,3)
            self.assertEqual(len(st["events"]),2)


class CoastalJapanBulletinsTests(unittest.TestCase):
    def test_bulletins(self):
        import jp_tsunami
        from coastal.japan import bulletins as m
        from unittest.mock import patch
        with patch.object(m,"CACHE",{"state":(0,None)}),patch.object(m.time,"time",return_value=1000) as clock, \
             patch.object(m,"HTTP") as client:
            client.get.return_value.json.side_effect=[ValueError("private"),[]]
            failed=jp_tsunami.tsunami_state()
            self.assertIn("ValueError",failed["error"])
            self.assertNotIn("private",failed["error"])
            clock.return_value=1009
            self.assertIs(m.tsunami_state(),failed)
            clock.return_value=1010
            empty=m.tsunami_state()
            self.assertEqual(empty["areas"],[])
            self.assertEqual(empty["error"],"")
            clock.return_value=1039
            self.assertIs(m.tsunami_state(),empty)
            self.assertEqual(client.get.call_count,2)


class CoastalJapanLayerTests(unittest.TestCase):
    def test_layer(self):
        from coastal.japan import layer as m
        from unittest.mock import patch
        import main
        areas=m.areas()
        code=next(iter(areas))
        record={"code":code,"name":"sample","en":"sample","kcode":"51","kind":"sample","height":"1m","cond":"","arrival":None}
        with patch.object(m,"tsunami_state",return_value={"areas":[{"code":"missing"},record],"error":""}):
            features=m.layer_tsunami({})["features"]
            self.assertEqual([f["geometry"]["coordinates"] for f in features[:-1]],areas[code]["lines"])
            self.assertEqual(features[-1]["geometry"]["coordinates"],areas[code]["label"])
            self.assertEqual(features[-1]["properties"]["b"],"1m")
            self.assertEqual(len(features[-1]["properties"]),10 if len(main.app.routes)==86 else 9)


class CoastalJapanRoutesTests(unittest.TestCase):
    def test_routes(self):
        from coastal.japan import routes as m
        from unittest.mock import patch
        with patch.object(m,"tsunami_state",return_value={"level":0}), \
             patch.object(m,"dart_state",side_effect=[[{"mode":"event"},{"mode":"normal"}],ValueError()]):
            self.assertEqual(m.tsunami(),{"jma":{"level":0},"dart":[{"mode":"event"}]})
            self.assertEqual(m.tsunami(),{"jma":{"level":0},"dart":[]})


class CoastalJapanRegistryTests(unittest.TestCase):
    def test_registry(self):
        from coastal.japan.registry import LAYERS
        from coastal.japan.layer import layer_tsunami
        from coastal.buoys.layer import layer_dart
        self.assertEqual(LAYERS,{"jp_tsunami":layer_tsunami,"jp_dart":layer_dart})


class CoastalJpTsunamiTests(unittest.TestCase):
    def test_jp_tsunami(self):
        import jp_tsunami as m
        from coastal.japan import bulletins,areas,registry
        self.assertIs(m.tsunami_state,bulletins.tsunami_state)
        self.assertIs(m.areas,areas.areas)
        self.assertIs(m.LAYERS,registry.LAYERS)
        self.assertEqual([r.path for r in m.router.routes],["/jp/quake/tsunami"])
