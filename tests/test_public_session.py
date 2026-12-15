"""Run the authenticated source workspace from initial browse through an isolated refresh and removal."""
from pathlib import Path
from tempfile import TemporaryDirectory
import time
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient
import auth
import main
from public_sources import gazette, service, storage, refresh
from public_sources.limits import Budget

PATH = "/api/mkt/osint/"
ISSUE = """<rss><channel><item><title>Canada Gazette - Part I</title>
<link>https://gazette.gc.ca/rp-pr/p1/2019/2019-01-05/html/index-eng.html</link>
<pubDate>Sat, 05 Jan 2019 12:00:00 GMT</pubDate></item></channel></rss>"""


class WorkspaceLifecycleTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name)/"osint.sqlite3"
        self.enterContext(patch.object(storage, "path", return_value=self.file))
        self.c = TestClient(main.app, follow_redirects=False)
        self.addCleanup(self.c.close)

    def test_every_source_route_requires_login(self):
        methods = [(route.path, m) for route in main.app.routes if route.path.startswith(PATH)
                   for m in route.methods]
        self.assertEqual(len(methods),9)
        with patch.object(service, "lookup") as read:
            for path, method in methods:
                res=self.c.request(method,path)
                self.assertEqual(res.status_code,401,(method,path))
            read.assert_not_called()
        self.assertFalse(self.file.exists())

    def test_lookup_schedule_refresh_stop_and_erase(self):
        self.c.headers.update({"X-Api-Token":auth._api_token(),"X-AISiLa-Source":"1",
                               "Origin":"http://testserver"})
        now=[int(time.time())]
        key={"service":"gazette","query":"p1"}

        def post(endpoint, payload, status=200):
            response=self.c.post(PATH+endpoint,json=payload)
            self.assertEqual(response.status_code,status,(endpoint,response.status_code))
            self.assertIn("no-store",response.headers["cache-control"])
            return response.json()

        with patch("public_sources.subscriptions.time",side_effect=lambda:now[0]), \
                patch.object(gazette,"fetch",return_value=ISSUE.encode()) as fetch, \
                patch.object(service,"budget",Budget(clock=lambda:now[0])):
            self.assertEqual(post("collections",{})["collections"],[])
            self.assertEqual(post("plans",{})["items"],[])
            self.assertFalse(refresh.tick())
            self.assertFalse(self.file.exists())
            self.assertEqual(len(post("lookup",key)["records"]),1)
            post("schedule",dict(key,hours=6))
            self.assertEqual(len(post("plans",{})["items"]),1)
            self.assertFalse(refresh.tick())
            self.assertEqual(fetch.call_count,1)
            erase=dict(key,confirm="remove-local-copy")
            post("remove",erase,409)
            now[0]+=6*3600
            self.assertTrue(refresh.tick())
            self.assertEqual(fetch.call_count,2)
            self.assertEqual(len(post("archive",key)["records"]),1)
            self.assertEqual(post("collections",{})["collections"][0]["revisions"],0)
            post("schedule",dict(key,hours=0))
            self.assertTrue(post("remove",erase)["removed"])
            self.assertEqual(post("collections",{})["collections"],[])
            self.assertFalse(refresh.tick())
            self.assertEqual(fetch.call_count,2)
