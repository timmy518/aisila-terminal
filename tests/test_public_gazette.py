"""Offline RSS and authenticated, explicit lookup contract."""
import json
from unittest import TestCase
from unittest.mock import patch
from fastapi.testclient import TestClient

import auth
import main
from public_sources import gazette, service
from public_sources.errors import SourceError
from public_sources.limits import Budget

ITEM = """<item><title>Canada Gazette - Part I, number 1</title>
<link>https://gazette.gc.ca/rp-pr/p1/2026/2026-01-03/html/index-eng.html</link>
<pubDate>Sat, 03 Jan 2026 14:00:00 -0500</pubDate>
<description>untrusted original body</description></item>"""


def rss(body):
    return ("<rss><channel>" + body + "</channel></rss>").encode()


class GazetteTests(TestCase):
    def test_parts_dates_filter_and_dedup(self):
        items = gazette.parse_feed(rss(ITEM*2 + ITEM.replace("gazette.gc.ca","example.org")
                                      + ITEM.replace("/p1/", "/p2/")), "p1")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["date"], "2026-01-03T19:00:00+00:00")
        self.assertNotIn("untrusted", json.dumps(items))
        version = ITEM.replace("/p1/", "/p3/").replace("index-eng.html", "g3-001.pdf")
        self.assertEqual(gazette.parse_feed(rss(version), "en-ls")[0]["fields"]["형식"], "PDF")
        self.assertEqual(gazette.parse_feed(rss(""), "p2"), [])

    def test_unknown_date_sorts_after_valid_issues(self):
        bad = ITEM.replace("Jan", "number").replace("index-eng", "invalid-date")
        items = gazette.parse_feed(rss(bad + ITEM), "p1")
        self.assertEqual(len(items), 2)
        self.assertEqual(items[1]["date"], "")
        self.assertIn("확인 필요", items[1]["fields"]["발행일"])

    def test_invalid_xml_and_redirect_urls(self):
        for body in [b"<!doctype item>"+rss(ITEM), b'<!DOCTYPE x [<!ENTITY v "test">]>'+rss(ITEM),
                     rss(ITEM.replace("/p1/", "/p1/../p1/")), b"<html/>", b"\x00", rss(ITEM.replace("https", "http"))]:
            with self.assertRaisesRegex(SourceError, "format"):
                gazette.parse_feed(body, "p1")
        with self.assertRaisesRegex(SourceError, "input"):
            gazette.lookup("https://example.org/", "")

    def test_access_control_and_catalogue(self):
        client = TestClient(main.app, follow_redirects=False)
        self.addCleanup(client.close)
        path = "/api/mkt/osint/"
        body = {"service":"gazette","query":"p1"}
        with patch.object(gazette, "fetch", return_value=rss(ITEM)) as download, patch.object(service, "budget", Budget()):
            self.assertEqual(client.post(path+"lookup",json=body).status_code, 401)
            self.assertEqual(client.get(path+"services").status_code, 401)
            client.headers["X-Api-Token"] = auth._api_token()
            self.assertTrue(any(s["name"]=="gazette" and s["ready"] for s in client.get(path+"services").json()["services"]))
            self.assertEqual(client.post(path+"lookup",json=body).status_code, 403)
            client.headers["X-AISiLa-Source"] = "1"
            for extras in [{"Origin":"https://somewhere.invalid"}, {"Sec-Fetch-Site":"cross-site"},
                           {"Origin":"null"}, {"Content-Type":"text/plain"}]:
                self.assertEqual(client.post(path+"lookup", json=body, headers=extras).status_code, 403)
            for invalid in [[], {**body,"query":"x"*1300}, {**body,"query":"http://example.org/"},
                            {**body,"query":[]}, {**body,"secret":"test"}]:
                self.assertEqual(client.post(path+"lookup", json=invalid).status_code, 400)
            self.assertEqual(client.post(path+"lookup", json={"service":"?", "query":"p1"}).status_code,404)
            download.assert_not_called()
            good = client.post(path+"lookup", json=body)
            self.assertEqual(good.status_code, 200)
            self.assertIn("no-store",good.headers["cache-control"])
            self.assertEqual(good.json()["card"], "C76-03")
            self.assertEqual(len(good.json()["records"]), 1)
            self.assertEqual(client.post(path+"lookup",json=body).status_code,429)
            download.assert_called_once_with("gazette","/rss/p1-eng.xml")

    def test_upstream_failure_does_not_escape(self):
        client = TestClient(main.app, headers={"X-Api-Token":auth._api_token(), "X-AISiLa-Source":"1"})
        self.addCleanup(client.close)
        with patch.object(gazette, "fetch", side_effect=RuntimeError("sensitive")), patch.object(service, "budget", Budget()):
            r = client.post("/api/mkt/osint/lookup", json={"service":"gazette","query":"p2"})
            self.assertEqual(r.status_code,502)
            self.assertNotIn("sensitive", r.text)
