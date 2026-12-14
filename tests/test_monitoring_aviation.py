import unittest


class MonitoringAviationAuthTests(unittest.TestCase):
    def test_auth(self):
        from monitoring.aviation import auth as a
        from unittest.mock import patch
        with patch.object(a, "conf", return_value=None) as conf, patch.object(a, "cached", side_effect=lambda k, t, fn: fn()), \
             patch.object(a.requests, "post") as send:
            self.assertIsNone(a._token())
            send.assert_not_called()
            conf.return_value = "sample"
            send.return_value.json.return_value = {"access_token": "sample-result"}
            self.assertEqual(a._token(), "sample-result")
            send.side_effect = RuntimeError()
            self.assertIsNone(a._token())


class MonitoringAviationPacingTests(unittest.TestCase):
    def test_pacing(self):
        from monitoring.aviation import pacing as p
        from unittest.mock import patch
        with patch.dict(p.OPENSKY):
            self.assertEqual(p._pace(30, None), 900)
            for left, interval in [(None, 30), (2001, 30), (2000, 60), (800, 150), (200, 300)]:
                p.OPENSKY["left"] = left
                self.assertEqual(p._pace(30, True), interval)


class MonitoringAviationSourceTests(unittest.TestCase):
    def test_source(self):
        from monitoring.aviation import source as s
        from unittest.mock import patch
        with patch.object(s, "_token", return_value=None), patch.object(s, "fetch") as get, patch.dict(s.OPENSKY):
            get.return_value.headers = {}
            get.return_value.json.return_value = {"time": 10, "states": []}
            self.assertEqual(s._opensky(), ([], 10))


class MonitoringAviationOverviewTests(unittest.TestCase):
    def test_overview(self):
        from monitoring.aviation import overview as o
        from unittest.mock import patch
        with patch.object(o, "_token", return_value=None) as token, patch.object(o, "_opensky", return_value=([], 1)), \
             patch.object(o, "cached", side_effect=lambda k, t, fn: fn()), patch.object(o, "_pace", return_value=55):
            data = o.live_world({})
            self.assertEqual((data["source"], data["ts"], data["limit"], data["every"]), ("OpenSky", 1, 12, 55))
            token.return_value = "dummy"
            self.assertEqual(o.live_world({})["limit"], 30)


class MonitoringAviationRowsTests(unittest.TestCase):
    def test_rows(self):
        from monitoring.aviation import rows as r
        from unittest.mock import patch
        with patch.object(r, "sanctions", return_value={}):
            self.assertEqual(r._ac_rows([]), [])
        self.assertIsInstance(r.SANC_SEEN, dict)


class MonitoringAviationLayersTests(unittest.TestCase):
    def test_layers(self):
        from monitoring.aviation import layers
        from monitoring.aviation.overview import AC_COLS
        from atlas import LIVE
        self.assertIs(LIVE["flights"], layers.live_flights)
        self.assertIn(layers.live_mil, LIVE.values())
        self.assertIs(layers.AC_COLS, AC_COLS)


class MonitoringAviationAirportsTests(unittest.TestCase):
    def test_airports(self):
        from monitoring.aviation import airports as a
        from unittest.mock import patch
        airports = [[1.15, 2, "", "", "XYZ"], [1.01, 2, "", "", "ABC"]]
        with patch.object(a, "read_set", return_value={"rows": airports}), patch.object(a, "cached", side_effect=lambda k, t, fn: fn()):
            self.assertEqual(a._near_airport(1, 2), "ABC")
            self.assertEqual(a._near_airport(7, 6), "")


class MonitoringAviationLegsTests(unittest.TestCase):
    def test_legs(self):
        from monitoring.aviation import legs as l
        from fastapi import HTTPException
        from unittest.mock import patch
        with patch.object(l, "_trace_day", return_value=[]), patch.object(l, "cached", side_effect=lambda k, t, fn: fn()):
            self.assertEqual(l.past_legs("sample"), [])
        with patch.object(l, "past_legs", return_value=[{"start": 1, "end": 5, "path": [1]}]):
            with self.assertRaises(HTTPException):
                l.live_track({})
            self.assertEqual(l.live_track({"hex": "a", "time": 5}), {"track": [1]})
            self.assertEqual(l.live_track({"hex": "a", "time": 6}), {"track": []})


class MonitoringAviationDetailsTests(unittest.TestCase):
    def test_details(self):
        from monitoring.aviation import details as d
        from unittest.mock import patch
        with patch.object(d, "cached", return_value={"fixture": 1}) as memo:
            self.assertEqual(d.live_flight({}), {"fixture": 1})
            self.assertEqual(memo.call_count, 1)


class MonitoringAviationSummaryTests(unittest.TestCase):
    def test_summary(self):
        from monitoring.aviation import summary as s
        from unittest.mock import patch
        with patch.object(s, "live_world", return_value={"rows": [], "ts": 1, "every": 10}), \
             patch.object(s, "cached", side_effect=lambda k, t, fn: fn()), patch.object(s, "read_set", return_value={"rows": []}):
            data = s.live_hot_airports({})
            self.assertEqual((data["rows"], data["ts"], data["every"]), ([], 1, 60))


