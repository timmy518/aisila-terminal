import unittest


class SocialHostsTests(unittest.TestCase):
    def test_hosts(self):
        from social.hosts import _social_host, _host_val
        table = {"example.test": 2}
        self.assertEqual(_host_val(table, _social_host("https" + "://A.Example.Test/"), 1), 2)
        self.assertEqual(_host_val(table, "notexample.test", 1), 1)


class SocialFetcherTests(unittest.TestCase):
    def test_fetcher(self):
        from social import fetcher as f
        from unittest.mock import patch
        feed = ("test", f.BSKY + "name", "en", "test", 120)
        state = {"cond": {}, "error": "old", "items": [{"id": 1}]}
        with patch.dict(f.SOCIAL_STATE, {feed[1]: state}, clear=True), patch.object(f.SESSION, "get") as send, \
             patch.object(f.time, "time", return_value=10), patch.object(f, "_social_posts", side_effect=f.SocialNoAuth):
            for code, expected in [(304, 130), (400, 21610), (200, 86410)]:
                send.return_value.status_code = code
                f._fetch_social(feed)
                self.assertEqual(state["next"], expected)
                if code == 304:
                    self.assertIsNone(state["error"])
            self.assertEqual(state["items"], [])
            import main
            if len(main.app.routes) == 81:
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


class SocialRoutesTests(unittest.TestCase):
    def test_routes(self):
        from social import routes as r
        from unittest.mock import patch
        item = {"grp": "info", "plat": "bsky", "title": "A", "src": "test", "lang": "en"}
        with patch.object(r.SOCIAL, "get", return_value=[item, dict(item, title="B"), dict(item, plat="rss")]), \
             patch.object(r, "_tr_configured", return_value=["apps-script"]), patch.object(r, "settings", return_value={}), \
             patch("social.display.translations_for", return_value={"A": "가"}) as translate, patch.object(r, "_tr_ready", return_value=[]):
            result = r.get_social(grp="info", plat="bsky", tr=1)
            self.assertEqual([row.get("ko") for row in result["items"]], ["가", None])
            self.assertEqual(result["counts"]["matched"], 2)
            self.assertEqual(result["counts"]["total"], 3)
            translate.assert_called_once_with(["A"])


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


class SocialSearchTests(unittest.TestCase):
    def test_search(self):
        from social import search as m
        from unittest.mock import patch
        a={"grp":"a","plat":"rss","title":"title","src":"source"}
        b=dict(a,plat="other")
        c=dict(a,grp="b")
        with patch.object(m,"_tr_cache",return_value={"title":"제목"}) as tr:
            self.assertEqual(m.select_posts([a,b,c],"a,b","rss","제목",0),([a,c],[a]))
            self.assertEqual(m.select_posts([a,b],"","rss","SOURCE",1),([a],[a]))
            self.assertEqual(tr.call_count,2)
            self.assertEqual(len(m.select_posts([a]*1040,"","","",1200)[1]),1000)
            self.assertEqual(tr.call_count,2)


class SocialCountsTests(unittest.TestCase):
    def test_counts(self):
        from social import counts as m
        from unittest.mock import patch
        feeds=[("A","a"),("B","b"),("C","c")]
        states={"a":{"items":[1]},"b":{"error":"timeout: detail"}}
        items=[{"grp":"x","plat":"rss"},{"grp":"y"},{"grp":"x","plat":"rss"}]
        with patch.object(m,"FEEDS_SOCIAL",feeds),patch.dict(m.SOCIAL_STATE,states,clear=True),patch.object(m,"social_plat",return_value="rss"):
            counts=m.post_counts(items,items[:1])
            self.assertEqual([counts[k] for k in ("accounts","with_posts","errors","total","matched")],[3,1,1,3,1])
            self.assertEqual(counts["by_grp"],{"x":2,"y":1})
            self.assertEqual(counts["by_plat"],{"rss":2,"":1})
            self.assertEqual(counts["error_kinds"],{"rss timeout":1})


class SocialThrottleReportTests(unittest.TestCase):
    def test_throttle_report(self):
        from social import throttle_report as m
        from unittest.mock import patch
        with patch.dict(m.SOCIAL_GAP_NOW,{"a":1.0},clear=True),patch.dict(m.SOCIAL_SEND_GAP,{"a":2.0},clear=True), \
             patch.dict(m.SOCIAL_PAUSE,{"b":1005.8},clear=True),patch.dict(m.SOCIAL_429,{"a":(3,400),"b":(2,401)},clear=True),patch.object(m.time,"time",return_value=1000):
            result=m.throttle_status()
            self.assertEqual(result["a"],{"gap":2.0,"paused_sec":0,"429_in_10min":0})
            self.assertEqual(result["b"],{"gap":0,"paused_sec":5,"429_in_10min":2})


class SocialDisplayTests(unittest.TestCase):
    def test_display(self):
        from social import display as m
        from unittest.mock import patch
        posts=[{"title":"가","lang":"ko"},{"title":"word","lang":"en"},{"title":"more","lang":"en"}]
        with patch.object(m,"translations_for",return_value={"more":"더"}) as lookup:
            rows,missing=m.display_posts(posts,2)
            lookup.assert_called_once_with(["word"])
            self.assertTrue(missing)
            self.assertEqual(rows,[posts[0],posts[1],dict(posts[2],ko="더")])
            self.assertFalse(m.display_posts(posts,-1)[1])
            lookup.assert_called_with([])
