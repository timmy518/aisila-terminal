from unittest import TestCase
from unittest.mock import patch
import base64

from public_sources import companies, service
from public_sources.errors import SourceError
from public_sources.limits import Budget
from vault_store import names


class CompanyTests(TestCase):
    def test_vault_only(self):
        self.assertTrue(names.is_secret_key("osint_companies_key"))
        self.assertTrue(names.SOURCE_SECRET_KEYS.isdisjoint(names.SETTINGS_SECRET_KEYS|names.AUTH_SECRET_KEYS|names.ENV_SECRET_KEYS))
        with patch("secret_vault.list_names",return_value=[]), patch("secret_vault.get_secret", return_value=""), \
                patch.object(companies,"fetch_json") as request:
            view = next(v for v in service.describe()["services"] if v["name"]=="companies")
            self.assertFalse(view["ready"])
            with self.assertRaisesRegex(SourceError,"disabled"):
                service.lookup("companies","Sample Trading LTD")
            request.assert_not_called()

    def test_public_fields_only(self):
        item = {"title":"Sample Trading LTD", "company_number":"SC000001", "date_of_creation":"2000-01-02",
                "address_snippet":"sensitive", "company_status":"active", "links":{"self":"http://example.org/"}}
        sample = "test input"
        with patch("secret_vault.get_secret", return_value=sample), patch.object(service, "budget", Budget()), \
                patch.object(companies, "fetch_json", return_value={"items":[item,{**item,"company_number":"../A"}]}) as request:
            out = service.lookup("companies","Sample Trading")
            self.assertEqual(len(out["records"]),1)
            self.assertNotIn("sensitive", str(out))
            self.assertNotIn(sample, str(out))
            self.assertTrue(out["records"][0]["url"].endswith("/SC000001"))
            self.assertEqual(request.call_args.kwargs["auth"]["Authorization"],"Basic "+base64.b64encode(b"test input:").decode())
            self.assertEqual(request.call_args.kwargs["params"],{"q":"Sample Trading","items_per_page":10})

    def test_no_credentials_echoed(self):
        with patch.object(service,"budget", Budget()), patch("secret_vault.get_secret", return_value="provider-value"), \
                patch.object(companies,"fetch_json", return_value={"items":[{"title":"provider-value","company_number":"AB000001"}]}):
            with self.assertRaisesRegex(SourceError,"format"):
                service.lookup("companies","Example")
        for bad in ["x","xx@x","https://example.org/","A\nB", "  bad"]:
            with self.assertRaisesRegex(SourceError,"input"):
                service.resolve("companies",bad)
