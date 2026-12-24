from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest import TestCase
from unittest.mock import patch

from public_sources import archive, refresh, service, storage, subscriptions as sub
from public_sources.errors import SourceError
from public_sources.limits import Budget


class PlanTests(TestCase):
    def setUp(self):
        td = TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.db = Path(td.name) / "new" / "index.sqlite3"
        self.enterContext(patch.object(storage,"path",return_value=self.db))
        self.clock = self.enterContext(patch.object(sub,"time",return_value=100))
        self.key=("gazette","p1")
        self.enterContext(patch.object(service,"budget", Budget()))

    def test_no_default_or_arbitrary_network_jobs(self):
        import main
        self.assertIn("public-source-refresh",main.workers._jobs)
        stop=Event()
        stop.set()
        with patch.object(service,"lookup") as fetch:
            refresh.run(stop)
            self.assertFalse(refresh.tick())
            fetch.assert_not_called()
        self.assertEqual(sub.plans()["items"],[])
        for args in [("companies","Sample",6), ("vector","123",24),("gazette","bad",24),
                     ("gazette","p1",True),("gazette","p1",1),("statcan","2062815",6.0)]:
            with self.assertRaisesRegex(SourceError,"input"):
                sub.configure(*args)
        self.assertFalse(self.db.exists())

    def test_one_lease_manual_and_scheduled_isolation(self):
        sub.configure(*self.key,6)
        self.assertIsNone(sub.claim())
        self.clock.return_value=21700
        task=sub.claim()
        self.assertEqual(task[:2],self.key)
        self.assertIsNone(sub.claim())
        self.assertNotIn(task[2],str(sub.plans()))
        with self.assertRaisesRegex(SourceError,"active"):
            archive.remove(*self.key, "remove-local-copy")
        sub.configure(*self.key,0)
        with patch("public_sources.gazette.fetch",return_value=b"<rss><channel/></rss>"):
            service.lookup(*self.key,lease=task[2])
        sub.finish(task[2])
        self.assertEqual(archive.index()["collections"],[])
        self.assertEqual(sub.plans()["items"],[])

    def test_backoff_and_recovery(self):
        sub.configure(*self.key,24)
        self.clock.return_value=86500
        with patch.object(service,"lookup",side_effect=SourceError("limit")):
            self.assertTrue(refresh.tick())
            self.assertFalse(refresh.tick())
        row = sub.plans()["items"][0]
        self.assertEqual((row["failures"],row["problem"],row["due"]),(1,"limit",87400))
        self.clock.return_value=87400
        with patch("public_sources.gazette.fetch",return_value=b"<rss><channel/></rss>"):
            self.assertTrue(refresh.tick())
        row = sub.plans()["items"][0]
        self.assertEqual(row["updated"],87400)
        self.assertEqual(row["due"],87400+86400)
        self.assertEqual(row["failures"],0)
        self.assertEqual(archive.index()["collections"][0]["service"],"gazette")

    def test_interrupted_job_can_be_recovered(self):
        sub.configure(*self.key,168)
        self.clock.return_value=604900
        old=sub.claim()
        self.clock.return_value+=301
        new=sub.claim()
        self.assertNotEqual(old[2],new[2])
        sub.finish(old[2],"limit")
        self.assertEqual(sub.plans()["items"][0]["failures"],0)
