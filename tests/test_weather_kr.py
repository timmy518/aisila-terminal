import unittest


class WeatherKrPathsTests(unittest.TestCase):
    def test_paths(self):
        from weather_kr import paths as m
        from app_paths import BASE
        from pathlib import Path
        from secret_vault import data_dir
        self.assertEqual({Path(m.SETTINGS_FILE).parent,Path(m.USAGE_FILE).parent},{Path(data_dir())})
        self.assertEqual(Path(m.STN_FILE).parent,Path(BASE)/"atlas_data")
        self.assertEqual(Path(m.CATALOG_FILE).parent,Path(BASE))
        self.assertTrue(Path(m.CATALOG_FILE).is_file())


class WeatherKrErrorsTests(unittest.TestCase):
    def test_errors(self):
        from weather_kr.errors import KmaError
        import kma
        self.assertIs(kma.KmaError,KmaError)
        self.assertIsInstance(KmaError("test"),RuntimeError)


class WeatherKrFallbackTests(unittest.TestCase):
    def test_fallback(self):
        from weather_kr import fallback as m
        from unittest.mock import patch, Mock
        with patch.object(m,"_MEM",{}),patch.object(m.secret_vault,"is_secret_key",return_value=True), \
             patch.object(m.secret_vault,"get_secret",return_value="example") as lookup:
            self.assertEqual(m._conf("example"),"example")
            lookup.assert_called_once_with("example")
            make=Mock(side_effect=[42,OSError(),OSError()])
            self.assertEqual(m._cached("sample",10,make),42)
            self.assertEqual(m._cached("sample",10,make),42)
            m._MEM["sample"]=(0,42)
            self.assertEqual(m._cached("sample",10,make),42)
            with self.assertRaises(OSError):
                m._cached("new",10,make)


class WeatherKrHooksTests(unittest.TestCase):
    def test_hooks(self):
        from weather_kr import hooks as m
        import kma
        from unittest.mock import patch
        with patch.dict(m.HOOK):
            kma.attach(conf=str.upper)
            self.assertEqual(kma.conf("test"),"TEST")
            m.attach(cached=lambda key,ttl,make:(key,ttl,make()))
            self.assertEqual(m.cached("sample",42,lambda:5),("sample",42,5))
            self.assertEqual(kma.conf("test"),"TEST")


class WeatherKrClockTests(unittest.TestCase):
    def test_clock(self):
        from weather_kr import clock as c
        from datetime import timezone
        self.assertEqual(c.epoch("197001010900"),0)
        self.assertEqual(c.epoch("197001010900",timezone.utc),32400)
        self.assertEqual(c.epoch("202302290900"),0)
        self.assertEqual(c.kst_now(7,10).minute%10,0)
        self.assertEqual(c.utc_now(0,60).minute,0)
        self.assertEqual(len(c.ymd(c.kst_now())),12)
        self.assertRegex(c.today(),r"^\d{4}-\d{2}-\d{2}$")


class WeatherKrLayersTests(unittest.TestCase):
    def test_layers(self):
        from weather_kr import layers as m
        from unittest.mock import patch,Mock
        maker=Mock(side_effect=m.KmaError("temporary"))
        live=m.layer("sample",90,maker,["x"])
        with patch.object(m,"BAD",{}),patch.object(m,"conf",side_effect=["",True,True]), \
             patch.object(m,"cached",side_effect=lambda name,ttl,make:make()):
            self.assertEqual(live({})["need"],"kma_key")
            maker.assert_not_called()
            for _ in range(2):
                with self.assertRaises(m.KmaError):
                    live({})
            maker.assert_called_once()


class WeatherKrRegistryTests(unittest.TestCase):
    def test_registry(self):
        from weather_kr.registry import LIVE
        from weather_kr.tsunami.layer import live_tsunami
        import kma
        self.assertIs(kma.LIVE,LIVE)
        self.assertEqual(len(LIVE),21)
        self.assertTrue(all(name.startswith("kma_") and callable(handler) for name,handler in LIVE.items()))
        self.assertIs(LIVE["kma_tsunami"],live_tsunami)


class WeatherKrRegistrationTests(unittest.TestCase):
    def test_registration(self):
        import kma
        from weather_kr import hooks,hub,usage
        from weather_kr.tsunami.service import tsunami_state
        self.assertIs(kma.conf,hooks.conf)
        self.assertIs(kma.attach,hooks.attach)
        self.assertIs(kma.hub_text,hub.hub_text)
        self.assertIs(kma.usage,usage.usage)
        self.assertIs(kma.tsunami_state,tsunami_state)
        self.assertEqual([r.path for r in kma.router.routes],[
            "/kma/usage","/kma/catalog","/kma/item/{item_id}","/kma/call/{item_id}","/kma/tsunami",
        ])
