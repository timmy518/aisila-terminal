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


class NewsArchiveFilenamesTests(unittest.TestCase):
    def test_filenames(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "filenames.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive.filenames import file_name
        name=file_name(dict(title="새  기사? "+("가"*100),src="A/B",ts=0))
        self.assertTrue(name.startswith("1970-01-01 [A／B] 새 기사？"))
        self.assertLessEqual(len(name.encode()),200)
        self.assertNotIn("/",name)


class NewsArchiveStateTests(unittest.TestCase):
    def test_state(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "state.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import state as s
        self.assertIs(s.STATE,market_jobs.backup.STATE)
        self.assertTrue({"saved","failed","total_saved","in_mb","out_mb"}<=s.STATE.keys())
        self.assertEqual(len({id(v) for v in (s.HOST_NEXT,s.HOST_REST,s.HOST_FAILS,s.HOST_BLOCKS)}),4)
