import unittest

from edition import PUBLIC


class SocialHostsTests(unittest.TestCase):
    def test_hosts(self):
        from social.hosts import _social_host, _host_val
        table = {"example.test": 2}
        self.assertEqual(_host_val(table, _social_host("https" + "://A.Example.Test/"), 1), 2)
        self.assertEqual(_host_val(table, "notexample.test", 1), 1)


class SocialFetcherTests(unittest.TestCase):
    def test_fetcher(self):
        from social import fetcher as f, request
        from social.platforms import BSKY
        from unittest.mock import patch
        feed = ("test", BSKY + "name", "en", "test", 120)
        state = {"cond": {}, "error": "old", "items": [{"id": 1}]}
        with patch.dict(f.SOCIAL_STATE, {feed[1]: state}, clear=True), patch.object(request.SESSION, "get") as send, \
             patch.object(f.time, "time", return_value=10), patch.object(f, "_social_posts", side_effect=f.SocialNoAuth):
            for code, expected in [(304, 130), (400, 21610), (200, 86410)]:
                send.return_value.status_code = code
                f._fetch_social(feed)
                self.assertEqual(state["next"], expected)
                if code == 304:
                    self.assertIsNone(state["error"])
            self.assertEqual(state["items"], [])
            if PUBLIC:
                send.reset_mock()
                f._fetch_social(("test", f.TG + "example", "en", "test", 120))
                send.assert_not_called()


class SocialServiceTests(unittest.TestCase):
    def test_service(self):
        from social import service as s
        from unittest.mock import patch
        states = {"a": {"items": [{"id": 1, "ts": 1}, {"id": 2, "ts": 3}], "next": 50},
                  "b": {"items": [{"id": 1, "ts": 5}], "next": 50}}
        with patch.dict(s.SOCIAL_STATE, states, clear=True), patch.object(s.time, "time", return_value=20), \
             patch.object(s, "FEEDS_SOCIAL", [("a", "a", "en", "osint", 60)]), patch.object(s.SOCIAL_POOL, "submit") as submit:
            self.assertEqual(s.load_social(), [{"id": 1, "ts": 5}, {"id": 2, "ts": 3}])
            submit.assert_not_called()


class SocialFetchPolicyTests(unittest.TestCase):
    def test_fetch_policy(self):
        from social import fetch_policy as m
        self.assertEqual((m.SOCIAL_MAX_AGE,m.SOCIAL_NOAUTH_REST,m.SOCIAL_BSKY_GONE_REST),(48*3600,86400,6*3600))
        url="https"+"://example.org"
        self.assertTrue(m.RE_ONLY_LINKS.fullmatch(url+" "+url))
        self.assertFalse(m.RE_ONLY_LINKS.fullmatch(url+" test"))


class SocialRequestTests(unittest.TestCase):
    def test_request(self):
        from social import request as m
        from unittest.mock import patch
        with patch.dict(m.BSKY_DID,{"test":"sample"}),patch.object(m.SESSION,"get") as get:
            state={"cond":{"If-None-Match":"a"}}
            self.assertIs(m.request_posts(m.BSKY+"test/rss",state),get.return_value)
            self.assertEqual(get.call_args.kwargs["params"]["actor"],"sample")
            self.assertNotIn("headers",get.call_args.kwargs)
            self.assertIs(m.request_posts("sample",state),get.return_value)
            get.assert_called_with("sample",headers=state["cond"],timeout=8)


class SocialResponseTests(unittest.TestCase):
    def test_response(self):
        from social import response as m
        from unittest.mock import patch,Mock
        state={"error":"old"}
        res=Mock(status_code=304,headers={"Retry-After":"2"})
        self.assertTrue(m.handled_response(res,"x",state,100,60))
        self.assertEqual(state,{"next":160,"error":None})
        with patch.object(m,"_social_throttle",return_value=200) as pause:
            res.status_code=429
            self.assertTrue(m.handled_response(res,"x",state,100,60))
            self.assertEqual(state["next"],200)
            pause.assert_called_once_with("x","2")
        for code,delay in [(400,21600),(401,1800),(403,1800)]:
            res.status_code=code
            self.assertTrue(m.handled_response(res,m.BSKY+"test/rss",state,100,60))
            self.assertEqual(state["next"],100+delay)
        res.status_code=200
        self.assertFalse(m.handled_response(res,"x",state,100,60))


class SocialRecordsTests(unittest.TestCase):
    def test_records(self):
        from social.records import post_records
        url="https"+"://example.org/"
        ts="2025-01-01T00:00:00Z"
        posts=[("title"*100,url,ts),("@sample xx",url,ts),(url,url,ts),("old",url,"2024-01-01T00:00:00Z"),("bad","other",ts),("late",url,"2026-01-01T00:00:00Z")]
        row,=post_records(posts,"name",url,"en","sample",1735689600)
        self.assertEqual((len(row["title"]),row["plat"],row["ts"]),(400,"rss",1735689600))


class SocialRequestBoundaryTests(unittest.TestCase):
    def test_only_request_module_owns_the_session(self):
        from social import fetcher, request, visibility
        self.assertIs(fetcher.request_posts, request.request_posts)
        self.assertIs(fetcher.SocialNoAuth, visibility.SocialNoAuth)
        self.assertNotIn("SESSION", vars(fetcher))
