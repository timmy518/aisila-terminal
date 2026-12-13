import unittest


class MonitoringAccessSettingsTests(unittest.TestCase):
    def test_settings(self):
        from monitoring.access import settings as s
        from fastapi import HTTPException
        from unittest.mock import patch
        name = next(iter(s.KEYS))
        with patch.object(s.secret_vault, "set_secret") as write, patch.dict(s.MEM, {"settings": "previous"}):
            for bad in [{"name": "missing"}, {"name": name, "value": "x y"}, {"name": name, "value": "x" * 513}]:
                with self.assertRaises(HTTPException) as error:
                    s.put_key(bad)
                self.assertEqual(error.exception.status_code, 400)
            write.assert_not_called()
            self.assertEqual(s.put_key({"name": name, "value": " sample "}), {"ok": True, "name": name, "set": True})
            write.assert_called_once_with(name, "sample")
            self.assertNotIn("settings", s.MEM)
            self.assertFalse(s.put_key({"name": name, "value": ""})["set"])


class MonitoringAccessLayersTests(unittest.TestCase):
    def test_layers(self):
        from monitoring.access import layers as l
        from unittest.mock import patch
        import main
        with patch.object(l, "conf", return_value="mock-value"):
            body = l.get_layers()
            self.assertEqual(len(body["layers"]), 104 if len(main.app.routes) == 86 else 98)
            self.assertTrue(body["keys"])
            self.assertTrue(all(flag is True for flag in body["keys"].values()))
            self.assertEqual(body["key_for"], l.KEYS)


class MonitoringAccessTilesTests(unittest.TestCase):
    def test_tiles(self):
        from monitoring.access import tiles as t
        from fastapi import HTTPException
        from types import SimpleNamespace
        from unittest.mock import patch
        request = SimpleNamespace(headers={})
        with patch.object(t, "conf", return_value="dummy"), patch.object(t.TILE_HTTP, "get") as get, \
             patch.object(t, "TILE_MEM", {}), patch.object(t, "TILE_MAX", 1), patch.dict(t.ERRORS):
            for zoom, y, x in [(5, 0, 0), (6, 64, 0), (6, 0, -1)]:
                with self.assertRaises(HTTPException):
                    t.tile_vworld("Base", zoom, y, x, request)
            get.assert_not_called()
            get.return_value.status_code = 200
            get.return_value.headers = {"Content-Type": "image/png"}
            get.return_value.content = b"test"
            for x in [1, 1, 2, 1]:
                self.assertEqual(t.tile_vworld("Base", 6, 1, x, request).body, b"test")
            self.assertEqual(get.call_count, 3)
            self.assertEqual(len(t.TILE_MEM), 1)


class MonitoringAccessStaticTests(unittest.TestCase):
    def test_static(self):
        from monitoring.access.static import get_file
        from ui.assets import content
        from fastapi import HTTPException
        self.assertEqual(get_file("atlas.js").body, content("atlas_assets/atlas.js"))
        with self.assertRaises(HTTPException) as error:
            get_file("lab.js")
        self.assertEqual(error.exception.status_code, 404)


class MonitoringAccessLiveTests(unittest.TestCase):
    def test_live(self):
        from monitoring.access import live as a
        from fastapi import HTTPException
        from types import SimpleNamespace
        from unittest.mock import patch, Mock
        req = SimpleNamespace(query_params={"_by": "ignored", "term": "test"}, headers={})
        fetch = Mock(return_value={"ok": True})
        with patch.dict(a.LIVE, cams_kr=fetch), patch.dict(a.ERRORS, clear=True):
            a.get_live("cams_kr", req)
            fetch.assert_called_once_with({"term": "test"})
            req.headers["x-api-token"] = "fixture"
            a.get_live("cams_kr", req)
            fetch.assert_called_with({"term": "test", "_by": "cctv"})
            for name, failure, code in [("missing", None, 404), ("cams_kr", a.its_quota.QuotaStop("limit"), 503),
                                        ("cams_kr", RuntimeError("upstream"), 502)]:
                fetch.side_effect = failure
                with self.assertRaises(HTTPException) as result:
                    a.get_live(name, req)
                self.assertEqual(result.exception.status_code, code)


