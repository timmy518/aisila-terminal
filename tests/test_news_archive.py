import unittest


class NewsArchiveClockTests(unittest.TestCase):
    def test_clock(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "clock.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import clock as c
        self.assertEqual(c.day_of(53999),"1970-01-01")
        self.assertEqual(c.clock_of(54000),"1970-01-02 00:00")
        self.assertEqual(Path(c.folder_of("out", 31536000-9*3600)),Path("out")/"1971"/"1971-01"/"1971-01-01")
