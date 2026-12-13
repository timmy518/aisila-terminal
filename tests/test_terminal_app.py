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