class MonitoringAviationRouteDataTests(unittest.TestCase):
    def test_route_data(self):
        from monitoring.aviation import route_data as m
        from unittest.mock import patch,Mock
        def reply(**kwargs):
            res=Mock(status_code=200)
            res.json.return_value={"response":kwargs}
            return res
        plane=reply(aircraft={"manufacturer":"Example","type":"T","registered_owner":"excluded"})
        route=reply(flightroute={"airline":{"name":"A"},"origin":{"name":"B","other":"excluded"}})
        with patch.object(m.requests,"get",side_effect=[plane,route,OSError("offline")]) as get:
            data=m.route_data("123abc","X")
            self.assertEqual(data["plane"]["manufacturer"],"Example")
            self.assertEqual(data["route"]["from"]["name"],"B")
            self.assertNotIn("excluded",str(data))
            self.assertEqual(m.route_data("","X"),{})
            self.assertEqual(get.call_count,3)


class MonitoringAviationCurrentPathTests(unittest.TestCase):
    def test_current_path(self):
        from monitoring.aviation import current_path as m
        from unittest.mock import patch,Mock
        reply=Mock(status_code=200)
        reply.json.return_value={"path":[[1,2.123456,3.123456]]*601+[[2,None,2]]}
        with patch.object(m,"_token",return_value=""),patch.object(m.requests,"get",return_value=reply) as get:
            self.assertEqual(m.current_path("123abc"),[[3.1235,2.1235]]*600)
            self.assertNotIn("Authorization",get.call_args.kwargs["headers"])
            reply.status_code=503
            self.assertEqual(m.current_path("123abc"),[])


class MonitoringAviationPhotosTests(unittest.TestCase):
    def test_photos(self):
        from monitoring.aviation import photos as m
        from unittest.mock import patch,Mock
        reply=Mock(status_code=200)
        reply.json.return_value={"data":[{},{"image":"x","link":"y","photographer":"credit"}]}
        with patch.object(m.requests,"get",return_value=reply) as get:
            self.assertEqual(m.photo_list("123abc"),[{"img":"x","link":"y","by":"credit"}])
            self.assertEqual(get.call_args.kwargs["params"],{"m":"123ABC","n":6})
            reply.status_code=404
            self.assertEqual(m.photo_list("123abc"),[])


class MonitoringAviationRegistrationTests(unittest.TestCase):
    def test_registration(self):
        from monitoring.aviation import registration as m
        from unittest.mock import patch,Mock
        reply=Mock(status_code=200)
        reply.json.return_value={"Type":"T","Manufacturer":"M","RegisteredOwner":"excluded","OperatorFlagCode":"A"}
        with patch.object(m.requests,"get",return_value=reply):
            self.assertEqual(m.registration_details("123abc"),{"maker":"M","type":"T","code":None,"reg":None,"operator":"A"})
            reply.status_code=404
            self.assertFalse(any(m.registration_details("123abc").values()))


class FlightMapTests(unittest.TestCase):
    def test_alternate_response_and_failed_sources(self):
        from unittest.mock import Mock, patch
        from monitoring.aviation import rows

        response = Mock()
        response.json.return_value = {"aircraft": [{"hex": "example", "lat": 2., "lon": 1.}, {"hex": "other"}]}
        with patch.object(rows, "cached", side_effect=lambda key, ttl, fn: fn()), \
                patch.object(rows, "sanctions", return_value={}), \
                patch.object(rows, "fetch", side_effect=[TimeoutError, response, OSError("untrusted"), TimeoutError]) as read:
            label, found = rows._circle(1.1, 2.2, 40)
            self.assertEqual([v[6] for v in found], ["example"])
            self.assertTrue(label)
            with self.assertRaises(RuntimeError) as failure:
                rows._circle(1.1, 2.2, 40, flip=True)
            self.assertNotIn("untrusted", str(failure.exception))
            self.assertEqual(read.call_count, 4)

    def test_merge_rows_and_wide_view_fallback(self):
        from unittest.mock import patch
        from monitoring.aviation import layers
        row = [1, 2, 0, 0, 0, "", "example"]
        with patch.object(layers, "_token", return_value=""), \
                patch.object(layers, "_circle", return_value=("example", [row])) as circle, \
                patch.object(layers, "live_world", return_value={"rows": []}) as world:
            result = layers.live_flights({"w": 0, "s": 0, "e": 10, "n": 1})
            self.assertEqual(circle.call_count, 2)
            self.assertEqual(result["rows"], [row])
            self.assertEqual(layers.live_flights({"w": 1, "s": 0, "e": -1, "n": 1}), {"rows": []})
            world.assert_called_once()
        with patch.object(layers, "_token", return_value="fixture"), \
                patch.object(layers, "_pace", return_value=20), \
                patch.object(layers, "cached", side_effect=lambda key, ttl, fn: fn()), \
                patch.object(layers, "_opensky", return_value=([row], 5)):
            found = layers.live_flights({"w": 0, "s": 0, "e": 20, "n": 20})
        self.assertEqual((found["rows"], found["ts"], found["every"]), ([row], 5, 20))

    def test_empty_remote_data_and_missing_ids(self):
        from unittest.mock import Mock, patch
        from monitoring.aviation import source, layers
        response = Mock(headers={})
        response.json.return_value = {"time": 100, "states": [[None, "", "", 95, None, 1, 2, 0, False] + [0] * 6]}
        with patch.object(source, "_token", return_value=""), patch.object(source, "fetch", return_value=response):
            rows, when = source._opensky()
        self.assertEqual(when, 100)
        self.assertEqual(rows[0][-1], 5)
        with patch.object(layers, "cached", side_effect=lambda key, ttl, fn: fn()), \
                patch.object(layers, "fetch", side_effect=TimeoutError), \
                patch.object(layers, "live_world", return_value={"rows": []}):
            with self.assertRaises(RuntimeError):
                layers.live_mil({})
