import unittest


class CoastalJapanGeometryTests(unittest.TestCase):
    def test_geometry(self):
        from coastal.japan.geometry import _valid_area
        data={"name":"sample","bbox":[130,30,135,35],"label":[132,31],"lines":[[[131,32],[132,33]]]}
        self.assertTrue(_valid_area(data))
        for bad in (dict(data,bbox=[0,0,1,1]),dict(data,label=[136,32]),dict(data,lines=[[[132,30],[132,30]]]),dict(data,lines=[])):
            self.assertFalse(_valid_area(bad))


class CoastalJapanAreaFileTests(unittest.TestCase):
    def test_area_file(self):
        from coastal.japan.area_file import _read_areas
        from tempfile import TemporaryDirectory
        from pathlib import Path
        import json
        data={"name":"sample","bbox":[130,30,135,35],"label":[132,31],"lines":[[[131,32],[132,33]]]}
        with TemporaryDirectory() as tmp:
            f=Path(tmp)/"sample.json"
            self.assertEqual(_read_areas(f),{})
            f.write_text("{",encoding="utf-8")
            self.assertEqual(_read_areas(f),{})
            f.write_text(json.dumps({"areas":{"111":data,"112":{},"1133":data}}),encoding="utf-8")
            self.assertEqual(_read_areas(f),{"111":data})


class CoastalJapanAreasTests(unittest.TestCase):
    def test_areas(self):
        from coastal.japan import areas as m
        from unittest.mock import patch
        import main
        import jp_tsunami
        official=m._read_areas(m.AREAS_FILE)
        self.assertEqual(len(official),66)
        with patch.object(m,"AREAS",{"data":None}):
            chosen=jp_tsunami.areas()
            self.assertEqual(set(official),set(chosen))
            self.assertIs(chosen,m.areas())
            for code,item in official.items():
                for key in ("name","label","bbox","lines"):
                    self.assertEqual(item[key],chosen[code][key])
            extra=len(main.app.routes)==86
            if extra:
                self.assertEqual(len(m.AREAS["comparison"]["checked"]),66)
                self.assertTrue(all("공식 GIS" in x["source"] for x in chosen.values()))
            else:
                self.assertEqual(chosen,official)
                self.assertNotIn("comparison",m.AREAS)


class CoastalJapanClientTests(unittest.TestCase):
    def test_client(self):
        from coastal.japan import client as m
        from urllib.parse import urlparse
        self.assertEqual(urlparse(m.TSU_DATA).hostname,"www.jma.go.jp")
        self.assertEqual(m.TSU_LIST,m.TSU_DATA+"list.json")
        self.assertTrue(m.HTTP.headers.get("User-Agent"))


class CoastalJapanStateTests(unittest.TestCase):
    def test_state(self):
        from coastal.japan import state as m
        with m.LOCK:
            self.assertIn("state",m.CACHE)
            self.assertIsNot(m.DETAIL,m.CACHE)


class CoastalJapanCodesTests(unittest.TestCase):
    def test_codes(self):
        from coastal.japan import codes as m
        import jp_tsunami
        self.assertTrue(m.WARN.issubset(m.KIND))
        self.assertNotIn("71",m.WARN)
        self.assertIs(jp_tsunami.EAST_SEA,m.EAST_SEA)
        self.assertIn("110",m.EAST_SEA)
        self.assertEqual(m.ko("欠測"),"결측")
        self.assertEqual(m.ko("sample"),"sample")


class CoastalJapanValuesTests(unittest.TestCase):
    def test_values(self):
        from coastal.japan import values as m
        self.assertEqual(m.items({"a":1}),[{"a":1}])
        self.assertEqual(m.items([1,2]),[1,2])
        self.assertEqual(m.items(None),[])
        self.assertEqual(m.txt({"value":0,"description":"sample"}),"0")
        self.assertEqual(m.txt({"value":"","description":"sample"}),"sample")
        self.assertEqual(m.epoch("1970-01-01T09:00:00+09:00"),0)
        self.assertIsNone(m.epoch("invalid"))
        self.assertEqual(m.kind_of("a_VTSE41_b.json"),"VTSE41")
        self.assertEqual(m.kind_of("sample"),"")


class CoastalJapanHeightsTests(unittest.TestCase):
    def test_heights(self):
        from coastal.japan import heights as m
        for text,want in [("10ｍ超","10m+"),("＜0．2","<0.2m"),({"value":"5"},"5m"),("巨大","거대")]:
            self.assertEqual(m.height_text(text),want)
        self.assertIsNone(m._num("거대"))
        self.assertEqual(m._num("<0.2m"),0.2)


class CoastalJapanDetailTests(unittest.TestCase):
    def test_detail(self):
        from coastal.japan import detail as m
        from unittest.mock import patch
        with patch.object(m,"DETAIL",{}),patch.object(m,"HTTP") as client:
            client.get.return_value.json.return_value={"Head":{"Title":"sample"}}
            a=m.detail("sample.json")
            self.assertIs(a,m.detail("sample.json"))
            client.get.assert_called_once_with(m.TSU_DATA+"sample.json",timeout=15)


class CoastalJapanObservedTests(unittest.TestCase):
    def test_observed(self):
        from coastal.japan.observed import observed
        station={"Name":"sample","Code":"101","FirstHeight":{"ArrivalTime":"2025-01-01T09:00:00+09:00","Initial":"押し"},
                 "MaxHeight":{"TsunamiHeight":"0.3","Condition":"観測中"}}
        item={"Area":{"Name":"area"},"Station":station}
        body={"Body":{"Tsunami":{"Observation":{"Item":item}}}}
        row,=observed(body,"e1")
        self.assertEqual((row["area"],row["code"],row["height"],row["h"]),("area","101","0.3m",0.3))
        self.assertEqual(row["first"],1735689600)
        self.assertEqual(row["cond"],"관측 중")
        item["Station"]=[station,station]
        self.assertEqual(len(observed(body,"e1")),2)


class CoastalJapanEstimatedTests(unittest.TestCase):
    def test_estimated(self):
        from coastal.japan.estimated import estimated
        item={"Area":{"Name":"area"},"FirstHeight":{"Condition":"欠測"},"MaxHeight":{"Condition":"高い"}}
        body={"Body":{"Tsunami":{"Estimation":{"Item":item}}}}
        row,=estimated(body,"e1")
        self.assertEqual((row["name"],row["height"],row["fcond"]),("area","높음","결측"))
        self.assertIsNone(row["h"])
        self.assertEqual(estimated({},"e2"),[])
