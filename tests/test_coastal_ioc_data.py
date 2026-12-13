import unittest


class CoastalIocDirectoryTests(unittest.TestCase):
    def test_directory(self):
        from coastal.ioc.directory import DIR
        from app_paths import BASE
        from pathlib import Path
        self.assertEqual(Path(DIR),Path(BASE)/"atlas_data"/"ioc_tide")


class CoastalIocRulesTests(unittest.TestCase):
    def test_rules(self):
        from coastal.ioc import rules as m
        self.assertEqual(m.BOX,(115,15,165,55))
        self.assertEqual((m.MAX_RATE,m.LIST_FRESH_H,m.LATE_S,m.GAP_FILL,m.EVERY_S),(2,24,1800,6,300))
        self.assertRegex(m.utcday(),r"^\d{4}-\d{2}-\d{2}$")


class CoastalIocLabelsTests(unittest.TestCase):
    def test_labels(self):
        from coastal.ioc import labels as m
        self.assertEqual(m.COUNTRY_KO["Japan"],"일본")
        self.assertEqual(m.NAME_KO["abas"],"아바시리")
        self.assertEqual(m.NAME_KO.get("sample","other"),"other")


class CoastalIocStateTests(unittest.TestCase):
    def test_state(self):
        from coastal.ioc import state as i
        from coastal.korea import state as k
        self.assertIsNot(i.LOCK,k.LOCK)
        self.assertIsNot(i.STATE,k.STATE)
        self.assertIn("list",i.STATE)


class CoastalIocProviderTests(unittest.TestCase):
    def test_provider(self):
        from coastal.ioc import provider as m
        from secrets import token_hex
        from unittest.mock import patch
        value=token_hex(16)
        with patch.object(m,"HTTP") as client,patch.object(m,"key",side_effect=["",value,value]):
            with self.assertRaises(m.TideError):
                m.get("/sample",{})
            client.get.assert_not_called()
            response=client.get.return_value
            response.status_code=403
            with self.assertRaises(m.TideError) as err:
                m.get("/sample",{})
            self.assertFalse(value in str(err.exception))
            response.status_code=200
            response.json.return_value=[{"status":1}]
            self.assertEqual(m.get("/sample",{}),[{"status":1}])


class CoastalIocSelectionTests(unittest.TestCase):
    def test_selection(self):
        from coastal.ioc import selection as m
        from datetime import datetime,timezone
        now=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        sample={"Lon":142.5,"Lat":42,"rate":1,"sensor":"rad","status":1,"lasttime":now,
                "Code":"example","countryname":"Japan","Location":"Sample"}
        row,=m.select_stations([sample,dict(sample,Lon=100),dict(sample,rate=5),dict(sample,sensor="prt"),
                                dict(sample,lasttime="2000-01-01 00:00:00"),dict(sample,lasttime="bad"),dict(sample,status=0)])
        self.assertEqual(row["name"],"Sample")
        self.assertEqual(row["country"],"일본")
        self.assertEqual(m.select_stations({}),[])


class CoastalIocStationsTests(unittest.TestCase):
    def test_stations(self):
        from coastal.ioc import stations as m
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from pathlib import Path
        items=[{"code":"sample"}]
        with TemporaryDirectory() as tmp,patch.object(m,"DIR",tmp),patch.object(m,"STATE",{"list":None}), \
             patch.object(m,"get",side_effect=[[],ValueError()]) as source,patch.object(m,"select_stations",return_value=items):
            self.assertEqual(m.stations(),items)
            self.assertTrue((Path(tmp)/"stations.json").is_file())
            m.STATE["list"]=None
            self.assertEqual(m.stations(),items)
            source.assert_called_once()
            m.STATE["list"]["at"]=0
            self.assertEqual(m.stations(),items)
            self.assertEqual(source.call_count,2)


class CoastalIocReadingsTests(unittest.TestCase):
    def test_readings(self):
        from coastal.ioc.readings import minute_readings
        rows=[{"slevel":2,"stime":"1970-01-01 00:05"},{"slevel":2.5,"stime":"1970-01-01 00:05:50"},
              {"slevel":-999,"stime":"1970-01-01 00:06"},{"slevel":1,"stime":"bad"}]
        self.assertEqual(minute_readings(rows),{5:250.0})
        self.assertEqual(minute_readings({}),{})


class CoastalIocInterpolationTests(unittest.TestCase):
    def test_interpolation(self):
        from coastal.ioc.interpolation import interpolate
        self.assertEqual(interpolate({}),([],None))
        self.assertEqual(interpolate({1:0,7:60}),([0,10,20,30,40,50,60],420))
        self.assertEqual(interpolate({1:0,8:70}),([0]+[None]*6+[70],480))


class CoastalIocSeriesTests(unittest.TestCase):
    def test_series(self):
        from coastal.ioc import series as m
        from unittest.mock import patch
        sample=[{"slevel":1,"stime":"1970-01-01 00:05"},{"slevel":2,"stime":"1970-01-01 00:07"}]
        with patch.object(m,"get",return_value=sample) as source:
            self.assertEqual(m.series({"code":"sample","sensor":"rad"},60),([100,150,200],420))
            self.assertEqual(source.call_args.args[1]["includesensors[]"],"rad")
            m.series({"code":"sample"},60)
            self.assertNotIn("includesensors[]",source.call_args.args[1])