class MonitoringAccessStatusTests(unittest.TestCase):
    def test_status(self):
        from monitoring.access import status as s
        from unittest.mock import patch
        import json
        with patch.object(s, "conf", return_value="placeholder-value"), patch.object(s, "SETS", {"example": (None, 1)}), \
             patch.object(s, "set_path", return_value="nonexistent"), patch.object(s.its_quota, "status", return_value={}), \
             patch.object(s.kma_hub, "usage", return_value={"day": "sample", "unknown": "placeholder-value"}):
            result = s.get_status()
            self.assertEqual(result["sets"], {"example": "없음"})
            self.assertEqual(result["kma"], {"day": "sample"})
            self.assertNotIn("placeholder-value", json.dumps(result))


class MonitoringErrorPrivacyTests(unittest.TestCase):
    def test_error_privacy(self):
        from monitoring import cache as c
        from monitoring.access import live
        from monitoring.datasets import storage
        from monitoring.topics import updates
        from fastapi import HTTPException
        from types import SimpleNamespace
        from unittest.mock import Mock,patch
        from secrets import token_hex
        marker=token_hex(12)
        failure=RuntimeError("QuotaStop: "+marker)
        request=SimpleNamespace(query_params={},headers={})
        with patch.dict(c.ERRORS,clear=True),patch.dict(c.FAILED,clear=True),patch.dict(c.MEM,clear=True), \
             patch.dict(live.LIVE,sample=Mock(side_effect=failure)),patch.object(storage,"make_set",side_effect=failure):
            make=Mock(side_effect=failure)
            for _ in range(2):
                with self.assertRaises(RuntimeError):
                    c.cached("sample:test",30,make)
            make.assert_called_once()
            with self.assertRaises(HTTPException) as result:
                live.get_live("sample",request)
            self.assertEqual(result.exception.status_code,502)
            self.assertFalse(marker in result.exception.detail)
            storage._remake("sample")
            with patch.dict(updates.GD,seen=1000),patch.object(updates,"fetch",side_effect=failure),patch.object(updates,"time") as clock:
                clock.time.side_effect=[1000,2000]
                updates._gd_run()
            self.assertIn("conflict",c.ERRORS)
            self.assertFalse(marker in str(c.ERRORS) or marker in str(c.FAILED))
            limited=Mock(side_effect=live.its_quota.QuotaStop("sample limit"))
            live.LIVE["sample"]=lambda q:c.cached("limited",30,limited)
            for _ in range(2):
                with self.assertRaises(HTTPException) as result:
                    live.get_live("sample",request)
                self.assertEqual(result.exception.status_code,503)
                self.assertIn("sample limit",result.exception.detail)
            limited.assert_called_once()


class MonitoringTileErrorPrivacyTests(unittest.TestCase):
    def test_tile_error_privacy(self):
        from monitoring.access import tiles as m
        from unittest.mock import patch
        from types import SimpleNamespace
        from secrets import token_hex
        from urllib.parse import quote
        value=token_hex(5)+"/"+token_hex(4)
        encoded=quote(value,safe="")
        with patch.object(m,"conf",return_value=value),patch.object(m,"TILE_HTTP") as client,patch.dict(m.TILE_MEM,clear=True), \
             patch.dict(m.ERRORS,clear=True):
            client.get.return_value=SimpleNamespace(status_code=200,headers={"Content-Type":"application/xml"},
                                                    text="<ExceptionText>"+encoded+"</ExceptionText>")
            with self.assertRaises(m.HTTPException) as result:
                m.tile_vworld("Base",6,0,0,SimpleNamespace(headers={}))
            self.assertEqual(result.exception.status_code,404)
            self.assertIn("HTTP 200",m.ERRORS["vworld"])
            self.assertFalse(value in str(m.ERRORS) or encoded in str(m.ERRORS))
