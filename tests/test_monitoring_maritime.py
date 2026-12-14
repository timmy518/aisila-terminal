import unittest

from edition import PUBLIC


class MonitoringMaritimeTypesTests(unittest.TestCase):
    def test_types(self):
        from monitoring.maritime.types import ship_kind, SHIP_COLS
        self.assertEqual(len(SHIP_COLS), 11)
        for code, label in [(None, "기타"), ("30", "어선"), (60, "여객선"), (69, "여객선"), (70, "화물선"), (89, "유조선"), (90, "기타")]:
            self.assertEqual(ship_kind(code), label)


class MonitoringMaritimeRecordsTests(unittest.TestCase):
    def test_records(self):
        from monitoring.maritime import records as r
        from unittest.mock import patch
        import json
        with patch.dict(r.AIS, ships={}, count=0):
            r._ais_take("{}")
            self.assertEqual(r.AIS["count"], 0)
            with self.assertRaises(PermissionError):
                r._ais_take('{"error":"unavailable"}')
            r._ais_take(json.dumps({"MessageType": "ShipStaticData", "MetaData": {"MMSI": 1},
                                    "Message": {"ShipStaticData": {"Name": " Example "}}}))
            self.assertEqual(r.AIS["ships"][1]["name"], "Example")
            self.assertEqual(r.AIS["count"], 1)


class MonitoringMaritimeStreamTests(unittest.TestCase):
    def test_stream(self):
        from monitoring.maritime import stream as s
        from unittest.mock import patch
        with patch.dict(s.AIS, thread=1, seen=100, state="받는 중"), patch.object(s.time, "time", return_value=9999), \
             patch.object(s, "WebSocket") as ws:
            s._ais_run("dummy")
            self.assertIsNone(s.AIS["thread"])
            self.assertIn("쉬는 중", s.AIS["state"])
            ws.assert_not_called()


class MonitoringMaritimeFinlandTests(unittest.TestCase):
    def test_finland(self):
        from monitoring.maritime import finland as f
        from unittest.mock import patch
        item = {"geometry": {"coordinates": [1, 2]}, "mmsi": 1}
        with patch.object(f, "cached", return_value={1: ("Sample", 30, "Town")}), \
             patch.object(f, "fetch") as send, patch.object(f.time, "time", return_value=5000):
            send.return_value.json.return_value = {"features": [dict(item, properties={"timestampExternal": ts}) for ts in (5000000, 0)]}
            row, = f._finland_ships()
            self.assertEqual(row[4:10], ["Sample", 30, 1, "Town", 5000, "어선"])


class MonitoringMaritimeSupplementTests(unittest.TestCase):
    def test_supplement(self):
        from monitoring.maritime import supplement as s
        from unittest.mock import patch
        with patch.dict(s.MEM, clear=True), patch.object(s, "cached", return_value=[1]) as memo, \
             patch.dict(s.VF_GATE, at=10), patch.object(s.time, "time", return_value=11) as clock:
            self.assertEqual(s.web_ships([1, 2, 3, 4], 8), [])
            memo.assert_not_called()
            clock.return_value = 15
            self.assertEqual(s.web_ships([1, 2, 3, 4], 8), [1] if not PUBLIC else [])


class MonitoringMaritimeLayersTests(unittest.TestCase):
    def test_layers(self):
        from monitoring.maritime import layers as l
        from unittest.mock import patch
        row = [1, 2, 0, 0, "name", 0, 1, "", 0, "기타", ""]
        with patch.object(l, "conf", return_value=""), patch.dict(l.AIS, ships={}), patch.object(l, "cached", return_value=[row]), \
             patch.object(l, "web_ships", return_value=[row]) as web:
            data = l.live_ships({"w": 0, "s": 0, "e": 3, "n": 3})
            self.assertEqual(data["rows"], [row])
            self.assertEqual(web.call_count, int(not PUBLIC))


class MonitoringMaritimeDetailsTests(unittest.TestCase):
    def test_details(self):
        from monitoring.maritime import details as d
        from unittest.mock import patch
        with patch.dict(d.AIS, ships={1: {"name": "Example", "trail": [10000, 20000, 3]}}), \
             patch.object(d, "ship_listed", return_value=None):
            self.assertEqual(d.live_ship({}), {"mmsi": 0})
            data = d.live_ship({"mmsi": 1})
            self.assertEqual((data["name"], data["trail"]), ("Example", [[1, 2]]))


class MonitoringMaritimeCatalogTests(unittest.TestCase):
    def test_catalog(self):
        from monitoring.maritime import catalog, records
        from atlas import LIVE
        self.assertIs(catalog.AIS, records.AIS)
        for handler in (catalog.live_sanctioned, catalog.live_dark):
            self.assertIn(handler, LIVE.values())


class MonitoringMaritimePortsTests(unittest.TestCase):
    def test_ports(self):
        from monitoring.maritime import ports as p
        from unittest.mock import patch
        ships = {n: {"lon": 1, "lat": 2, "t": 10, "sog": n} for n in range(5)}
        with patch.dict(p.AIS, ships=ships), patch.object(p, "read_set", return_value={"rows": [[1, 2, "Port", "XX"]]}), \
             patch.object(p.time, "time", return_value=20):
            self.assertEqual(p.live_hot_ports({})["rows"], [[1, 2, "Port", "XX", 5, 1]])
            ships.pop(1)
            self.assertFalse(p.live_hot_ports({})["rows"])


