import unittest


class WeatherKrTsunamiPolicyTests(unittest.TestCase):
    def test_policy(self):
        from weather_kr.tsunami import policy as m
        self.assertEqual((m.TSU_EVERY,m.TSU_MSG_EVERY,m.TSU_MSG_GAP,m.TSU_WINDOW_S),(60,300,180,86400))
        self.assertEqual(m.TSU_LATEST[1]["orderCm"],"L")
        self.assertTrue(m.TSU_MSG.startswith("/api/"))


class WeatherKrTsunamiStateTests(unittest.TestCase):
    def test_state(self):
        from weather_kr.tsunami import state as m
        with m.TSU_LOCK:
            self.assertTrue({"at","ok_at","busy","recs","hold","msgs","msg_for","msg_at"}.issubset(m.TSU))
            self.assertTrue(m.TSU_LOCK.locked())


class WeatherKrTsunamiCleanTests(unittest.TestCase):
    def test_clean(self):
        from weather_kr.tsunami import clean as m
        self.assertEqual(m.tsu_clean("<![CDATA[ 관측 <b>자료</b> &amp; 안내 ]]>"),"관측 자료 & 안내")
        for value in ("-",None,"--","null"):
            self.assertEqual(m.tsu_clean(value),"")
        self.assertNotIn("private",m.tsu_fail(ValueError("private")))
        self.assertIn("sample",m.tsu_fail(m.KmaError("sample")))


class WeatherKrTsunamiTimesTests(unittest.TestCase):
    def test_times(self):
        from weather_kr.tsunami import times as m
        at=m.tsu_epoch("2025-01-01 04:15:33")
        self.assertEqual(at,m.tsu_epoch("202501010415")+33)
        self.assertEqual(m.tsu_epoch("invalid"),0)
        self.assertEqual(m.tsu_when(at,at+1800),"04:15")
        for gap,expected in [(-601,False),(-600,True),(86400,True),(86401,False)]:
            self.assertEqual(m.tsu_current({"issued":at},at+gap),expected)


class WeatherKrTsunamiBulletinsTests(unittest.TestCase):
    def test_bulletins(self):
        from weather_kr.tsunami import bulletins as m
        sample="<info><tmIssue>202501011234</tmIssue><flagLocal>Y</flagLocal><eqkMag>5.2</eqkMag></info>"
        other="<info><tmIssue>202501011237</tmIssue><msgKo>시험</msgKo></info>"
        records,_=m.parse_tsunami("<root>"+sample+other+"</root>")
        self.assertEqual(records[0]["msg"],"시험")
        self.assertEqual(records[1]["mag"],5.2)
        self.assertTrue(records[1]["local"])
        self.assertEqual(m.parse_tsunami("<info>등록된 내용이 없습니다.</info>"),([],"등록된 내용이 없습니다."))
        self.assertEqual(m.parse_tsunami(other.replace("시험","A & B"))[0][0]["msg"],"A & B")


class WeatherKrTsunamiLevelsTests(unittest.TestCase):
    def test_levels(self):
        from weather_kr.tsunami import levels as m
        for record,level in [({"warn":"a","adv":"b"},3),({"adv":"a","warn_off":"b"},2),({"msg":"경보 해제"},0),({"msg":"정보"},1)]:
            self.assertEqual(m.tsu_level(record),level)
            self.assertIn(level,m.TSU_KO)


class WeatherKrTsunamiCoastTests(unittest.TestCase):
    def test_coast(self):
        from weather_kr.tsunami import coast as m
        places=m.tsu_places("강원특별자치도 북부, 부산광역시")
        self.assertEqual([p[0] for p in places],["강원북부","부산"])
        self.assertEqual(m.tsu_places("해당 없음"),[])


class WeatherKrTsunamiMessagesTests(unittest.TestCase):
    def test_messages(self):
        from weather_kr.tsunami import messages as m
        import json
        items=[{"tmFc":"202501010100","ann":"a"},{"tmFc":"202501010200","ann":"b"}]
        self.assertEqual([r["ann"] for r in m.parse_tsunami_msgs(json.dumps({"items":{"item":items}}))],["b","a"])
        self.assertEqual(m.tsu_items({"item":items[0]}),items[:1])
        self.assertEqual(m.parse_tsunami_msgs('{"response":{"header":{"resultCode":"03"}}}'),[])
        for text in ('{"response":{"header":{"resultCode":"99"}}}',"bad"):
            with self.assertRaises(m.KmaError):
                m.parse_tsunami_msgs(text)


class WeatherKrTsunamiDeliveryTests(unittest.TestCase):
    def test_delivery(self):
        from weather_kr.tsunami import delivery as m
        from datetime import datetime
        from unittest.mock import patch
        with patch.object(m,"hub_text",return_value="{}") as send:
            self.assertEqual(m.tsunami_messages(),[])
            query=send.call_args.args[1]
            start,end=(datetime.strptime(query[key],"%Y%m%d") for key in ("fromTmFc","toTmFc"))
            self.assertEqual((end-start).days,1)
            self.assertEqual(send.call_args.kwargs["cap"],2000000)


class WeatherKrTsunamiHoldTests(unittest.TestCase):
    def test_hold(self):
        from weather_kr.tsunami import hold as m
        from unittest.mock import patch
        with patch.object(m,"TSU",{"hold":None}):
            bulletin={"issued":100,"adv":"a"}
            m.tsu_hold([bulletin])
            self.assertIsNot(m.TSU["hold"],bulletin)
            m.tsu_hold([{"issued":110,"msg":"정보"}])
            m.tsu_hold([{"issued":99,"msg":"해제"}])
            self.assertEqual(m.TSU["hold"],bulletin)
            m.tsu_hold([{"issued":120,"msg":"해제"}])
            self.assertIsNone(m.TSU["hold"])


class WeatherKrTsunamiRefreshTests(unittest.TestCase):
    def test_refresh(self):
        from weather_kr.tsunami import refresh as m
        from unittest.mock import patch
        from weather_kr.tsunami.state import TSU
        sample="<info><tmIssue>202501011234</tmIssue><msgKo>시험</msgKo></info>"
        from weather_kr.tsunami.times import tsu_epoch
        now=tsu_epoch("202501011234")
        with patch.dict(TSU,busy=True,recs=None,hold=None,msg_at=0,msg_for=0),patch.object(m.time,"time",return_value=now), \
             patch.object(m,"hub_text",side_effect=[sample,ValueError("private")]),patch.object(m,"tsunami_messages",return_value=[]) as msg:
            m.tsu_run()
            self.assertFalse(TSU["busy"])
            self.assertEqual(TSU["recs"][0]["issued"],now)
            m.tsu_run()
            self.assertEqual(TSU["recs"][0]["issued"],now)
            self.assertIn("ValueError",TSU["error"])
            self.assertNotIn("private",TSU["error"])
            msg.assert_called_once()
