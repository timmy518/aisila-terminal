import unittest


class WeatherKrQuotaPolicyTests(unittest.TestCase):
    def test_quota_policy(self):
        from weather_kr.quota_policy import LIMIT,STOP,LAB,PER_MINUTE
        for key in ("calls","bytes"):
            self.assertLess(LAB[key],STOP[key])
            self.assertLess(STOP[key],LIMIT[key])
        self.assertLess(LAB["minute"],PER_MINUTE)


class WeatherKrCountersTests(unittest.TestCase):
    def test_counters(self):
        from weather_kr import counters as m
        from collections import deque
        self.assertIsInstance(m.RECENT,deque)
        self.assertIsNot(m.RECENT,m.RECENT_LAB)
        with m.USE_LOCK:
            self.assertIn("calls",m.USE)
            self.assertIn("lab_bytes",m.USE)
            self.assertIn("by",m.USE)


class WeatherKrLedgerTests(unittest.TestCase):
    def test_ledger(self):
        from weather_kr import ledger as m
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        import json
        with TemporaryDirectory() as tmp,patch.object(m,"USAGE_FILE",str(Path(tmp)/"sample.json")), \
             patch.object(m,"SAVED",{"at":0}),patch.object(m,"USE",{"day":""}),patch.object(m,"today",return_value="2025-01-01") as today:
            path=Path(m.USAGE_FILE)
            path.write_text(json.dumps({"day":"2025-01-01","calls":8,"by":{"a":[3,100]}}),encoding="utf-8")
            m._roll()
            self.assertEqual(m.USE["calls"],8)
            self.assertEqual(m.USE["by"]["a"],[3,100])
            today.return_value="2025-01-02"
            m._roll()
            self.assertEqual(m.USE["calls"],0)
            m._save(True)
            self.assertEqual(json.loads(path.read_bytes())["day"],"2025-01-02")
            self.assertNotIn("last_error",json.loads(path.read_bytes()))


class WeatherKrQuotaTests(unittest.TestCase):
    def test_quota(self):
        from weather_kr import quota as m
        from collections import deque
        from unittest.mock import patch
        counters=dict(calls=0,bytes=0,lab_calls=0,lab_bytes=0,refused=0,by={})
        with patch.object(m,"USE",counters),patch.object(m,"_roll"),patch.object(m,"_save") as save, \
             patch.object(m,"RECENT",deque()),patch.object(m,"RECENT_LAB",deque()):
            m.book("sample",True)
            m.spent("sample",30,True)
            self.assertEqual(counters["by"],{"sample":[1,30]})
            self.assertEqual(counters["lab_calls"],1)
            self.assertEqual(counters["lab_bytes"],30)
            save.assert_called_once()
            counters["calls"]=m.STOP["calls"]
            with self.assertRaises(m.KmaError):
                m.book("next")
            self.assertEqual(counters["refused"],1)
            self.assertNotIn("next",counters["by"])


class WeatherKrUsageTests(unittest.TestCase):
    def test_usage(self):
        from weather_kr import usage as m
        from unittest.mock import patch
        import kma
        with patch.object(m,"_roll"),patch.object(m,"conf",return_value="example"), \
             patch.dict(m.USE,by={"a":[1,5],"b":[3,0]},bytes=m.STOP["bytes"]):
            row=kma.usage()
            self.assertEqual(list(row["by"]),["b","a"])
            self.assertTrue(row["stopped"])
            self.assertIs(row["key"],True)
            self.assertNotIn("example",str(row))


class WeatherKrIdleShutdownTests(unittest.TestCase):
    def test_idle_shutdown(self):
        from weather_kr import ledger as m
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from unittest.mock import patch
        import json
        initial={"day":"","calls":0,"bytes":0,"lab_calls":0,"lab_bytes":0,"refused":0,"by":{}}
        with TemporaryDirectory() as tmp,patch.object(m,"USAGE_FILE",str(Path(tmp)/"sample.json")), \
             patch.object(m,"USE",initial),patch.object(m,"SAVED",{"at":0}):
            saved=Path(m.USAGE_FILE)
            before=json.dumps(dict(initial,day="2025-01-01",calls=321)).encode()
            saved.write_bytes(before)
            m._save(True)
            self.assertEqual(saved.read_bytes(),before)
            with patch.object(m,"today",return_value="2025-01-01"):
                m._roll()
                m.USE["calls"]+=1
                m._save(True)
            self.assertEqual(json.loads(saved.read_bytes())["calls"],322)
