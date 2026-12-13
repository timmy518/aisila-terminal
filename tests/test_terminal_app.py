import unittest


class TerminalAppMarketTests(unittest.TestCase):
    def test_market(self):
        from terminal_app.market import register_market
        from unittest.mock import Mock, patch
        import sys
        import market
        app = Mock()
        workers = Mock()
        with patch("market_jobs.register") as register:
            register_market(app, workers)
            register.assert_called_once_with(workers)
        app.include_router.assert_called_once_with(market.router)
        app.reset_mock()
        with patch.dict(sys.modules, {"market": None}), patch("builtins.print") as notice:
            register_market(app, workers)
            app.include_router.assert_not_called()
            notice.assert_called_once()


class TerminalAppLabTests(unittest.TestCase):
    def test_lab(self):
        from terminal_app.lab import register_lab
        from unittest.mock import Mock, patch
        import sys
        import lab
        app = Mock()
        register_lab(app)
        app.include_router.assert_called_once_with(lab.router, prefix="/api/mkt")
        app.reset_mock()
        with patch.dict(sys.modules, {"lab": None}), patch("builtins.print") as notice:
            register_lab(app)
            app.include_router.assert_not_called()
            notice.assert_called_once()


class TerminalAppRegionsTests(unittest.TestCase):
    def test_regions(self):
        from terminal_app.regions import register_regions
        from unittest.mock import Mock, patch
        import sys
        import regions
        app = Mock()
        register_regions(app)
        app.include_router.assert_called_once_with(regions.router, prefix="/api/mkt")
        app.reset_mock()
        with patch.dict(sys.modules, {"regions": None}), patch("builtins.print") as notice:
            register_regions(app)
            app.include_router.assert_not_called()
            notice.assert_called_once()


class TerminalAppAtlasTests(unittest.TestCase):
    def test_atlas(self):
        from terminal_app.atlas import register_atlas
        from unittest.mock import Mock, patch
        import sys
        import atlas
        app = Mock()
        register_atlas(app)
        app.include_router.assert_called_once_with(atlas.router, prefix="/api/mkt")
        app.reset_mock()
        with patch.dict(sys.modules, {"atlas": None}), patch("builtins.print") as notice:
            register_atlas(app)
            app.include_router.assert_not_called()
            notice.assert_called_once()


class TerminalAppRelayTests(unittest.TestCase):
    def test_relay(self):
        from terminal_app.relay import register_relay
        from unittest.mock import Mock, patch
        import sys
        import yahoo_relay
        app = Mock()
        register_relay(app)
        app.include_router.assert_called_once_with(yahoo_relay.router)
        app.reset_mock()
        with patch.dict(sys.modules, {"yahoo_relay": None}), patch("builtins.print") as notice:
            register_relay(app)
            app.include_router.assert_not_called()
            notice.assert_called_once()


class TerminalAppBrokerTests(unittest.TestCase):
    def test_broker(self):
        from terminal_app.broker import register_broker
        from unittest.mock import Mock, patch
        import sys
        import toss
        app = Mock()
        workers = Mock()
        with patch("toss.register_workers") as register:
            register_broker(app, workers)
            register.assert_called_once_with(workers)
        app.include_router.assert_called_once_with(toss.router)
        app.reset_mock()
        with patch.dict(sys.modules, {"toss": None}), patch("builtins.print") as notice:
            register_broker(app, workers)
            app.include_router.assert_not_called()
            notice.assert_called_once()


class TerminalAppKoreaTests(unittest.TestCase):
    def test_korea(self):
        from terminal_app.korea import register_korea
        from unittest.mock import Mock, patch
        import sys
        import kr_map
        app = Mock()
        register_korea(app)
        app.include_router.assert_called_once_with(kr_map.router)
        app.reset_mock()
        with patch.dict(sys.modules, {"kr_map": None}), patch("builtins.print") as notice:
            register_korea(app)
            app.include_router.assert_not_called()
            notice.assert_called_once()


class TerminalAppHttpTests(unittest.TestCase):
    def test_http(self):
        from fastapi import FastAPI
        from fastapi.middleware.cors import CORSMiddleware
        from fastapi.middleware.gzip import GZipMiddleware
        from terminal_app.http import configure_http
        import main
        app=FastAPI()
        configure_http(app)
        gzip,cors=app.user_middleware
        self.assertIs(gzip.cls,GZipMiddleware)
        self.assertIs(cors.cls,CORSMiddleware)
        self.assertEqual(gzip.kwargs["minimum_size"],1000)
        self.assertFalse(cors.kwargs["allow_credentials"])
        self.assertEqual(cors.kwargs["allow_origins"],["*"])
        self.assertEqual([m.cls for m in main.app.user_middleware[-2:]],[GZipMiddleware,CORSMiddleware])
        self.assertEqual(len(main.app.user_middleware),3)


class TerminalAppFactoryTests(unittest.TestCase):
    def test_factory(self):
        from terminal_app.factory import create_app
        from worker_lifecycle import WorkerGroup
        from unittest.mock import patch
        import main
        import app_routes
        import auth
        with patch("threading.Thread.start") as start,patch.object(auth,"state"):
            workers=WorkerGroup()
            other=create_app(workers)
            start.assert_not_called()
            self.assertIsNot(other,main.app)
            self.assertEqual([r.path for r in other.routes],[r.path for r in main.app.routes])
            self.assertEqual(set(workers._jobs),set(main.workers._jobs))
            self.assertIsNone(workers._stop)
            self.assertEqual(other.version,main.__version__)
        with patch.object(auth,"install",side_effect=RuntimeError("blocked")):
            with self.assertRaisesRegex(RuntimeError,"blocked"):
                create_app(WorkerGroup())
        with patch.object(app_routes,"register_lab",return_value=None),patch.object(auth,"state"):
            subset=create_app(WorkerGroup())
            paths=[r.path for r in subset.routes]
            self.assertIn("/auth/login",paths)
            self.assertIn("/api/simulate",paths)
            self.assertIn("/api/mkt/atlas/layers",paths)
            self.assertNotIn("/api/mkt/lab/file/{name}",paths)
            self.assertLess(len(paths),len(main.app.routes))
