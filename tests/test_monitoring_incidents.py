import unittest


class MonitoringTrafficIncidentTimeTests(unittest.TestCase):
    def test_incident_time(self):
        from monitoring.traffic.incident_time import incident_stamp
        from datetime import datetime,timedelta,timezone
        self.assertEqual(incident_stamp("20240229103000.0"),datetime(2024,2,29,10,30,tzinfo=timezone(timedelta(hours=9))).timestamp())
        for bad in (None,"invalid","20260230103000"):
            self.assertEqual(incident_stamp(bad),0)


class MonitoringTrafficIncidentLifetimeTests(unittest.TestCase):
    def test_incident_lifetime(self):
        from monitoring.traffic.incident_lifetime import active_incident
        today=500*86400
        for accident,days in ((True,2),(False,365)):
            start=today-days*86400
            self.assertTrue(active_incident(accident,start,0,today))
            self.assertFalse(active_incident(accident,start-1,0,today))
            self.assertFalse(active_incident(accident,today-2,today-1,today))
            self.assertTrue(active_incident(accident,today-2,today,today))
        self.assertFalse(active_incident(True,0,today+1,today))


class MonitoringTrafficIncidentWordsTests(unittest.TestCase):
    def test_incident_words(self):
        from monitoring.traffic import incident_words as w
        for expr,text in [(w.RE_ACCIDENT_WORD,"차량 추돌"),(w.RE_ROAD_REQUEST,"포트홀"),(w.RE_ETC_CLOSED,"진입 금지"),(w.RE_ETC_WORK,"공사"),(w.RE_ETC_SERVICE,"휴게소")]:
            self.assertTrue(expr.search(text))
        self.assertFalse(w.RE_ACCIDENT_WORD.search("보수 요청"))


class MonitoringTrafficIncidentDetailTests(unittest.TestCase):
    def test_incident_detail(self):
        from monitoring.traffic.incident_detail import describe_incident
        self.assertIsNone(describe_incident({"message":"포트홀 보수"},True,"교통사고"))
        self.assertIsNone(describe_incident({"eventDetailType":"차량증가/정체"},False,"기타"))
        for text,label in [("터널 통제","차단"),("정비 작업","공사"),("주유소 점검","휴게소 안내"),("일반","기타")]:
            r=describe_incident({"message":text,"type":"국도","roadNo":"2","roadDrcType":"기점","lanesBlocked":"1차로"},False,"기타")
            self.assertEqual(r,("국도2호선",text,label,"기점 방향","1차로",""))
