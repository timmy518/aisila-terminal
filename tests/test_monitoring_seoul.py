import unittest


class MonitoringTrafficSeoulHttpTests(unittest.TestCase):
    def test_seoul_http(self):
        from monitoring.traffic import seoul_http as h
        from unittest.mock import patch
        with patch.object(h.requests, "get") as send:
            send.return_value.status_code = 200
            send.return_value.content = b"data-for-example"
            self.assertEqual(h.seoul_raw("example", "service"), "data-for-…")
            send.return_value.status_code = 404
            with self.assertRaises(RuntimeError) as error:
                h.seoul_raw("example", "service")
            self.assertNotIn("example", str(error.exception))
            send.side_effect = ValueError("example")
            with self.assertRaises(RuntimeError) as error:
                h.seoul_raw("example", "service")
            self.assertNotIn("example", str(error.exception))


class MonitoringTrafficSeoulDataTests(unittest.TestCase):
    def test_seoul_data(self):
        from monitoring.traffic import seoul_data as d
        from unittest.mock import patch
        with patch.object(d, "seoul_raw") as send:
            send.side_effect = ['{"items": {"row": [{"v": "1"}]}}', '<items><row><v> 1 </v></row></items>',
                                '<items2><RESULT><CODE>X</CODE><MESSAGE>empty</MESSAGE></RESULT></items2>', 'bad']
            for _ in range(2):
                self.assertEqual(d.seoul("example", "items")["row"], [{"v": "1"}])
            with self.assertRaisesRegex(RuntimeError, "empty"):
                d.seoul("example", "items")
            with self.assertRaises(RuntimeError):
                d.seoul("example", "items")


class MonitoringTrafficCoordinatesTests(unittest.TestCase):
    def test_coordinates(self):
        from monitoring.traffic.coordinates import seoul_point, tm_to_wgs84
        lon, lat = tm_to_wgs84(200000, 500000)
        self.assertAlmostEqual(lon, 127)
        self.assertAlmostEqual(lat, 38)
        self.assertEqual(seoul_point("127.000001", 37.5), (127, 37.5))
        self.assertIsNone(seoul_point(0, 0))
        self.assertIsNone(seoul_point("bad", None))
        self.assertAlmostEqual(seoul_point(200000, 450000)[0], 127)


class MonitoringTrafficSeoulCacheTests(unittest.TestCase):
    def test_seoul_cache(self):
        from monitoring.traffic import seoul_cache as c
        from unittest.mock import patch
        with patch.object(c, "conf", return_value=None) as conf, patch.object(c, "cached") as cache, patch.object(c, "seoul") as read:
            self.assertIsNone(c.seoul_acc_box())
            cache.assert_not_called()
            conf.side_effect = [None, "demo"]
            cache.side_effect = lambda name, ttl, call: call()
            self.assertIs(c.seoul_acc_box(), read.return_value)
            self.assertEqual(cache.call_args.args[:2], ("seoul_acc_raw", 120))
            read.assert_called_once_with("demo", "AccInfo", 1, 1000, "xml")


class MonitoringTrafficSeoulLayerTests(unittest.TestCase):
    def test_seoul_layer(self):
        from monitoring.traffic import seoul_layer as l
        from unittest.mock import patch
        sample = {"GRS80TM_X": 127, "GRS80TM_Y": 37.5, "ACC_TYPE": "A04", "acc_info": "  작업  중 "}
        rows = [sample, {}, dict(sample, exp_clr_date="20200101", exp_clr_time="0930")]
        with patch.object(l, "seoul_acc_key", return_value="demo"), patch.object(l, "seoul_acc_box", return_value={"row": rows}), \
             patch.object(l, "cached", side_effect=lambda key, ttl, call: call()), patch.object(l, "seoul_raw", return_value="x" * 5000), \
             patch.object(l.time, "time", return_value=1700000000):
            data = l.live_seoul_acc({})
            row, = data["rows"]
            self.assertEqual((data["lost"], row[2]), (1, "공사 · 작업 중"))
            self.assertEqual(len(l.live_seoul_acc({"raw": "1"})["raw"]), 4000)
