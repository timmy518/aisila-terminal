import unittest


class WeatherKrTransportTests(unittest.TestCase):
    def test_transport(self):
        from weather_kr import transport as m
        from urllib.parse import urlparse
        self.assertEqual(urlparse(m.HUB).hostname,"apihub.kma.go.kr")
        self.assertTrue(all(s.startswith("/api/") and s.endswith("/") for s in (m.T01,m.CGI)))
        self.assertGreater(m.HUB_GAP,0)
        with m.HUB_LINE:
            self.assertTrue(m.HUB_LINE.locked())


class WeatherKrTextTests(unittest.TestCase):
    def test_text(self):
        from weather_kr.text import text_of,by_space,by_comma
        for encoding in ("utf-8","cp949"):
            self.assertEqual(text_of("관측".encode(encoding)),"관측")
        self.assertEqual(by_space("# comment\n  a  b\n   # other\n\n"),[["a","b"]])
        self.assertEqual(by_comma("a, ,c,=,\n \n # other"),[["a","","c"]])


class WeatherKrValuesTests(unittest.TestCase):
    def test_values(self):
        from weather_kr.values import f,temp,turn
        self.assertEqual(f("1.2"),1.2)
        for value in ("bad",None,"-9","nan"):
            self.assertIsNone(f(value))
        self.assertEqual(temp("-12"),-12.0)
        self.assertIsNone(temp("-99"))
        self.assertIsNone(turn(None))
        self.assertEqual([turn(x) for x in (0,180,270)],[180,0,90])


class WeatherKrTablesTests(unittest.TestCase):
    def test_tables(self):
        from weather_kr.tables import table,odd
        self.assertEqual(table(["a"],[[1]],count=0,note=None,empty=""),{"cols":["a"],"rows":[[1]],"count":0})
        self.assertEqual(odd("source",[[1]]),"")
        self.assertLessEqual(len(odd("a"*500,[])),170)


class WeatherKrHubTests(unittest.TestCase):
    def test_hub(self):
        from weather_kr import hub as m
        from unittest.mock import patch,Mock
        from secrets import token_hex
        value=token_hex(16)
        response=Mock(status_code=200,headers={"Content-Type":"text/plain"})
        response.iter_content.return_value=[b"12",b"34",b"56"]
        with patch.object(m,"HTTP") as client,patch.object(m,"book") as book,patch.object(m,"spent") as spent, \
             patch.object(m,"HUB_LAST",{"at":0}),patch.object(m,"HUB_GAP",0),patch.object(m,"USE",{}), \
             patch.object(m,"conf",return_value=value):
            client.get.return_value=response
            self.assertEqual(m.hub("/sample",tag="test",cap=3),(b"123","text/plain",True))
            book.assert_called_once_with("test",False)
            spent.assert_called_once_with("test",4,False)
            response.close.assert_called_once()
            response.iter_content.return_value=[value.encode()]
            self.assertEqual(m.hub_text("/sample"),"…")
            response.status_code=503
            with self.assertRaises(m.KmaError) as err:
                m.hub("/sample")
            self.assertFalse(value in str(err.exception) or value in m.USE["last_error"])
            self.assertFalse(m.HUB_LINE.locked())


class WeatherKrStationsTextTests(unittest.TestCase):
    def test_stations_text(self):
        from weather_kr.stations_text import parse_stations,place
        table=parse_stations("1 127.12345 35.3 ABC 관측소\n2 181 25 bad\n3 170 91 bad\n4 144 31 ABC")
        self.assertEqual(set(table),{"1","4"})
        self.assertEqual(place("1",{},table)[2],"관측소")
        self.assertEqual(place("4",table)[2],"4")
        self.assertIsNone(place("3",table))


class WeatherKrStationsAirTests(unittest.TestCase):
    def test_stations_air(self):
        from weather_kr.stations_air import parse_air_stations
        import json
        sample={"result":[{"stn_id":10,"lon":128,"lat":35,"stn_ko":"공항"},{"stn_id":11,"lon":128}]}
        self.assertEqual(parse_air_stations(json.dumps(sample)),{"10":[128,35,"공항"]})
        self.assertEqual(parse_air_stations("{"),{})


class WeatherKrStationsTests(unittest.TestCase):
    def test_stations(self):
        from weather_kr import stations as m
        from unittest.mock import patch
        table={"1":[127,35,"관측소"]}
        with patch.object(m,"STN",{"AWS":{"rows":table,"at":1000000}}),patch.object(m,"STN_BAD",{}), \
             patch.object(m.time,"time",return_value=1000000),patch.object(m,"hub_text",side_effect=m.KmaError()) as fetch:
            self.assertEqual(m.stations("AWS"),table)
            fetch.assert_not_called()
            m.STN["AWS"]["at"]=0
            self.assertEqual(m.stations("AWS"),table)
            self.assertEqual(m.stations("AWS"),table)
            fetch.assert_called_once()
