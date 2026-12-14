import unittest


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
