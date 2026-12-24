"""All storage goes to disposable, isolated test directories."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from public_sources import archive, storage, service
from public_sources.errors import SourceError
from public_sources.limits import Budget


def fixture(n=1, value=1):
    return dict(service="statcan", card="C76-02", caption="Test", retrieved="2025-12-10T00:00:00+00:00",
                series=dict(id="v2062815", unit="%", frequency="M"),
                records=[{"date":f"2025-{i:02d}-01", "title":"메타자료", "key":str(i), "value":value,
                          "fields":{"관측값":str(value)}} for i in range(1,n+1)])


class RetentionTests(TestCase):
    def setUp(self):
        td = TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.db = Path(td.name) / "new" / "index.sqlite3"
        self.enterContext(patch.object(storage,"path", return_value=self.db))

    def test_no_storage_on_browse_or_free_text(self):
        self.assertEqual(archive.index(), {"collections":[]})
        for name, query in [("companies","Example"), ("vector","123"), ("places","City"),
                            ("datagov","public"), ("gazette","bad"), ("statcan",{})]:
            with self.assertRaisesRegex(SourceError, "input"):
                archive.store(name, query, fixture())
        self.assertFalse(self.db.parent.exists())

    def test_dedup_revision_and_pruning(self):
        args = ("statcan","2062815")
        with patch.object(archive,"KEEP_VALUES", 3):
            archive.store(*args, fixture(4))
            archive.store(*args, fixture(4))
            self.assertEqual(archive.index()["collections"][0]["revisions"],0)
            archive.store(*args, fixture(3,5))
        data = archive.load(*args)
        self.assertEqual([row["key"] for row in data["records"]],["4","3","2"])
        self.assertEqual(data["records"][1]["fields"]["직전 기록"],"1")
        self.assertEqual(archive.index()["collections"][0]["revisions"],2)
        incompatible = fixture()
        incompatible["series"]["unit"]="index"
        with self.assertRaisesRegex(SourceError, "format"):
            archive.store(*args,incompatible)
        self.assertEqual(archive.load(*args)["series"]["unit"],"%")

    def test_explicit_removal_only(self):
        args=("statcan","2062815")
        archive.store(*args, fixture())
        with self.assertRaisesRegex(SourceError,"input"):
            archive.remove(*args,False)
        self.assertEqual(len(archive.index()["collections"]),1)
        self.assertTrue(archive.remove(*args,"remove-local-copy")["removed"])
        with self.assertRaisesRegex(SourceError,"missing"):
            archive.load(*args)
        with storage.connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM entry").fetchone()[0],0)

    def test_weekly_issues_are_independent_of_news_filters(self):
        feed = b"""<rss><channel><item><title>Canada Gazette - Part I</title>
        <link>https://gazette.gc.ca/rp-pr/p1/2019/2019-01-05/html/index-eng.html</link>
        <pubDate>Sat, 05 Jan 2019 14:00:00 -0500</pubDate></item></channel></rss>"""
        with patch("public_sources.gazette.fetch",return_value=feed), patch.object(service,"budget",Budget()):
            service.lookup("gazette","p1")
        self.assertTrue(archive.load("gazette","p1")["records"][0]["date"].startswith("2019"))
        with self.assertRaisesRegex(SourceError,"missing"):
            archive.load("gazette","p2")
