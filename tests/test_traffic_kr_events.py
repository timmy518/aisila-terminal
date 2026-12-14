import unittest


class TrafficKrCoordinatesTests(unittest.TestCase):
    def test_coordinates(self):
        from traffic_kr import coordinates as m
        self.assertEqual(m.lonlat("35","128"),(128,35))
        for a,b in ((0,0),(None,37),(140,33)):
            self.assertIsNone(m.lonlat(a,b))
        self.assertEqual(m.where("LINESTRING (126 36, 128 38)"),(127,37))
        self.assertIsNone(m.where("missing"))


class TrafficKrTimestampsTests(unittest.TestCase):
    def test_timestamps(self):
        from traffic_kr.timestamps import stamp
        self.assertEqual(stamp("19700102"),15*3600)
        self.assertEqual(stamp("1970-01-02 00:01"),15*3600+60)
        self.assertEqual(stamp("1970-01-02 00:01:05"),15*3600+65)
        self.assertEqual(stamp("missing"),0)


class TrafficKrTablesTests(unittest.TestCase):
    def test_tables(self):
        from traffic_kr import tables as m
        self.assertEqual(len(m.VMS_COLS),8)
        self.assertEqual(len(m.INCIDENT_COLS),10)
        for fields in (m.VMS_COLS,m.INCIDENT_COLS):
            self.assertEqual(fields[:3],["lon","lat","name"])
            self.assertEqual(len(fields),len(set(fields)))


class TrafficKrIncidentCodesTests(unittest.TestCase):
    def test_incident_codes(self):
        from traffic_kr import incident_codes as m
        self.assertEqual(m.DIS_STATE["D03"],m.DIS_STATE["D04"])
        self.assertIn(m.DIS_STATE["D06"]["3"],m.DIS_DONE)
        self.assertTrue(m.RE_TEST.search("테 스 트"))
        self.assertTrue(m.RE_TEST.search("TEST"))
        self.assertEqual(m.LANES_KO["4"],"전면 통제")


class TrafficKrDisastersTests(unittest.TestCase):
    def test_disasters(self):
        from traffic_kr import disasters as m
        from traffic_kr.tables import INCIDENT_COLS
        from unittest.mock import patch
        item={"eventType":"D03","locationInfo":"127 36","startDate":"202501011200","status":"1","lanesBlockType":"4","message":"도로 통제"}
        items=[item,dict(item,status="3"),dict(item,locationInfo=""),dict(item,message="test"),
               dict(item,endDate="202501011230"),dict(item,startDate="202501011240",eventType="D04")]
        with patch.object(m,"get",return_value=items) as source:
            rows=m.disaster_rows(m.stamp("202501011300"))
            self.assertEqual([r[3] for r in rows],["하천범람","침수"])
            self.assertEqual(rows[0][6],"전면 통제")
            self.assertTrue(all(len(r)==len(INCIDENT_COLS) for r in rows))
            self.assertEqual(source.call_args.args[2]["startDate"],"20241225")


class TrafficKrTransportIncidentsTests(unittest.TestCase):
    def test_transport_incidents(self):
        from traffic_kr import transport_incidents as m
        from traffic_kr.tables import INCIDENT_COLS
        from unittest.mock import patch
        item={"xcrdnt":"127","ycrdnt":"36","acdntOccrrncDt":"202501011200","acdntAt":"Y","sntcManageNo":"example"}
        items=[item,dict(item,acdntEndAt="Y"),dict(item,acdntOccrrncDt="202412291200"),dict(item,xcrdnt="")]
        with patch.object(m,"get",return_value=items):
            row,=m.hazmat_rows(m.stamp("202501011300"))
            self.assertEqual(len(row),len(INCIDENT_COLS))
            self.assertEqual(row[5],"처리 중")
