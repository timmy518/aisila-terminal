import unittest


class TrafficKrFilesTests(unittest.TestCase):
    def test_files(self):
        from traffic_kr.files import SETTINGS_FILE,USAGE_FILE
        from secret_vault import data_dir
        from pathlib import Path
        self.assertEqual(Path(SETTINGS_FILE),Path(data_dir())/"settings.json")
        self.assertEqual(Path(USAGE_FILE),Path(data_dir())/"its_usage.json")


class TrafficKrLimitsTests(unittest.TestCase):
    def test_limits(self):
        from traffic_kr import limits as m
        self.assertEqual(set(m.STOP_AT),set(m.WHAT))
        self.assertTrue(all(0<n<1 for n in m.STOP_AT.values()))
        self.assertLess(m.STOP_AT["cctv"],m.STOP_AT["map"])
        self.assertIn("trafficInfo",m.API_KO)
        self.assertGreater(m.REST,0)


class TrafficKrStateTests(unittest.TestCase):
    def test_state(self):
        from traffic_kr import state as m
        with m.LOCK:
            self.assertIsNot(m.USE["api"],m.USE["api_h"])
            self.assertIsNot(m.LIMIT,m.SEED)
            self.assertIsNot(m.LIMIT,m.SAVED)


class TrafficKrErrorsTests(unittest.TestCase):
    def test_errors(self):
        from traffic_kr import errors as m
        import its_quota as q
        self.assertIs(q.QuotaStop,m.QuotaStop)
        self.assertEqual(str(q.QuotaStop(m.REFUSED_TEXT)),q.REFUSED_TEXT)


class TrafficKrClockTests(unittest.TestCase):
    def test_clock(self):
        from traffic_kr import clock as m
        self.assertEqual(m.kst("%Y-%m-%d %H",15*3600),"1970-01-02 00")
        self.assertEqual(m._hour_key(15*3600),"010200")
        self.assertEqual(m._seed_hour({"at":"2025-01-02 00:58"}),"010200")
        self.assertEqual(m._seed_hour({}),"")


class TrafficKrSettingsTests(unittest.TestCase):
    def test_settings(self):
        from traffic_kr import settings as m
        from unittest.mock import patch
        with patch.object(m,"LIMIT",{"at":0}),patch.object(m,"SEED",{"at":0}),patch.object(m,"kst",return_value="2025-01"), \
             patch.object(m,"_settings",return_value={"its_month_limit":50,"its_month_seed":{"month":"2024-12"}}) as settings:
            self.assertEqual(m.limit(),1000)
            self.assertEqual(m.limit(),1000)
            settings.assert_called_once()
            self.assertEqual(m.seed(),{})
            m.LIMIT["at"]=m.SEED["at"]=0
            settings.return_value={"its_month_limit":99999999,"its_month_seed":{"month":"2025-01","trafficInfo":40}}
            self.assertEqual(m.limit(),m.DEFAULT_LIMIT)
            self.assertEqual(m.seed()["trafficInfo"],40)


class TrafficKrTotalsTests(unittest.TestCase):
    def test_totals(self):
        from traffic_kr import totals as m
        from unittest.mock import patch
        with patch.object(m,"seed",return_value={"at":"2025-01-02 11:15","a":30}), \
             patch.object(m,"USE",{"api":{"a":20,"b":5},"api_h":{"010210":{"a":15},"010211":{"a":4},"010212":{"a":1}}}):
            self.assertEqual(m.used("a"),35)
            self.assertEqual(m.used("b"),5)
            self.assertEqual(m.used("other"),0)


class TrafficKrLedgerTests(unittest.TestCase):
    def test_ledger(self):
        from traffic_kr import ledger as m
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as tmp,patch.object(m,"DATA_DIR",tmp),patch.object(m,"USAGE_FILE",str(Path(tmp)/"sample.json")), \
             patch.object(m,"USE",{"month":""}),patch.object(m,"SAVED",{"at":0}),patch.object(m,"kst",return_value="2025-01") as month:
            m._roll()
            m.USE.update(calls=12,api_h={"010200":{"a":7}},refused_api={"a":100})
            m._save(True)
            m.USE.clear()
            m.USE.update(month="")
            m._roll()
            self.assertEqual(m.USE["calls"],12)
            self.assertEqual(m.USE["api_h"],{"010200":{"a":7}})
            month.return_value="2025-02"
            m._roll()
            self.assertEqual(m.USE["calls"],0)
            self.assertFalse(m.USE["refused_api"])