class MonitoringMaritimeStaticDataTests(unittest.TestCase):
    def test_static_data(self):
        from monitoring.maritime.static_data import apply_static
        ship={"name":"Sample"}
        apply_static(ship,{"Dimension":{"A":5,"B":10,"D":2},"CallSign":" EX ","Destination":" Test "})
        self.assertEqual((ship["name"],ship["length"],ship["beam"],ship["call"],ship["dest"]),("Sample",15,2,"EX","Test"))
        apply_static(ship,{"Name":" New ","MaximumStaticDraught":3})
        self.assertEqual((ship["name"],ship["draught"]),("New",3))


class MonitoringMaritimeSmallCraftTests(unittest.TestCase):
    def test_small_craft(self):
        from monitoring.maritime.small_craft import apply_report
        ship={}
        apply_report(ship,{"ReportB":{"ShipType":30,"CallSign":" X "}})
        apply_report(ship,{"ReportA":{"Name":" Sample "}})
        apply_report(ship,{"ReportA":{"Name":" "},"ReportB":{"CallSign":""}})
        self.assertEqual(ship,{"name":"Sample","call":"X","type":30})


class MonitoringMaritimeTrailTests(unittest.TestCase):
    def test_trail(self):
        from monitoring.maritime.trail import extend_trail
        ship={"lon":1,"lat":2,"sog":0}
        extend_trail(ship,100)
        self.assertNotIn("trail",ship)
        ship["sog"]=1
        extend_trail(ship,100)
        extend_trail(ship,219)
        self.assertEqual(list(ship["trail"]),[10000,20000,100])
        for i in range(1,46):
            extend_trail(ship,100+120*i)
        self.assertEqual(len(ship["trail"]),135)
        self.assertEqual(ship["trail"][2],220)


class MonitoringMaritimePositionTests(unittest.TestCase):
    def test_position(self):
        from monitoring.maritime.position import apply_position
        ship={}
        self.assertFalse(apply_position(ship,{"latitude":91,"longitude":1},{},"PositionReport"))
        self.assertEqual(ship,{})
        self.assertTrue(apply_position(ship,{"latitude":12.123456,"longitude":4,"ShipName":"X"},{"Name":" Other ","Cog":360,"Sog":100},"ExtendedClassBPositionReport"))
        self.assertEqual([ship[x] for x in ("name","lat","lon","sog","cog")],["Other",12.1235,4,99,0])


class MonitoringMaritimeCoordinatesTests(unittest.TestCase):
    def test_coordinates(self):
        from monitoring.maritime import records as m
        from unittest.mock import patch
        import json
        with patch.dict(m.AIS,ships={},count=0):
            def take(**point):
                m._ais_take(json.dumps({"MessageType":"PositionReport","MetaData":{"MMSI":1,**point}}))
            for invalid in (None,False,"?",200,[],float("nan")):
                take(latitude=1,longitude=invalid)
                take(latitude=invalid,longitude=1)
            take(latitude=1)
            self.assertEqual(m.AIS["count"],0)
            take(latitude=1,longitude=2)
            self.assertEqual((m.AIS["count"],m.AIS["ships"][1]["lon"]),(1,2))


class DisplayAgeTests(unittest.TestCase):
    def test_cached_display_age(self):
        from unittest.mock import patch
        from monitoring.maritime import catalog
        now = 50000
        entries = {idx: {"lon": 0, "lat": 0, "t": now - age, "sog": speed}
                   for idx, (age, speed) in enumerate([(3599, 4), (3600, 3), (43200, 3), (43201, 3), (3600, 0)])}
        with patch.object(catalog.time, "time", return_value=now), patch.dict(catalog.AIS, ships=entries):
            result = catalog.live_dark({})
            self.assertEqual([row[4] for row in result["rows"]], [1, 2])
            self.assertEqual(catalog.live_dark({"w": 1, "s": 1, "e": 2, "n": 2})["rows"], [])

    def test_remove_expired_items(self):
        from unittest.mock import patch
        from monitoring.maritime import catalog
        hit = ["Example", "관심", ""]
        seen = {"old": (100, [], hit)}
        entries = {"a": {"lat": 0, "lon": 0, "t": 5000}, "b": {"lat": 1, "lon": 1, "t": 1}}
        with patch.object(catalog.time, "time", return_value=10000), patch.dict(catalog.AIS, ships=entries), \
                patch.object(catalog, "SANC_SEEN", seen), patch.object(catalog, "sanctions", return_value={}), \
                patch.object(catalog, "ship_listed", return_value=hit) as match:
            result = catalog.live_sanctioned({})
            self.assertEqual(len(result["rows"]), 1)
            self.assertEqual(result["rows"][0][2], "Example")
            self.assertEqual(seen, {})
            match.assert_called_once()

    def test_empty_optional_source(self):
        from edition import PUBLIC
        from unittest.mock import Mock, patch
        from monitoring.maritime import supplement as s
        with patch.dict(s.MEM, {}, clear=True), patch.dict(s.VF_GATE, at=0), \
                patch.object(s.requests, "get", return_value=Mock(status_code=200, content=bytes(12))) as read:
            self.assertEqual(s.web_ships([0, 0, 1, 1], 8), [])
            self.assertEqual(read.call_count, 0 if PUBLIC else 1)
