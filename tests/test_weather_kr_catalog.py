import unittest


class WeatherKrCatalogPolicyTests(unittest.TestCase):
    def test_catalog_policy(self):
        from weather_kr.catalog_policy import allowed_params,RE_VALUE,CAPS
        item={"sample":{"a":"","b":"","authKey":""},"params":[["b"],["c"],["ServiceKey"],["bad-name"],[]]}
        self.assertEqual(allowed_params(item),["a","b","c"])
        self.assertTrue(RE_VALUE.fullmatch("한글 2025-01"))
        self.assertFalse(RE_VALUE.fullmatch("x"*81))
        self.assertEqual(CAPS["file"],40000000)


class WeatherKrCatalogTests(unittest.TestCase):
    def test_catalog(self):
        from weather_kr import catalog as m
        from unittest.mock import patch
        with patch.object(m,"CAT",{"mtime":None}):
            catalog=m.catalog()
            self.assertEqual(len(catalog["items"]),658)
            self.assertEqual([row[0] for row in catalog["list"]],list(catalog["items"]))
            self.assertIs(m.catalog()["items"],catalog["items"])


class WeatherKrTablePreviewTests(unittest.TestCase):
    def test_table_preview(self):
        from weather_kr.table_preview import guess_table
        self.assertIsNone(guess_table("# Header\n"))
        self.assertIsNone(guess_table("single"))
        self.assertEqual(guess_table("# a,b,c\n1,2,3,=\n4,5,6,=",1),
                         {"head":["a","b","c"],"rows":[["1","2","3"]],"more":True,"lines":2})
        self.assertEqual(guess_table("# a b\n1 2")["rows"],[["1","2"]])


class WeatherKrUsageRouteTests(unittest.TestCase):
    def test_usage_route(self):
        from weather_kr import usage_route as m
        from unittest.mock import patch
        with patch.object(m,"usage",return_value={"calls":4}) as used:
            self.assertEqual(m.get_usage(),{"calls":4})
            used.assert_called_once()


class WeatherKrCatalogRouteTests(unittest.TestCase):
    def test_catalog_route(self):
        from weather_kr import catalog_route as m
        from unittest.mock import patch
        with patch.object(m,"catalog",return_value={"list":[1],"items":{"a":2}}),patch.object(m,"usage",return_value={"calls":3}):
            self.assertEqual(m.get_catalog(),{"usage":{"calls":3},"items":[1]})


class WeatherKrItemRouteTests(unittest.TestCase):
    def test_item_route(self):
        from weather_kr import item_route as m
        from unittest.mock import patch
        sample=dict(id="1",cat="c",sub="s",group="g",name="sample",kind="text",path="/sample",
                    params=[["tm","date","format"],["authKey","unused",""]],sample={"tm":"20250101"})
        with patch.object(m,"catalog",return_value={"items":{"1":sample}}):
            with self.assertRaises(m.HTTPException) as err:
                m.get_item("2")
            self.assertEqual(err.exception.status_code,404)
            result=m.get_item("1")
            self.assertEqual(result["params"],[["tm","20250101","date","format"]])
            self.assertEqual(set(result["now"]),{"kst","utc"})
