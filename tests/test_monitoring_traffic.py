import unittest


class MonitoringTrafficNationalTests(unittest.TestCase):
    def test_national(self):
        from monitoring.traffic import national as n
        from unittest.mock import patch
        with patch.object(n.its_quota, "take") as take, patch.object(n.requests, "get") as get:
            get.return_value.status_code = 200
            self.assertIs(n.its("sample", "dummy", start=4), get.return_value)
            take.assert_called_once_with("map", "sample")
            self.assertEqual(get.call_args.kwargs["params"]["start"], 4)
            get.side_effect = RuntimeError("private")
            with self.assertRaises(RuntimeError) as failure:
                n.its("sample", "dummy")
            self.assertNotIn("private", str(failure.exception))
            take.side_effect = n.its_quota.QuotaStop("stop")
            with self.assertRaises(n.its_quota.QuotaStop):
                n.its("sample", "dummy")
            self.assertEqual(get.call_count, 2)


class MonitoringTrafficEventsTests(unittest.TestCase):
    def test_events(self):
        from monitoring.traffic import events as e
        from unittest.mock import patch
        with patch.object(e, "cached", side_effect=lambda key, ttl, fn: fn()), patch.object(e, "its") as send:
            rows = [{"name": "test"}]
            for response in [{"body": {"items": rows}}, {"response": {"body": {"data": {"item": rows[0]}}}}]:
                send.return_value.json.return_value = response
                self.assertEqual(e.its_events("dummy"), rows)
            send.return_value.json.side_effect = ValueError()
            send.return_value.content = b"<items><item><name>test</name></item></items>"
            self.assertEqual(e.its_events("dummy"), rows)


class MonitoringTrafficMessagesTests(unittest.TestCase):
    def test_messages(self):
        from monitoring.traffic.messages import event_text
        self.assertEqual(event_text("알림", "도로"), ("", "", "", "알림"))
        self.assertEqual(event_text("<작업>::도로::가::나::2차로::안내", "도로"),
                         ("작업", "도로", "2차로", "가 → 나 · 안내"))
        self.assertEqual(event_text("<작업>::가::나", ""), ("작업", "", "", "가 나"))


class MonitoringTrafficRowsTests(unittest.TestCase):
    def test_rows(self):
        from monitoring.traffic.rows import incident_rows, INCIDENT_COLS
        from datetime import datetime, timezone, timedelta
        now = datetime(2026, 1, 8, 11, tzinfo=timezone(timedelta(hours=9))).timestamp()
        good = dict(coordX=127, coordY=37.5, startDate="20260108103000", roadName=" 예시  도로 ",
                    eventType="교통사고", message="사고", roadDrcType="기점")
        items = [good, dict(good, coordX=None), dict(good, coordY=40), dict(good, endDate="20260108105000"),
                 dict(good, message="포트홀"), dict(good, eventType="공사"), dict(good, startDate="20251101000000", endDate="20260107120000")]
        acc, = incident_rows(items, True, now)
        work, = incident_rows(items, False, now)
        self.assertEqual(len(acc), len(INCIDENT_COLS))
        self.assertEqual(acc[3:6], ["교통사고", "예시 도로", "기점 방향"])
        self.assertEqual(work[3], "공사")


class MonitoringTrafficLayersTests(unittest.TestCase):
    def test_layers(self):
        from monitoring.traffic import layers as l
        from unittest.mock import patch
        with patch.object(l, "conf", return_value=None) as conf, patch.object(l, "its_events", return_value=[1]) as get, \
             patch.object(l, "incident_rows", return_value=[]) as rows:
            self.assertEqual(l.live_incidents_kr({})["need"], "its_kr_key")
            get.assert_not_called()
            conf.return_value = "dummy"
            l.live_incidents_kr({})
            l.live_roadworks_kr({})
            self.assertEqual([c.args for c in rows.call_args_list], [([1], True), ([1], False)])


class MonitoringTrafficFeedsTests(unittest.TestCase):
    def test_feeds(self):
        from monitoring.traffic import feeds as f
        from unittest.mock import patch, Mock
        with patch.object(f, "conf", return_value=None) as conf:
            self.assertEqual(f.live_disaster_kr({})["rows"], [])
            self.assertEqual(f.live_hazmat_kr({})["need"], "its_kr_key")
            conf.return_value = "dummy"
            with self.assertRaisesRegex(RuntimeError, "offline"):
                f._its_layer([], Mock(side_effect=f.its_feeds.FeedError("offline")))


class MonitoringTrafficUsageTests(unittest.TestCase):
    def test_usage(self):
        from monitoring.traffic import usage as u
        from unittest.mock import patch
        with patch.object(u.its_feeds, "status", return_value={"feed": 2}), patch.object(u.its_quota, "status", return_value={"left": 4}):
            self.assertEqual(u.get_its_usage(), {"left": 4, "feed": 2})


class MonitoringTrafficCategoriesTests(unittest.TestCase):
    def test_categories(self):
        from monitoring.traffic.categories import acc_kind
        self.assertEqual(acc_kind("A04", "사고"), "공사")
        self.assertEqual(acc_kind("", "추돌 사고"), "교통사고")
        self.assertEqual(acc_kind("OTHER", ""), "OTHER")
        self.assertEqual(acc_kind("", ""), "돌발")
