import unittest


class SocialPlatformsTests(unittest.TestCase):
    def test_platforms(self):
        from social.platforms import BSKY, TG, TRUTH
        from urllib.parse import urlparse
        self.assertEqual([urlparse(v).hostname for v in (BSKY, TG, TRUTH)], ["bsky.app", "t.me", "truthsocial.com"])


class SocialCatalogTests(unittest.TestCase):
    def test_catalog(self):
        from social.catalog import FEEDS_SOCIAL
        from social.platforms import BSKY, TG, TRUTH
        from pathlib import Path
        import main
        prefixes = [url for _, url, _, _, _ in FEEDS_SOCIAL]
        public = not (Path(main.__file__).parent / "atlas_data/jp_quake/points.json").exists()
        self.assertEqual(sum(s.startswith(BSKY) for s in prefixes), 447)
        self.assertEqual(sum(s.startswith(TRUTH) for s in prefixes), 3)
        self.assertEqual(sum(s.startswith(TG) for s in prefixes), 0 if public else 75)
        self.assertEqual(len(prefixes), 488 if public else 563)


class SocialTextTests(unittest.TestCase):
    def test_text(self):
        from social.text import _social_text
        self.assertEqual(_social_text("<a>A</a><br /> B &amp; C"), "A B & C")
        self.assertEqual(_social_text(None), "")


class SocialBlueskyTests(unittest.TestCase):
    def test_bluesky(self):
        from social.bluesky import _bsky_text, _bsky_handle
        from social.platforms import BSKY
        self.assertEqual(_bsky_handle(BSKY + "user/post/1"), "user")
        example = "가 abc..."
        uri = "sample.org/full"
        idx = {"byteStart": len("가 ".encode()), "byteEnd": len(example.encode())}
        data = {"text": example, "facets": [{"features": [{"$type": "facet#link", "uri": uri}], "index": idx}],
                "embed": {"$type": "app.bsky.embed.external", "external": {"uri": uri}}}
        self.assertEqual(_bsky_text(data), "가 " + uri)


class SocialIdentityTests(unittest.TestCase):
    def test_identity(self):
        import tempfile, json
        from unittest.mock import patch
        from pathlib import Path
        from social import identity as db
        with tempfile.TemporaryDirectory() as tmp, patch.dict(db.BSKY_DID, clear=True):
            file = Path(tmp, "test.json")
            with patch.object(db, "BSKY_DID_FILE", str(file)):
                db._bsky_did_keep("test", "new")
                self.assertEqual(json.loads(file.read_text(encoding="utf-8")), {"test": "new"})
                with patch.object(db.os, "replace") as write:
                    db._bsky_did_keep("test", "new")
                    write.assert_not_called()


class SocialPostsTests(unittest.TestCase):
    def test_posts(self):
        from social import posts as p
        from unittest.mock import Mock
        res = Mock()
        res.json.return_value = {"feed": [{"post": {"uri": "at://id/app.bsky.feed.post/a", "author": {"labels": [{"val": "!no-unauthenticated"}]}}}]}
        with self.assertRaises(p.SocialNoAuth):
            p._social_posts(p.BSKY, res)
        res.json.return_value = [{"reblog": {"content": "example"}, "url": "link", "created_at": "time"}]
        self.assertEqual(p._social_posts(p.TRUTH, res), [("↻ example", "link", "time")])
        res.content = b"<rss><item><description>X</description><link>Y</link></item></rss>"
        self.assertEqual(p._social_posts("rss", res), [("X", "Y", "")])


class SocialHostsTests(unittest.TestCase):
    def test_hosts(self):
        from social.hosts import _social_host, _host_val
        table = {"example.test": 2}
        self.assertEqual(_host_val(table, _social_host("https" + "://A.Example.Test/"), 1), 2)
        self.assertEqual(_host_val(table, "notexample.test", 1), 1)


