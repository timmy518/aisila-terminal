import os
from unittest import TestCase
from unittest.mock import patch
from fastapi.testclient import TestClient

import auth
import main
from public_sources import weather, service
from public_sources.errors import SourceError
from public_sources.limits import Budget


class ContractTests(TestCase):
    def test_key_is_never_enough(self):
        with patch.dict(os.environ, {"AISILA_SOURCE_CONTRACTS":""}), \
                patch("secret_vault.get_secret") as key, patch.object(weather,"fetch_json") as read:
            with self.assertRaisesRegex(SourceError,"locked"):
                service.lookup("openweather","seoul",consent=True)
            key.assert_not_called()
            read.assert_not_called()

    def test_explicit_confirmation_only(self):
        c = TestClient(main.app, headers={"X-Api-Token":auth._api_token(),"X-AISiLa-Source":"1"})
        self.addCleanup(c.close)
        path="/api/mkt/osint/"
        params={"service":"openweather","query":"seoul"}
        sample={"cod":200,"dt":1700000000, "main":{"temp":0, "humidity":32}, "wind":{"speed":1}}
        with patch.dict(os.environ,{"AISILA_SOURCE_CONTRACTS":"openweather"}), \
                patch.object(service,"secret_vault") as vault, patch.object(service,"budget",Budget()), \
                patch.object(weather,"fetch_json",return_value=sample) as read:
            vault.get_secret.return_value="test input"
            self.assertEqual(c.post(path+"lookup",json=params).status_code,403)
            self.assertEqual(c.post(path+"contract",json={**params,"confirm":True}).status_code,403)
            self.assertEqual(c.post(path+"lookup",json={**params,"consent":True}).status_code,400)
            read.assert_not_called()
            response=c.post(path+"contract",json={**params,"confirm":"check-cost-and-terms"})
            self.assertEqual(response.status_code,200)
            self.assertEqual(response.json()["records"][0]["fields"]["기온"],"0 °C")
            self.assertEqual(response.json()["records"][0]["fields"]["시간당 강수"],"미제공")
            self.assertNotIn("test input",response.text)
            read.assert_called_once()
        with self.assertRaisesRegex(SourceError,"locked"):
            service.contract("statcan","2062815","check-cost-and-terms")