class TrafficKrDebitTests(unittest.TestCase):
    def test_debit(self):
        from traffic_kr import debit as m
        from unittest.mock import patch
        state={"refused_until":0,"refused_api":{},"calls":0,"stopped":{},"by":{},"days":{},"api":{},"api_h":{}}
        with patch.object(m,"USE",state),patch.object(m,"_roll"),patch.object(m,"limit",return_value=100), \
             patch.object(m,"used",side_effect=[98,99]),patch.object(m,"_save") as save, \
             patch.object(m,"kst",return_value="2025-01-01"),patch.object(m,"_hour_key",return_value="010112"):
            m.take("map","a")
            self.assertEqual(state["api_h"],{"010112":{"a":1}})
            self.assertEqual(state["by"],{"map":1})
            with self.assertRaises(m.QuotaStop):
                m.take("map","a")
            self.assertIn("map:a",state["stopped"])
            state["refused_until"]=m.time.time()+3600
            with self.assertRaises(m.QuotaStop):
                m.take("map","b")
            self.assertEqual(state["calls"],1)
            save.assert_called_once()


class TrafficKrRefusalTests(unittest.TestCase):
    def test_refusal(self):
        from traffic_kr import refusal as m
        from unittest.mock import Mock
        sample=Mock()
        sample.json.return_value={"header":{"resultCode":"4001"}}
        self.assertTrue(m.is_refusal(sample))
        sample.json.side_effect=ValueError()
        sample.text="4001 한도"
        self.assertTrue(m.is_refusal(sample))
        sample.text="offline"
        self.assertFalse(m.is_refusal(sample))


class TrafficKrCooldownTests(unittest.TestCase):
    def test_cooldown(self):
        from traffic_kr import cooldown as m
        from unittest.mock import patch
        state={"refused_until":0,"refused_api":{}}
        with patch.object(m,"USE",state),patch.object(m,"_roll"),patch.object(m,"_save") as save,patch.object(m.time,"time",return_value=100):
            m.refused("trafficInfo")
            self.assertEqual(state["refused_until"],0)
            self.assertEqual(state["refused_api"],{"trafficInfo":100+m.REST})
            m.refused()
            self.assertEqual(state["refused_until"],100+m.REST)
            self.assertEqual(save.call_count,2)


class TrafficKrSummaryTests(unittest.TestCase):
    def test_summary(self):
        from traffic_kr import summary as m
        from unittest.mock import patch
        state={"month":"2025-01","refused_until":0,"refused_api":{"trafficInfo":220},"calls":1,"stopped":{},"by":{"map":1},
               "api":{"trafficInfo":1},"days":{},"refused_at":""}
        with patch.object(m,"USE",state),patch.object(m,"_roll"),patch.object(m,"limit",return_value=1000), \
             patch.object(m,"used",side_effect=lambda api:100 if api=="trafficInfo" else 200), \
             patch.object(m,"seed",return_value={"eventInfo":200}),patch.object(m.time,"time",return_value=100):
            report=m.status()
            self.assertEqual(report["share"],0.2)
            self.assertEqual(report["api"]["trafficInfo"]["resting_min"],2)
            self.assertEqual(report["api"]["eventInfo"]["counted"],0)
            self.assertEqual(report["today"],0)


class TrafficKrItsQuotaTests(unittest.TestCase):
    def test_its_quota(self):
        import its_quota as q
        from traffic_kr import debit,summary,errors,refusal,cooldown
        self.assertIs(q.take,debit.take)
        self.assertIs(q.status,summary.status)
        self.assertIs(q.QuotaStop,errors.QuotaStop)
        self.assertIs(q.is_refusal,refusal.is_refusal)
        self.assertIs(q.refused,cooldown.refused)


class TrafficKrFeedErrorsTests(unittest.TestCase):
    def test_feed_errors(self):
        from traffic_kr.feed_errors import FeedError
        import its_feeds
        self.assertIs(its_feeds.FeedError,FeedError)
        self.assertTrue(issubclass(FeedError,RuntimeError))


