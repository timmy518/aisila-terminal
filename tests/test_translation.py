import unittest


class TranslationServiceTests(unittest.TestCase):
    def test_service(self):
        from translation import service as s
        from unittest.mock import patch
        with patch.object(s, "settings", return_value={}), patch.object(s, "_tr_configured", return_value=[]) as configured, \
             patch.object(s, "_tr_cache", return_value={"cached": "기억"}), patch.dict(s.TR, busy=True), \
             patch.object(s.threading, "Thread") as thread:
            self.assertEqual(s.translations_for(["title"]), {})
            configured.return_value = ["apps-script"]
            self.assertEqual(s.translations_for(["title"]), {"cached": "기억"})
            thread.assert_not_called()


class TranslationContinuousTests(unittest.TestCase):
    def test_continuous(self):
        from translation import continuous as c
        from unittest.mock import patch
        entry = {"title": "test", "lang": "en", "ts": 10}
        with patch.dict(c.TR_ALWAYS), patch.dict(c.TR, busy=False, giveup={}, claude_no={}), patch.dict(c.NEWS_ALL, items=[entry]), \
             patch.object(c, "settings", return_value={}) as settings, patch.object(c, "_tr_cache", return_value={}), \
             patch.object(c.NEWS, "get", return_value=[entry]), patch.object(c.SOCIAL, "get", return_value=[entry]), \
             patch.object(c, "translations_for") as send:
            seen = {"old": 0}
            c._always_tick(seen, 500000)
            self.assertEqual(seen, {})
            settings.return_value = {"translate_always": True}
            c._always_tick(seen, 500000)
            self.assertEqual(c.TR_ALWAYS["waiting"], 1)
            c._always_tick(seen, 500000 + c.TR_ALWAYS_WAIT)
            send.assert_called_once_with(["test"])


class TranslationRoutesTests(unittest.TestCase):
    def test_routes(self):
        from translation import routes as r
        from unittest.mock import patch
        items = [{"lang": lang, "title": title} for lang, title in [("en", "a"), ("en", "a"), ("fr", "b"), ("ko", "c")]]
        with patch.object(r.NEWS, "get", return_value=items), patch.object(r, "_tr_cache", return_value={"b": "비"}), \
             patch.object(r, "settings", return_value={}), patch.object(r, "_tr_configured", return_value=[]):
            self.assertEqual(r.translation_progress()["pending"], 1)
            self.assertFalse(r.request_translation()["ok"])


class TranslationStatusTests(unittest.TestCase):
    def test_status(self):
        from translation import status as s
        from unittest.mock import patch
        with patch.object(s, "_tr_configured", return_value=["engine"]), patch.object(s, "_tr_cache", return_value={"a": "b"}), \
             patch.object(s, "claude_tr", None), patch.dict(s.TR, giveup={"a": 1010, "b": 900}, skip={"engine": 1100}), \
             patch.dict(s.TR_ALWAYS, last=930, waiting=7, sent=2):
            data = s.translation_status(1000, {"translate_always": True})
            self.assertEqual(data["번역"]["gave_up_1h"], 1)
            self.assertEqual(data["번역"]["engines"], ["engine (쉬는 중)"])
            self.assertEqual(data["상시번역"], {"enabled": True, "last_run_sec": 70, "waiting": 7, "batches_sent": 2})


class TranslationQueueTests(unittest.TestCase):
    def test_queue(self):
        from translation.queue import pending_titles
        titles=["a","b","b","c","d","e","f"]
        params=titles,{"c":"x"},{"a":101,"b":100},{"d":50}
        self.assertEqual(pending_titles(*params,False,100,2),["b","d"])
        self.assertEqual(pending_titles(*params,True,100,2),["b","e"])
        self.assertEqual(pending_titles(*params,True,100,0),[])
