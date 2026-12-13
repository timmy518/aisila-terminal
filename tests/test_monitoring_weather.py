import unittest


class MonitoringWeatherCurrentTests(unittest.TestCase):
    def test_current(self):
        from monitoring.weather import current as c
        from unittest.mock import patch
        with patch.object(c, "fetch") as request, patch.object(c, "cached", side_effect=lambda key, ttl, fn: fn()):
            request.return_value.json.side_effect = [{"current": {"wind": 12}}, {}]
            self.assertEqual(c.live_weather({"lat": "37.101", "lon": "127.208"}), {"wind": 12})
            self.assertEqual(request.call_args.kwargs["params"]["longitude"], 127.21)
            self.assertEqual(c.live_weather({}), {})


class MonitoringWeatherEventsTests(unittest.TestCase):
    def test_events(self):
        from monitoring.weather import events as e
        from unittest.mock import patch
        with patch.object(e, "fetch") as send, patch.object(e, "cached", side_effect=lambda k, t, make: make()):
            points = [{"type": "Point", "coordinates": [i, i + 1]} for i in (1, 3)]
            send.return_value.json.return_value = {"events": [{}, {"title": "A", "geometry": points + [{"type": "LineString"}],
                                                                "categories": [{"id": "test"}]}]}
            row, = e.live_eonet({})["rows"]
            self.assertEqual(row[:4], [3, 4, "A", "test"])


class MonitoringWeatherAlertsTests(unittest.TestCase):
    def test_alerts(self):
        from monitoring.weather import alerts as a
        from unittest.mock import patch
        xml = ('<items xmlns:g="http' + '://www.w3.org/2003/01/geo/wgs84_pos#">'
               '<item/><item><title>A</title><g:Point><g:lat>1</g:lat><g:long>2</g:long></g:Point>'
               '<pubDate>Thu, 01 Jan 2026 00:00:00 GMT</pubDate></item></items>')
        with patch.object(a, "fetch") as send, patch.object(a, "cached", side_effect=lambda k, t, make: make()):
            send.return_value.content = xml.encode()
            row, = a.live_gdacs({})["rows"]
            self.assertEqual(row[:5], [2, 1, "A", "", 1767225600])


class MonitoringWeatherFiresTests(unittest.TestCase):
    def test_fires(self):
        from monitoring.weather import fires as f
        from unittest.mock import patch
        with patch.object(f, "fetch") as send, patch.object(f, "cached", side_effect=lambda k, t, make: make()):
            send.return_value.text = "confidence,latitude,longitude,frp\nl,3,4,9\nh,1,2,3\nn,1.01,2.01,5.5\n"
            self.assertEqual(f.live_fires({})["rows"], [[2, 1, 5.5, 2]])


class MonitoringWeatherRadarTests(unittest.TestCase):
    def test_radar(self):
        from monitoring.weather import radar as r
        from unittest.mock import patch
        with patch.object(r, "fetch") as send, patch.object(r, "cached", side_effect=lambda k, t, make: make()):
            send.return_value.json.return_value = {"host": "site", "radar": {"past": [{}, {"path": "/latest", "time": 15}]}}
            self.assertEqual(r.live_radar({}), {"ts": 15, "tiles": "site/latest/256/{z}/{x}/{y}/2/1_1.png"})


class MonitoringSpaceOrbitsTests(unittest.TestCase):
    def test_orbits(self):
        from monitoring.space import orbits as o
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from unittest.mock import patch
        from fastapi import HTTPException
        import os
        with TemporaryDirectory() as temp, patch.object(o, "SET_DIR", temp), patch.dict(o.ERRORS), \
             patch.object(o, "fetch") as send, patch.object(o, "cached", side_effect=lambda k, t, make: make()):
            with self.assertRaises(HTTPException):
                o.live_sats({"group": "unknown"})
            send.return_value.text = "Example\n1 a\n2 b\nbad"
            one = o.live_sats({})
            self.assertEqual(one["tle"], [["Example", "1 a", "2 b"]])
            self.assertEqual(o.live_sats({}), one)
            send.assert_called_once()
            os.utime(Path(temp, "tle_stations.json"), (0, 0))
            send.return_value.text = ""
            self.assertEqual(o.live_sats({}), dict(one, old=True))


class MonitoringSpaceScheduleTests(unittest.TestCase):
    def test_schedule(self):
        from monitoring.space import schedule as s
        from unittest.mock import patch
        with patch.object(s, "fetch") as send, patch.object(s, "cached", side_effect=lambda k, t, make: make()):
            send.return_value.json.return_value = {"results": [{}, {"name": "Demo", "pad": {"latitude": 1, "longitude": 2},
                                                             "mission": {"description": "a" * 500}}]}
            row, = s.live_launches({})["rows"]
            self.assertEqual(row[:3], [2, 1, "Demo"])
            self.assertEqual(len(row[-1]), 300)
