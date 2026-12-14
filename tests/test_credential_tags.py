import unittest


class CredentialTagsTests(unittest.TestCase):
    def test_credential_tags(self):
        from credential_tags import _key_tag
        self.assertEqual(_key_tag("sample"),_key_tag("sample"))
        self.assertNotEqual(_key_tag("sample"),_key_tag("changed"))
        self.assertEqual(len(_key_tag("sample")),32)


class CredentialTagsVesselsTests(unittest.TestCase):
    def test_vessels(self):
        from monitoring.maritime import stream as wire
        from monitoring.maritime import layers as layer
        from unittest.mock import patch
        from urllib.parse import quote
        import json
        sample="sample value/with?query"
        with patch.dict(wire.AIS,bad="",ships={},seen=100,thread=object(),count=0,state=""), \
             patch.object(wire.time,"time",return_value=150),patch.object(wire,"conf",return_value=sample),patch.object(wire,"WebSocket") as ws:
            ws.return_value.recv.return_value=json.dumps({"error":sample+" "+quote(sample,safe="")})
            wire._ais_run(sample)
            self.assertNotIn("sample",wire.AIS["state"])
            self.assertNotEqual(wire.AIS["bad"],sample)
            self.assertIsNone(wire.AIS["thread"])
            ws.return_value.close.assert_called_once_with()
            with patch.object(layer,"conf",return_value=sample) as key,patch.object(layer,"cached",return_value=[]), \
                 patch.object(layer,"bbox",return_value=None),patch.object(layer.threading,"Thread") as spawn:
                self.assertNotIn("sample",str(layer.live_ships({})))
                spawn.assert_not_called()
                key.return_value="different value"
                layer.live_ships({})
                spawn.return_value.start.assert_called_once_with()


class ProviderSettingsTests(unittest.TestCase):
    def test_each_provider_reads_the_current_value(self):
        from unittest.mock import call, patch
        import secret_vault
        from cashflow.polygon import _polygon_key
        from coastal.ioc.provider import key as tide_key
        from coastal.korea.provider import key as coast_key
        from streaming.finnhub import _fh_key
        for value, field in [(_polygon_key, "POLYGON_API_KEY"), (tide_key, "ioc_slsmf_key"),
                             (coast_key, "data_go_kr_key"), (_fh_key, "finnhub_key")]:
            with self.subTest(field=field), patch.object(secret_vault, "get_secret", side_effect=["first", "next"]) as read:
                self.assertEqual(value(), "first")
                self.assertEqual(value(), "next")
                self.assertEqual(read.call_args_list, [call(field), call(field)])

    def test_settings_are_separate_from_vault_values(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from monitoring import config
        from traffic_kr import settings

        with TemporaryDirectory() as folder:
            data = Path(folder) / "settings.json"
            with patch.object(config, "SETTINGS_FILE", data), \
                    patch.object(config, "cached", side_effect=lambda name, ttl, load: load()) as cache, \
                    patch.object(config.secret_vault, "get_secret", return_value="vault") as read:
                self.assertEqual(config.conf("map_alias"), "")
                data.write_text('{"map_alias":"  서울  "}', encoding="utf-8")
                self.assertEqual(config.conf("map_alias"), "서울")
                data.write_text("{", encoding="utf-8")
                self.assertEqual(config.conf("map_alias"), "")
                self.assertEqual(config.conf("kma_key"), "vault")
                read.assert_called_once_with("kma_key")
                self.assertEqual(cache.call_count, 3)
            with patch.object(settings, "SETTINGS_FILE", data), patch.dict(settings.LIMIT, at=0), \
                    patch.object(settings, "time") as clock:
                clock.time.return_value = 100
                self.assertEqual(settings.limit(), settings.DEFAULT_LIMIT)
                data.write_text('{"its_month_limit":42}', encoding="utf-8")
                clock.time.return_value = 160
                self.assertEqual(settings.limit(), settings.DEFAULT_LIMIT)
                clock.time.return_value = 161
                self.assertEqual(settings.limit(), 1000)