class SocialThrottleTests(unittest.TestCase):
    def test_throttle(self):
        from social import throttle as t
        from social.platforms import BSKY
        from contextlib import ExitStack
        from unittest.mock import patch
        with ExitStack() as ctx:
            for mapping in (t.SOCIAL_429, t.SOCIAL_GAP_NOW, t.SOCIAL_NEXT_AT, t.SOCIAL_PAUSE):
                ctx.enter_context(patch.dict(mapping, clear=True))
            ctx.enter_context(patch("builtins.print"))
            now = ctx.enter_context(patch.object(t.time, "time", return_value=1200))
            self.assertEqual(t._social_throttle(BSKY), 1260)
            self.assertEqual(t._social_throttle(BSKY), 1260)
            self.assertEqual(t.SOCIAL_429["bsky.app"][0], 1)
            now.return_value = 1261
            self.assertEqual(t._social_throttle(BSKY, "5400"), 4861)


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


class SocialPacingTests(unittest.TestCase):
    def test_pacing(self):
        from social import pacing as p
        from social.platforms import BSKY
        from unittest.mock import patch
        state = {}
        with patch.dict(p.SOCIAL_STATE, {BSKY: state}), patch.dict(p.SOCIAL_SEM, clear=True), \
             patch.dict(p.SOCIAL_PAUSE, {"bsky.app": 500}), patch.object(p.time, "time", return_value=300), \
             patch.object(p, "_fetch_social") as send:
            p._fetch_social_paced(("name", BSKY, "en", "test", 120))
            self.assertEqual(state["next"], 500)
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


class SocialSourcesFiguresTests(unittest.TestCase):
    def test_figures(self):
        from social.sources.figures import FIGURES
        from social.catalog import FEEDS_SOCIAL
        from social.platforms import TG
        import main
        public=len(main.app.routes)==81
        expected=[row for row in FEEDS_SOCIAL if row[3]=="figures"]
        self.assertEqual(FIGURES,expected)
        self.assertEqual(len(expected),4 if public else 4)
        self.assertEqual(sum(url.startswith(TG) for _,url,_,_,_ in expected),0 if public else 0)
        self.assertTrue(all(name and lang and delay>0 for name,_,lang,_,delay in expected))


class SocialSourcesAnnouncementsTests(unittest.TestCase):
    def test_announcements(self):
        from social.sources.announcements import ALERT
        from social.catalog import FEEDS_SOCIAL
        from social.platforms import TG
        import main
        public=len(main.app.routes)==81
        expected=[row for row in FEEDS_SOCIAL if row[3]=="alert"]
        self.assertEqual(ALERT,expected)
        self.assertEqual(len(expected),0 if public else 8)
        self.assertEqual(sum(url.startswith(TG) for _,url,_,_,_ in expected),0 if public else 8)
        self.assertTrue(all(name and lang and delay>0 for name,_,lang,_,delay in expected))


class SocialSourcesAnalysisTests(unittest.TestCase):
    def test_analysis(self):
        from social.sources.analysis import OSINT
        from social.catalog import FEEDS_SOCIAL
        from social.platforms import TG
        import main
        public=len(main.app.routes)==81
        expected=[row for row in FEEDS_SOCIAL if row[3]=="osint"]
        self.assertEqual(OSINT,expected)
        self.assertEqual(len(expected),229 if public else 240)
        self.assertEqual(sum(url.startswith(TG) for _,url,_,_,_ in expected),0 if public else 11)
        self.assertTrue(all(name and lang and delay>0 for name,_,lang,_,delay in expected))


class SocialSourcesMonitoringTests(unittest.TestCase):
    def test_monitoring(self):
        from social.sources.monitoring import MONITOR
        from social.catalog import FEEDS_SOCIAL
        from social.platforms import TG
        import main
        public=len(main.app.routes)==81
        expected=[row for row in FEEDS_SOCIAL if row[3]=="monitor"]
        self.assertEqual(MONITOR,expected)
        self.assertEqual(len(expected),4 if public else 4)
        self.assertEqual(sum(url.startswith(TG) for _,url,_,_,_ in expected),0 if public else 0)
        self.assertTrue(all(name and lang and delay>0 for name,_,lang,_,delay in expected))


