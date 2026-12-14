"""Transport bounds with no provider access or real secrets."""
from io import BytesIO
from unittest import TestCase
from unittest.mock import patch

from public_sources import transport
from public_sources.errors import SourceError
from public_sources.limits import Budget


class Reply(BytesIO):
    def __init__(self, data=b"{}", status=200, **headers):
        super().__init__(data)
        self.status, self.getheader = status, headers.get


class TransportTests(TestCase):
    def test_direct_origin_and_encoded_query(self):
        with patch.object(transport, "HTTPSConnection") as factory:
            conn = factory.return_value
            conn.getresponse.return_value = Reply()
            result = transport.fetch_json("gazette", "/rss/p1-eng.xml", params={"q":"a + b&x="})
            self.assertEqual(result, {})
            self.assertEqual(factory.call_args.args, ("gazette.gc.ca",))
            self.assertEqual(conn.request.call_args.args, ("GET", "/rss/p1-eng.xml?q=a+%2B+b%26x%3D"))
            conn.close.assert_called_once()

    def test_deny_unknown_routes(self):
        with patch.object(transport, "HTTPSConnection") as factory:
            for name, path in [("unknown","/hello"), ("nyc","//example.org/"),
                               ("nyc","/x/../z"), ("statcan","/x%0d"), ("statcan","/x?bad")]:
                with self.assertRaisesRegex(SourceError, "input"):
                    transport.fetch(name, path)
            with self.assertRaisesRegex(SourceError, "input"):
                transport.fetch("places", "/query", auth={"Host":"other.example"})
            factory.assert_not_called()

    def test_redirect_limit_and_bad_bodies(self):
        for reply, code in [
            (Reply(status=302, Location="https://example.org/"), "unavailable"),
            (Reply(status=429), "limit"), (Reply(status=404), "missing"), (Reply(status=403), "upstream_auth"),
            (Reply(**{"Content-Length":"5"}), "format"), (Reply(b"x"*80), "format"),
            (Reply(**{"Content-Encoding":"gzip"}), "format"), (Reply(b""), "format"),
            (Reply(b"NaN"), "format"), (Reply(b"<html/>"), "format"),
        ]:
            with patch.object(transport, "HTTPSConnection") as factory, patch.object(transport, "MAX_BODY", 30):
                conn = factory.return_value
                conn.getresponse.return_value = reply
                with self.assertRaisesRegex(SourceError, code):
                    transport.fetch_json("statcan", "/t1/data", post=[{"test":1}])
                self.assertEqual(conn.request.call_count, 1)
                conn.close.assert_called_once()

    def test_transport_failures_are_sanitized(self):
        with patch.object(transport, "HTTPSConnection") as factory:
            factory.return_value.request.side_effect = OSError("unexpected private details")
            with self.assertRaises(SourceError) as err:
                transport.fetch("places", "/searchJSON")
            self.assertEqual(str(err.exception), "unavailable")
            self.assertNotIn("private", err.exception.message)

    def test_budget_single_flight_time_window_and_cooldown(self):
        t = [0]
        b = Budget(lambda: t[0], parallel=2)
        def run(service, n=2):
            with b.take(service, per_hour=n):
                pass
        with b.take("a"):
            t[0] = 2
            with self.assertRaises(SourceError):
                run("a")
            with b.take("b"):
                with self.assertRaises(SourceError):
                    run("c")
        run("a")
        t[0] = 10
        with self.assertRaises(SourceError):
            run("a")
        t[0] = 3600
        run("a")
        with self.assertRaises(SourceError), b.take("b"):
            raise SourceError("limit")
        t[0] += 119
        with self.assertRaises(SourceError):
            run("b", 10)
        t[0] += 1
        run("b", 10)