class TrafficKrConnectionTests(unittest.TestCase):
    def test_connection(self):
        from traffic_kr.connection import URL,HTTP
        from urllib.parse import urlparse
        from requests import Session
        self.assertEqual(urlparse(URL).hostname,"openapi.its.go.kr")
        self.assertIsInstance(HTTP,Session)


class TrafficKrFeedStateTests(unittest.TestCase):
    def test_feed_state(self):
        from traffic_kr import feed_state as m
        with m.GUARD:
            self.assertEqual(len({id(m.LOCKS),id(m.MEM),id(m.ERRORS)}),3)


class TrafficKrItemsTests(unittest.TestCase):
    def test_items(self):
        from traffic_kr.items import _items
        sample={"id":"sample"}
        for value in ({"body":{"items":{"item":sample}}},{"data":[sample]},{"response":{"body":{"items":[sample]}}}):
            self.assertEqual(_items(value),[sample])
        self.assertEqual(_items({}),[])
        self.assertEqual(_items({"body":{"items":{}}}),[])


class TrafficKrProviderTests(unittest.TestCase):
    def test_provider(self):
        from traffic_kr import provider as m
        from secrets import token_hex
        from unittest.mock import patch
        with patch.object(m,"HTTP") as client,patch.object(m,"ERRORS",{}),patch.object(m.its_quota,"take") as take, \
             patch.object(m.its_quota,"refused") as refused,patch.object(m.secret_vault,"get_secret",side_effect=["",token_hex(16),token_hex(16)]):
            with self.assertRaises(m.FeedError):
                m.fetch("sample","map",{})
            client.get.assert_not_called()
            response=client.get.return_value
            response.status_code=200
            response.json.side_effect=[{"body":{"items":[{"id":1}]}},{"header":{"resultCode":4001}}]
            self.assertEqual(m.fetch("sample","map",{}),[{"id":1}])
            with self.assertRaises(m.its_quota.QuotaStop):
                m.fetch("sample","map",{})
            self.assertEqual(take.call_count,2)
            refused.assert_called_once_with("sample")


class TrafficKrProviderPrivacyTests(unittest.TestCase):
    def test_provider_privacy(self):
        from traffic_kr import provider as m
        from unittest.mock import patch
        from secrets import token_hex
        from urllib.parse import quote
        value=token_hex(4)+"/"+token_hex(4)
        with patch.object(m,"HTTP") as client,patch.object(m,"ERRORS",{}),patch.object(m.its_quota,"take"), \
             patch.object(m.secret_vault,"get_secret",return_value=value):
            response=client.get.return_value
            response.status_code=200
            for code,message in [("17",value),("17",quote(value,safe="")),(value,"sample")]:
                response.json.return_value={"header":{"resultCode":code,"resultMsg":message}}
                with self.assertRaises(m.FeedError) as err:
                    m.fetch("sample","map",{})
                for text in (str(err.exception),m.ERRORS["sample"]):
                    self.assertFalse(value in text or quote(value,safe="") in text)
                    if code=="17":
                        self.assertIn("17",text)


class TrafficKrReadTests(unittest.TestCase):
    def test_read(self):
        from traffic_kr import read as m
        from unittest.mock import patch
        with patch.object(m,"MEM",{}),patch.object(m,"LOCKS",{}),patch.object(m,"ERRORS",{"sample":"old"}), \
             patch.object(m,"fetch",side_effect=[[1],[2]]) as fetch,patch.object(m.time,"time",return_value=100) as clock:
            self.assertEqual(m.get("sample","map",{"a":1,"b":2},60),[1])
            self.assertNotIn("sample",m.ERRORS)
            clock.return_value=159
            self.assertEqual(m.get("sample","map",{"b":2,"a":1},60),[1])
            fetch.assert_called_once()
            clock.return_value=160
            self.assertEqual(m.get("sample","map",{"a":1,"b":2},60),[2])


class TrafficKrCoordinatesTests(unittest.TestCase):
    def test_coordinates(self):
        from traffic_kr import coordinates as m
        self.assertEqual(m.lonlat("35","128"),(128,35))
        for a,b in ((0,0),(None,37),(140,33)):
            self.assertIsNone(m.lonlat(a,b))
        self.assertEqual(m.where("LINESTRING (126 36, 128 38)"),(127,37))
        self.assertIsNone(m.where("missing"))