class SocialSourcesFinanceTests(unittest.TestCase):
    def test_finance(self):
        from social.sources.finance import FINANCE
        from social.catalog import FEEDS_SOCIAL
        from social.platforms import TG
        import main
        public=len(main.app.routes)==81
        expected=[row for row in FEEDS_SOCIAL if row[3]=="finance"]
        self.assertEqual(FINANCE,expected)
        self.assertEqual(len(expected),91 if public else 97)
        self.assertEqual(sum(url.startswith(TG) for _,url,_,_,_ in expected),0 if public else 6)
        self.assertTrue(all(name and lang and delay>0 for name,_,lang,_,delay in expected))


class SocialSourcesCompaniesTests(unittest.TestCase):
    def test_companies(self):
        from social.sources.companies import CORP
        from social.catalog import FEEDS_SOCIAL
        from social.platforms import TG
        import main
        public=len(main.app.routes)==81
        expected=[row for row in FEEDS_SOCIAL if row[3]=="corp"]
        self.assertEqual(CORP,expected)
        self.assertEqual(len(expected),43 if public else 43)
        self.assertEqual(sum(url.startswith(TG) for _,url,_,_,_ in expected),0 if public else 0)
        self.assertTrue(all(name and lang and delay>0 for name,_,lang,_,delay in expected))


class SocialSourcesMediaTests(unittest.TestCase):
    def test_media(self):
        from social.sources.media import MEDIA
        from social.catalog import FEEDS_SOCIAL
        from social.platforms import TG
        import main
        public=len(main.app.routes)==81
        expected=[row for row in FEEDS_SOCIAL if row[3]=="media"]
        self.assertEqual(MEDIA,expected)
        self.assertEqual(len(expected),116 if public else 133)
        self.assertEqual(sum(url.startswith(TG) for _,url,_,_,_ in expected),0 if public else 17)
        self.assertTrue(all(name and lang and delay>0 for name,_,lang,_,delay in expected))


class SocialSourcesPartisanTests(unittest.TestCase):
    def test_partisan(self):
        from social.sources.partisan import PARTISAN
        from social.catalog import FEEDS_SOCIAL
        from social.platforms import TG
        import main
        public=len(main.app.routes)==81
        expected=[row for row in FEEDS_SOCIAL if row[3]=="partisan"]
        self.assertEqual(PARTISAN,expected)
        self.assertEqual(len(expected),1 if public else 34)
        self.assertEqual(sum(url.startswith(TG) for _,url,_,_,_ in expected),0 if public else 33)
        self.assertTrue(all(name and lang and delay>0 for name,_,lang,_,delay in expected))


class SocialVisibilityTests(unittest.TestCase):
    def test_visibility(self):
        from social import visibility,posts,fetcher
        self.assertIs(visibility.SocialNoAuth,posts.SocialNoAuth)
        self.assertIs(visibility.SocialNoAuth,fetcher.SocialNoAuth)


class SocialBskyPostsTests(unittest.TestCase):
    def test_bsky_posts(self):
        from social import bsky_posts as m
        from unittest.mock import Mock,patch
        res=Mock()
        post=dict(uri="at://example/app.bsky.feed.post/id",author={"did":"sample","handle":"writer"},record=dict(text="one",createdAt="when"))
        res.json.return_value={"feed":[{"post":post,"reason":"repost"},{"post":post}]}
        with patch.object(m,"_bsky_did_keep") as keep:
            self.assertEqual(m.bluesky_posts(m.BSKY+"test/rss",res),[("one",m.BSKY+"writer/post/id","when")])
            keep.assert_called_once_with("test","sample")
            post["author"]["labels"]=[{"val":"!no-unauthenticated"}]
            with self.assertRaises(m.SocialNoAuth):
                m.bluesky_posts(m.BSKY+"test/rss",res)


