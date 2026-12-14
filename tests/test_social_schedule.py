import unittest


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
