import unittest

from edition import PUBLIC


class RegionalWeekTests(unittest.TestCase):
    def test_week(self):
        from regional import week as w
        from datetime import datetime, timedelta
        from unittest.mock import patch
        now = datetime(2025, 1, 1, 13, tzinfo=w.KST)
        def entry(impact, country, hours):
            return {"impact": impact, "country": country, "title": "test", "date": (now + timedelta(hours=hours)).isoformat()}
        events = [entry("Holiday", "GBP", 8), entry("High", "EUR", -1), entry("High", "EUR", -13),
                  entry("High", "USD", 3), entry("Low", "CHF", 1), entry("High", "GBP", 193)]
        with patch.object(w, "ff_events", return_value=events), patch.object(w, "datetime", wraps=datetime) as clock:
            clock.now.return_value = now
            rows = w.week_panel("eu")["rows"]
            self.assertEqual(len(rows), 2)
            self.assertTrue(rows[0]["name"].startswith("✓"))
            self.assertEqual(rows[1]["value"], "휴장")


class RegionalAuctionsTests(unittest.TestCase):
    def test_auctions(self):
        from regional import auctions as a
        from unittest.mock import patch
        from regional.memo import MEMO
        done = {"auctionDate": "2025-01-01", "securityType": "Bill", "term": "13-Week",
                "bidToCoverRatio": "2.7", "highDiscountRate": "4.2"}
        soon = {"offeringAmount": 5e9, "reopening": "Yes", "term": "2-Year", "auctionDate": "2025-02-01"}
        with patch.dict(MEMO, clear=True), patch.object(a, "get") as query:
            query.return_value.json.side_effect = [[{}, dict(done, term="8-Week")] + [done] * 20, [soon]]
            rows = a.us_auctions({})["rows"]
            self.assertEqual(len(rows), 15)
            self.assertEqual(rows[0]["value"], "$5B")
            self.assertIn("2년", rows[0]["name"])
            self.assertEqual((rows[1]["value"], rows[1]["cls"]), ("4.200%", "up"))


class RegionalCatalogTests(unittest.TestCase):
    def test_catalog(self):
        from regional.catalog import REGIONS
        self.assertEqual(list(REGIONS), ["us", "kr", "jp", "cn", "eu", "crypto"])
        def ids(region):
            return [panel[0] for panel in REGIONS[region]["panels"]]
        for name in REGIONS:
            self.assertEqual(len(ids(name)), len(set(ids(name))))
            self.assertTrue(all(callable(p[-1]) for p in REGIONS[name]["panels"]))
        self.assertEqual(ids("us"), ["auctions", "week"])
        live = not PUBLIC
        self.assertEqual("etf" in ids("crypto"), live)
        self.assertEqual("curve" in ids("cn"), live)
        self.assertEqual("cards" in ids("cn"), live)


class RegionalAssemblyTests(unittest.TestCase):
    def test_assembly(self):
        from regional import assembly as a
        from unittest.mock import patch
        def failed(ctx):
            raise RuntimeError("sample")
        def ok(ctx):
            return {"kind": "rows", "rows": []}
        spec = {"symbols": ["X"], "name": "test", "note": "", "panels": [("a", "A", 1, failed), ("b", "B", 2, ok)]}
        with patch.dict(a.REGIONS, test=spec), patch.dict(a.LAST_CTX), patch.object(a, "closes", return_value={"X": []}), patch("builtins.print"):
            panels = a.build("test")["panels"]
            self.assertEqual([row["kind"] for row in panels], ["error", "rows"])
            self.assertEqual(a.LAST_CTX["test"], {"px": {"X": []}})
            spec["panels"].pop()
            with self.assertRaises(RuntimeError):
                a.build("test")


class RegionalSnapshotsTests(unittest.TestCase):
    def test_snapshots(self):
        from regional import snapshots as s
        from unittest.mock import patch
        with patch.dict(s.CACHES, clear=True), patch.object(s, "Cache") as cache:
            cache.return_value.get.return_value = {"name": "sample"}
            self.assertEqual(s.snapshot("jp")[0], {"name": "sample"})
            s.snapshot("jp")
            s.snapshot("kr")
            self.assertEqual(cache.call_count, 2)
            self.assertEqual(set(s.CACHES), {"jp", "kr"})


class RegionalLiveTests(unittest.TestCase):
    def test_live(self):
        from regional import live as l
        from unittest.mock import patch, Mock
        for name, active, ttl in [("kr", True, 3), ("jp", True, 5), ("eu", False, 30)]:
            request = Mock(return_value={"open": active})
            with patch.dict(l.LIVE, clear=False), patch.dict(l.LAST_CTX, {name: {}}), \
                 patch.dict(l.LIVE_FN, {name: request}), patch.object(l.time, "time", return_value=500) as now:
                l.LIVE.pop(name, None)
                l.live_data(name, None)
                now.return_value = 500 + ttl - 0.01
                l.live_data(name, None)
                request.assert_called_once()
                now.return_value = 500 + ttl
                l.live_data(name, None)
                self.assertEqual(request.call_count, 2)


class RegionalRoutesTests(unittest.TestCase):
    def test_routes(self):
        from fastapi import HTTPException
        from unittest.mock import Mock, patch
        import regions
        for fn in (regions.get_region_live, regions.get_region):
            with self.assertRaises(HTTPException) as error:
                fn("invalid")
            self.assertEqual(error.exception.status_code, 404)
        with patch.object(regions, "snapshot", return_value=(None, Mock(error="failed"))):
            with self.assertRaises(HTTPException) as error:
                regions.get_region("jp")
            self.assertEqual(error.exception.status_code, 503)


class ScheduleFeedTests(unittest.TestCase):
    def test_regional_calendar_refresh_and_outage(self):
        from unittest.mock import Mock, patch
        from regional import memo, week
        first, second = Mock(), Mock()
        first.json.return_value = [{"title": "first"}]
        second.json.return_value = [{"title": "second"}]
        with patch.dict(memo.MEMO, {}, clear=True), patch.object(memo, "time") as clock, \
                patch.object(week, "get", side_effect=[TimeoutError, first, TimeoutError, second]) as read:
            clock.time.return_value = 100
            with self.assertRaises(TimeoutError):
                week.ff_events()
            self.assertEqual(week.ff_events(), first.json.return_value)
            clock.time.return_value = 1899
            self.assertEqual(week.ff_events(), first.json.return_value)
            self.assertEqual(read.call_count, 2)
            clock.time.return_value = 1900
            self.assertEqual(week.ff_events(), first.json.return_value)
            self.assertEqual(week.ff_events(), second.json.return_value)
            self.assertEqual(read.call_count, 4)

    def test_global_calendar_shape(self):
        from unittest.mock import patch
        from events.routes import CALENDAR, get_calendar
        events = [{"title": "A"}]
        with patch.object(CALENDAR, "get", side_effect=[None, events]):
            self.assertEqual(get_calendar(), {"events": []})
            self.assertEqual(get_calendar(), {"events": events})