class SocialTruthPostsTests(unittest.TestCase):
    def test_truth_posts(self):
        from social.truth_posts import truth_posts
        from unittest.mock import Mock
        res=Mock()
        res.json.return_value=[dict(reblog={"url":"original","content":"<b>text</b>"},url="repost",created_at="now"),dict(media_attachments=[{}],url="photo")]
        self.assertEqual(truth_posts(res),[("↻ text","repost","now"),("(사진·영상)","photo","")])


class SocialXmlPostsTests(unittest.TestCase):
    def test_xml_posts(self):
        from social.xml_posts import xml_posts
        self.assertEqual(xml_posts(b"<rss><item><title>A</title><link>B</link><pubDate>C</pubDate></item></rss>"),[("A","B","C")])
        body=b'<feed xmlns="test"><entry><summary>text</summary><link href="abc"/><updated>date</updated></entry></feed>'
        self.assertEqual(xml_posts(body),[("text","abc","date")])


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


class SocialFreshnessTests(unittest.TestCase):
    def test_freshness(self):
        from social import freshness as m
        from unittest.mock import patch,Mock
        state={"error":"old"}
        with patch.object(m.random,"uniform",return_value=1.1) as random:
            m.schedule_next(Mock(headers={"ETag":"a"}),state,["test"],100,50)
            self.assertEqual(state["cond"],{"If-None-Match":"a"})
            self.assertEqual(state["items"],["test"])
            self.assertIsNone(state["error"])
            self.assertAlmostEqual(state["next"],155)
            random.assert_called_once_with(0.85,1.15)


class SocialTurnsTests(unittest.TestCase):
    def test_turns(self):
        from social.turns import turn_delay
        turn={}
        urls=["//A.Example.test/1","//other.test/2","//a.example.test/3","//example.test/4","//other.test/5"]
        self.assertEqual([turn_delay(u,turn,{"example.test":2}) for u in urls],[0,0,2,0,0])
        self.assertEqual(turn,{"a.example.test":2,"other.test":2,"example.test":1})


class SocialInitialQueueTests(unittest.TestCase):
    def test_initial_queue(self):
        from social import initial_queue as m
        from unittest.mock import patch
        feeds=[("X","//source.test/x","","other"),("Y","//source.test/y","","opener"),("Z","//source.test/z","","opener")]
        states={feeds[-1][1]:{"next":999}}
        with patch.object(m,"SOCIAL_FIRST_GRPS",("opener",)),patch.object(m,"SOCIAL_FIRST_GAP",{"source.test":3}):
            m.initialize_feeds(feeds,states,10)
            self.assertEqual([states[row[1]]["next"] for row in feeds],[13,10,999])
            self.assertEqual(states[feeds[-1][1]],{"next":999})


class SocialDueFeedsTests(unittest.TestCase):
    def test_due_feeds(self):
        from social.due_feeds import reserve_due
        feeds=[("X","A"),("Y","B")]
        states={"A":{"next":80},"B":{"next":81}}
        self.assertEqual(reserve_due(feeds,states,80),[feeds[0]])
        self.assertEqual(reserve_due(feeds,states,80),[])
        self.assertEqual(states["A"]["next"],680)
        self.assertEqual(reserve_due(feeds,states,81),[feeds[1]])


class SocialDispatchOrderTests(unittest.TestCase):
    def test_dispatch_order(self):
        from social import dispatch_order as m
        from unittest.mock import patch
        rows=[(i,"//"+h+".test/x") for i,h in enumerate("AAABBC")]
        with patch.object(m,"SOCIAL_SEND_GAP",{"a.test":1,"b.test":2}):
            self.assertEqual([r[0] for r in m.order_by_delay(rows)],[0,3,5,1,2,4])


class SocialMergeTests(unittest.TestCase):
    def test_merge(self):
        from social.merge import merge_posts
        a,b,c=({"id":i,"ts":t} for i,t in [(1,7),(2,7),(1,6)])
        states={"first":{"items":[c,b]},"second":{"items":[a]}}
        self.assertEqual(merge_posts(states),[b,a])
        self.assertEqual(states["first"]["items"],[c,b])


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
