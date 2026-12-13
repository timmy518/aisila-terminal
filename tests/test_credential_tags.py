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
