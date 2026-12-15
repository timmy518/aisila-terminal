"""No provider key, authenticated URL or raw upstream exception may reach a browser."""
import base64
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient
import auth
import main
from public_sources import service, companies
from public_sources.limits import Budget


class SecretReturnTests(TestCase):
    def test_reject_http_encodings_and_exceptions(self):
        client = TestClient(main.app, headers={"X-Api-Token":auth._api_token(),"X-AISiLa-Source":"1"})
        self.addCleanup(client.close)
        code = "toy"+" +/value"
        basic = base64.b64encode((code+":").encode()).decode()
        for token in (code,"toy%20%2B%2Fvalue","toy+%2B%2Fvalue",basic,None):
            with self.subTest(form=token is not None), patch.object(service,"secret_vault") as vault, \
                    patch.object(service,"budget",Budget()), patch.object(companies,"fetch_json") as reader:
                vault.get_secret.return_value=code
                if token is None:
                    reader.side_effect=OSError("internal-only")
                else:
                    reader.return_value={"items":[{"title":token,"company_number":"SC012345"}]}
                r=client.post("/api/mkt/osint/lookup",json={"service":"companies","query":"Demo"})
                self.assertGreaterEqual(r.status_code,400)
                self.assertNotIn("internal-only",r.text)
                self.assertNotIn(code,r.text)
                self.assertNotIn(basic,r.text)
                if token is not None:
                    self.assertNotIn(token,r.text)
                reader.assert_called_once()
