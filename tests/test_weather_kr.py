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