class TrafficKrTimestampsTests(unittest.TestCase):
    def test_timestamps(self):
        from traffic_kr.timestamps import stamp
        self.assertEqual(stamp("19700102"),15*3600)
        self.assertEqual(stamp("1970-01-02 00:01"),15*3600+60)
        self.assertEqual(stamp("1970-01-02 00:01:05"),15*3600+65)
        self.assertEqual(stamp("missing"),0)


class TrafficKrTablesTests(unittest.TestCase):
    def test_tables(self):
        from traffic_kr import tables as m
        self.assertEqual(len(m.VMS_COLS),8)
        self.assertEqual(len(m.INCIDENT_COLS),10)
        for fields in (m.VMS_COLS,m.INCIDENT_COLS):
            self.assertEqual(fields[:3],["lon","lat","name"])
            self.assertEqual(len(fields),len(set(fields)))


class TrafficKrIncidentCodesTests(unittest.TestCase):
    def test_incident_codes(self):
        from traffic_kr import incident_codes as m
        self.assertEqual(m.DIS_STATE["D03"],m.DIS_STATE["D04"])
        self.assertIn(m.DIS_STATE["D06"]["3"],m.DIS_DONE)
        self.assertTrue(m.RE_TEST.search("테 스 트"))
        self.assertTrue(m.RE_TEST.search("TEST"))
        self.assertEqual(m.LANES_KO["4"],"전면 통제")


class TrafficKrDisastersTests(unittest.TestCase):
    def test_disasters(self):
        from traffic_kr import disasters as m
        from traffic_kr.tables import INCIDENT_COLS
        from unittest.mock import patch
        item={"eventType":"D03","locationInfo":"127 36","startDate":"202501011200","status":"1","lanesBlockType":"4","message":"도로 통제"}
        items=[item,dict(item,status="3"),dict(item,locationInfo=""),dict(item,message="test"),
               dict(item,endDate="202501011230"),dict(item,startDate="202501011240",eventType="D04")]
        with patch.object(m,"get",return_value=items) as source:
            rows=m.disaster_rows(m.stamp("202501011300"))
            self.assertEqual([r[3] for r in rows],["하천범람","침수"])
            self.assertEqual(rows[0][6],"전면 통제")
            self.assertTrue(all(len(r)==len(INCIDENT_COLS) for r in rows))
            self.assertEqual(source.call_args.args[2]["startDate"],"20241225")


class TrafficKrTransportIncidentsTests(unittest.TestCase):
    def test_transport_incidents(self):
        from traffic_kr import transport_incidents as m
        from traffic_kr.tables import INCIDENT_COLS
        from unittest.mock import patch
        item={"xcrdnt":"127","ycrdnt":"36","acdntOccrrncDt":"202501011200","acdntAt":"Y","sntcManageNo":"example"}
        items=[item,dict(item,acdntEndAt="Y"),dict(item,acdntOccrrncDt="202412291200"),dict(item,xcrdnt="")]
        with patch.object(m,"get",return_value=items):
            row,=m.hazmat_rows(m.stamp("202501011300"))
            self.assertEqual(len(row),len(INCIDENT_COLS))
            self.assertEqual(row[5],"처리 중")


class TrafficKrFeedStatusTests(unittest.TestCase):
    def test_feed_status(self):
        from traffic_kr import feed_status as m
        from unittest.mock import patch
        with patch.object(m,"ERRORS",{"sample":"test"}):
            data=m.status()
            data["errors"].clear()
            self.assertEqual(m.status(),{"errors":{"sample":"test"}})


class TrafficKrItsFeedsTests(unittest.TestCase):
    def test_its_feeds(self):
        import its_feeds as m
        from traffic_kr import disasters,transport_incidents,read,feed_errors,tables
        self.assertIs(m.disaster_rows,disasters.disaster_rows)
        self.assertIs(m.hazmat_rows,transport_incidents.hazmat_rows)
        self.assertIs(m.get,read.get)
        self.assertIs(m.FeedError,feed_errors.FeedError)
        self.assertIs(m.INCIDENT_COLS,tables.INCIDENT_COLS)
