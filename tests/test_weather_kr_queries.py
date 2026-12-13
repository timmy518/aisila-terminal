import unittest


class WeatherKrQueryTests(unittest.TestCase):
    def test_query(self):
        from types import SimpleNamespace
        from weather_kr.query import query
        request=SimpleNamespace(query_params={"tm":"2025","long":"a"*81,"unknown":"x","_as":"img"})
        self.assertEqual(query({"sample":{"tm":"","long":""}},request),("img",{"tm":"2025"},["long","unknown"]))


class WeatherKrPreviewTests(unittest.TestCase):
    def test_preview(self):
        from weather_kr import preview as m
        from unittest.mock import patch
        from secrets import token_hex
        import json
        value=token_hex(16)
        with patch.object(m,"usage",return_value={}),patch.object(m,"conf",return_value=value):
            data=m.preview(json.dumps([value]).encode(),"application/json",False,[],False)
            self.assertEqual(data["data"],["…"])
            self.assertEqual(m.preview(b'a b\n1 2',"text/plain",False,[],False)["kind"],"text")
            self.assertEqual(m.preview(b'a\0b',"",False,[],False)["kind"],"file")
            self.assertEqual(m.preview(b'xyz',"image/png",False,[],True)["kind"],"image")


class WeatherKrDownloadTests(unittest.TestCase):
    def test_download(self):
        from weather_kr import download as m
        item={"path":"/sample/data file.bin"}
        response=m.download("1",item,"file",b"data","",False,False)
        self.assertEqual(response.body,b"data")
        self.assertEqual(response.headers["cache-control"],"no-store")
        self.assertIn("1_data_file.bin",response.headers["content-disposition"])
        for mode,cut in [("file",True),("img",False)]:
            with self.assertRaises(m.HTTPException) as err:
                m.download("1",item,mode,b"test","",cut,False)
            self.assertEqual(err.exception.status_code,502)
        self.assertEqual(m.download("1",item,"img",b"data","image/png",False,True).media_type,"image/png")


class WeatherKrResponsesTests(unittest.TestCase):
    def test_responses(self):
        from weather_kr import responses as m
        with m.LAB_LOCK:
            self.assertIsInstance(m.LAB_MEM,dict)
            self.assertTrue(m.LAB_LOCK.locked())


class WeatherKrRequestTests(unittest.TestCase):
    def test_request(self):
        from weather_kr import request as m
        from unittest.mock import patch
        item={"path":"/sample"}
        payload=(b"data","text/plain",False)
        with patch.object(m,"LAB_MEM",{}),patch.object(m,"hub",return_value=payload) as fetch, \
             patch.object(m,"usage",return_value={}),patch.object(m.time,"time",return_value=1200) as clock:
            self.assertEqual(m.request_data("1",item,{"a":"b","c":"d"},"text",""),payload)
            self.assertEqual(m.request_data("1",item,{"c":"d","a":"b"},"text",""),payload)
            fetch.assert_called_once()
            clock.return_value=1321
            m.request_data("1",item,{"a":"b","c":"d"},"text","")
            self.assertEqual(fetch.call_count,2)
            for n in range(10):
                m.request_data(str(n),item,{},"text","")
            self.assertEqual(len(m.LAB_MEM),6)
            fetch.side_effect=m.KmaError("sample")
            self.assertEqual(m.request_data("other",item,{},"text","")["kind"],"error")
            with self.assertRaises(m.HTTPException):
                m.request_data("other",item,{},"text","img")


class WeatherKrCallRouteTests(unittest.TestCase):
    def test_call_route(self):
        from weather_kr import call_route as m
        from unittest.mock import patch
        from types import SimpleNamespace
        with patch.object(m,"catalog",return_value={"items":{"1":{"kind":"file","path":"/sample"}}}), \
             patch.object(m,"request_data",return_value=(b"data","text/plain",False)) as fetch:
            with self.assertRaises(m.HTTPException) as err:
                m.get_call("2",SimpleNamespace(query_params={}))
            self.assertEqual(err.exception.status_code,404)
            self.assertEqual(m.get_call("1",SimpleNamespace(query_params={}))["kind"],"file")
            fetch.assert_not_called()
            self.assertEqual(m.get_call("1",SimpleNamespace(query_params={"_as":"file"})).body,b"data")
            fetch.assert_called_once()
