import unittest


class NewsArchivePicturesTests(unittest.TestCase):
    def test_pictures(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "pictures.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import pictures as p
        from unittest.mock import patch
        from app_paths import BASE
        self.assertEqual(Path(p.VENDOR),Path(BASE)/"vendor")
        with patch.object(p,"Image",object()), patch.object(p.subprocess,"run") as install:
            self.assertTrue(p.load_pillow(install=True))
            install.assert_not_called()


class NewsArchiveReduceTests(unittest.TestCase):
    def test_reduce(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "reduce.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import reduce as r
        from unittest.mock import patch
        sample=(b"not a photo","image/test")
        self.assertEqual(r.shrink(*sample,0),sample)
        with patch.object(r.pictures,"Image") as lib:
            lib.open.side_effect=ValueError()
            self.assertEqual(r.shrink(*sample,100),sample)


class NewsArchiveCoverTests(unittest.TestCase):
    def test_cover(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "cover.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import cover as c
        from unittest.mock import patch
        with patch.object(c,"fetch",side_effect=OSError("<test>")) as load:
            self.assertEqual(c.cover(b"<p>none</p>","sample",0),"")
            load.assert_not_called()
            out=c.cover(b'<meta property="og:image" content="picture">',"sample",0)
            self.assertIn("&lt;test&gt;",out)
            self.assertNotIn("<test>",out)


class NewsArchivePhotoTests(unittest.TestCase):
    def test_photo(self):
        import ast
        import main
        import market_jobs
        from pathlib import Path
        import news_archive
        if len(main.app.routes) == 81:
            self.assertIsNone(market_jobs.backup)
            path = Path(news_archive.__file__).parent / "photo.py"
            self.assertEqual(ast.parse(path.read_text(encoding="utf-8-sig")).body, [])
            return
        self.assertIsNotNone(market_jobs.backup)
        from news_archive import photo as p
        from unittest.mock import patch
        with patch.dict(p.STATE),patch.object(p.pictures,"Image",None),patch.object(p.pictures,"load_pillow") as setup:
            self.assertEqual(p.photo_policy({"news_backup_photo_px":-1},False),(0,False))
            setup.assert_not_called()
            self.assertEqual(p.photo_policy({"news_backup_photo_px":"bad"},False),(1440,True))
            self.assertEqual(p.photo_policy({"news_backup_photo_px":960},True),(960,True))
            setup.assert_called_once_with(install=True)
