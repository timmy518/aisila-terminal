import unittest


class SocialCatalogTests(unittest.TestCase):
    def test_catalog(self):
        from social.catalog import FEEDS_SOCIAL
        from social.platforms import BSKY, TG, TRUTH
        from pathlib import Path
        import main
        prefixes = [url for _, url, _, _, _ in FEEDS_SOCIAL]
        public = not (Path(main.__file__).parent / "atlas_data/jp_quake/points.json").exists()
        self.assertEqual(sum(s.startswith(BSKY) for s in prefixes), 447)
        self.assertEqual(sum(s.startswith(TRUTH) for s in prefixes), 3)
        self.assertEqual(sum(s.startswith(TG) for s in prefixes), 0 if public else 75)
        self.assertEqual(len(prefixes), 488 if public else 563)


class SocialSourcesFiguresTests(unittest.TestCase):
    def test_figures(self):
        from social.sources.figures import FIGURES
        from social.catalog import FEEDS_SOCIAL
        from social.platforms import TG
        import main
        public=len(main.app.routes)==81
        expected=[row for row in FEEDS_SOCIAL if row[3]=="figures"]
        self.assertEqual(FIGURES,expected)
        self.assertEqual(len(expected),4 if public else 4)
        self.assertEqual(sum(url.startswith(TG) for _,url,_,_,_ in expected),0 if public else 0)
        self.assertTrue(all(name and lang and delay>0 for name,_,lang,_,delay in expected))


class SocialSourcesAnnouncementsTests(unittest.TestCase):
    def test_announcements(self):
        from social.sources.announcements import ALERT
        from social.catalog import FEEDS_SOCIAL
        from social.platforms import TG
        import main
        public=len(main.app.routes)==81
        expected=[row for row in FEEDS_SOCIAL if row[3]=="alert"]
        self.assertEqual(ALERT,expected)
        self.assertEqual(len(expected),0 if public else 8)
        self.assertEqual(sum(url.startswith(TG) for _,url,_,_,_ in expected),0 if public else 8)
        self.assertTrue(all(name and lang and delay>0 for name,_,lang,_,delay in expected))


class SocialSourcesAnalysisTests(unittest.TestCase):
    def test_analysis(self):
        from social.sources.analysis import OSINT
        from social.catalog import FEEDS_SOCIAL
        from social.platforms import TG
        import main
        public=len(main.app.routes)==81
        expected=[row for row in FEEDS_SOCIAL if row[3]=="osint"]
        self.assertEqual(OSINT,expected)
        self.assertEqual(len(expected),229 if public else 240)
        self.assertEqual(sum(url.startswith(TG) for _,url,_,_,_ in expected),0 if public else 11)
        self.assertTrue(all(name and lang and delay>0 for name,_,lang,_,delay in expected))


class SocialSourcesMonitoringTests(unittest.TestCase):
    def test_monitoring(self):
        from social.sources.monitoring import MONITOR
        from social.catalog import FEEDS_SOCIAL
        from social.platforms import TG
        import main
        public=len(main.app.routes)==81
        expected=[row for row in FEEDS_SOCIAL if row[3]=="monitor"]
        self.assertEqual(MONITOR,expected)
        self.assertEqual(len(expected),4 if public else 4)
        self.assertEqual(sum(url.startswith(TG) for _,url,_,_,_ in expected),0 if public else 0)
        self.assertTrue(all(name and lang and delay>0 for name,_,lang,_,delay in expected))


class SocialSourcesFinanceTests(unittest.TestCase):
    def test_finance(self):
        from social.sources.finance import FINANCE
        from social.catalog import FEEDS_SOCIAL
        from social.platforms import TG
        import main
        public=len(main.app.routes)==81
        expected=[row for row in FEEDS_SOCIAL if row[3]=="finance"]
        self.assertEqual(FINANCE,expected)
        self.assertEqual(len(expected),91 if public else 97)
        self.assertEqual(sum(url.startswith(TG) for _,url,_,_,_ in expected),0 if public else 6)
        self.assertTrue(all(name and lang and delay>0 for name,_,lang,_,delay in expected))


class SocialSourcesCompaniesTests(unittest.TestCase):
    def test_companies(self):
        from social.sources.companies import CORP
        from social.catalog import FEEDS_SOCIAL
        from social.platforms import TG
        import main
        public=len(main.app.routes)==81
        expected=[row for row in FEEDS_SOCIAL if row[3]=="corp"]
        self.assertEqual(CORP,expected)
        self.assertEqual(len(expected),43 if public else 43)
        self.assertEqual(sum(url.startswith(TG) for _,url,_,_,_ in expected),0 if public else 0)
        self.assertTrue(all(name and lang and delay>0 for name,_,lang,_,delay in expected))


class SocialSourcesMediaTests(unittest.TestCase):
    def test_media(self):
        from social.sources.media import MEDIA
        from social.catalog import FEEDS_SOCIAL
        from social.platforms import TG
        import main
        public=len(main.app.routes)==81
        expected=[row for row in FEEDS_SOCIAL if row[3]=="media"]
        self.assertEqual(MEDIA,expected)
        self.assertEqual(len(expected),116 if public else 133)
        self.assertEqual(sum(url.startswith(TG) for _,url,_,_,_ in expected),0 if public else 17)
        self.assertTrue(all(name and lang and delay>0 for name,_,lang,_,delay in expected))


class SocialSourcesPartisanTests(unittest.TestCase):
    def test_partisan(self):
        from social.sources.partisan import PARTISAN
        from social.catalog import FEEDS_SOCIAL
        from social.platforms import TG
        import main
        public=len(main.app.routes)==81
        expected=[row for row in FEEDS_SOCIAL if row[3]=="partisan"]
        self.assertEqual(PARTISAN,expected)
        self.assertEqual(len(expected),1 if public else 34)
        self.assertEqual(sum(url.startswith(TG) for _,url,_,_,_ in expected),0 if public else 33)
        self.assertTrue(all(name and lang and delay>0 for name,_,lang,_,delay in expected))


class SocialVisibilityTests(unittest.TestCase):
    def test_visibility(self):
        from social import visibility,posts,fetcher
        self.assertIs(visibility.SocialNoAuth,posts.SocialNoAuth)
        self.assertIs(visibility.SocialNoAuth,fetcher.SocialNoAuth)
