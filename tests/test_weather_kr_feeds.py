import unittest


class WeatherKrSourcesSurfaceTests(unittest.TestCase):
    def test_surface(self):
        from weather_kr.sources import surface as m
        from unittest.mock import patch
        with patch.object(m,"hub_text",return_value="") as source,patch.object(m,"stations",return_value={}) as lookup:
            self.assertEqual(m.make_aws()["rows"],[])
            self.assertEqual(m.make_asos()["rows"],[])
            self.assertEqual([c.args[2] for c in source.call_args_list],["aws","asos"])
            self.assertEqual([c.args[0] for c in lookup.call_args_list],["AWS","SFC","SFC"])
            self.assertTrue(source.call_args.args[1]["tm"].endswith("00"))


class WeatherKrSourcesVisibilityTests(unittest.TestCase):
    def test_visibility(self):
        from weather_kr.sources import visibility as m
        from unittest.mock import patch
        from datetime import datetime
        with patch.object(m,"hub_text",return_value="") as source,patch.object(m,"stations",return_value={}) as lookup, \
             patch.object(m,"kst_now",return_value=datetime(2025,1,1,10,15)) as now:
            m.make_vis()
            m.make_cloud()
            self.assertEqual([c.args[2] for c in source.call_args_list],["vis","cloud"])
            self.assertEqual([c.args[0] for c in lookup.call_args_list],["AWS","SFC"]*2)
            self.assertEqual(source.call_args.args[1]["tm2"],"202501011015")
            self.assertEqual([c.args for c in now.call_args_list],[(3,),(3,)])


class WeatherKrSourcesRoadsTests(unittest.TestCase):
    def test_roads(self):
        from weather_kr.sources import roads as m
        from unittest.mock import patch
        with patch.object(m,"hub_text",return_value="") as source:
            self.assertFalse(m.make_road()["rows"])
            path,params,tag=source.call_args.args
            self.assertTrue(path.endswith("road_stn_obs.php"))
            self.assertEqual((params["mode"],params["tm1"][-1],tag),("3","0","road"))


class WeatherKrSourcesEnvironmentTests(unittest.TestCase):
    def test_environment(self):
        from weather_kr.sources import environment as m
        from unittest.mock import patch
        with patch.object(m,"hub_text",return_value="") as source,patch.object(m,"stations",return_value={}) as lookup:
            m.make_pm10()
            m.make_uv()
            self.assertEqual([c.args[0] for c in lookup.call_args_list],["SFC","AWS","UV","SFC","AWS"])
            first,second=source.call_args_list
            self.assertEqual(set(first.args[1]),{"tm1","tm2"})
            self.assertTrue(second.args[1]["tm"].endswith("00"))


class WeatherKrSourcesNorthTests(unittest.TestCase):
    def test_north(self):
        from weather_kr.sources import north as m
        from unittest.mock import patch
        from datetime import datetime
        with patch.object(m,"hub_text",return_value="") as source,patch.object(m,"stations",return_value={}), \
             patch.object(m,"kst_now",return_value=datetime(2025,1,1,11)):
            m.make_nko()
            self.assertEqual(source.call_args.args[1]["tm"],"202501010900")


class WeatherKrSourcesMarineTests(unittest.TestCase):
    def test_marine(self):
        from weather_kr.sources import marine as m
        from unittest.mock import patch
        from datetime import datetime
        with patch.object(m,"hub_text",return_value="") as source, \
             patch.object(m,"kst_now",side_effect=[datetime(2025,1,1,10),datetime(2025,1,1,9)]):
            m.make_sea()
            m.make_kship()
            self.assertEqual([c.args[2] for c in source.call_args_list],["sea","kship","kship"])
            self.assertEqual(source.call_args.args[1]["tm"],"202501010900")


class WeatherKrSourcesGtsTests(unittest.TestCase):
    def test_gts(self):
        from weather_kr.sources import gts as m
        from unittest.mock import patch
        with patch.object(m,"hub_text",return_value="") as source:
            m.make_gts_ship()
            m.make_gts_buoy()
            self.assertEqual([c.args[2] for c in source.call_args_list],["gts_ship","gts_buoy"])
            for call in source.call_args_list:
                self.assertEqual(call.kwargs["cap"],6000000)
                self.assertTrue(call.args[1]["tm"].endswith("00"))


class WeatherKrSourcesEventsTests(unittest.TestCase):
    def test_events(self):
        from weather_kr.sources import events as m
        from unittest.mock import patch
        from datetime import datetime
        with patch.object(m,"hub_text",return_value="") as source,patch.object(m,"kst_now",return_value=datetime(2025,1,1)) as now:
            self.assertEqual(m.make_lgt()["rows"],[])
            self.assertEqual(m.make_eqk()["rows"],[])
            self.assertEqual([c.args[2] for c in source.call_args_list],["lgt","eqk"])
            self.assertEqual([c.args for c in now.call_args_list],[(60,),(),(43200,),()])


class WeatherKrSourcesAviationTests(unittest.TestCase):
    def test_aviation(self):
        from weather_kr.sources import aviation as m
        from unittest.mock import patch
        from datetime import datetime
        with patch.object(m,"hub_text",return_value="") as source,patch.object(m,"stations",return_value={}) as lookup, \
             patch.object(m,"utc_now",return_value=datetime(2025,1,1)) as now:
            m.make_amos()
            m.make_amdar()
            lookup.assert_called_once_with("AIR")
            self.assertEqual([c.args[2] for c in source.call_args_list],["amos","amdar"])
            self.assertEqual([c.args for c in now.call_args_list],[(720,60),(-60,60)])


class WeatherKrSourcesUpperTests(unittest.TestCase):
    def test_upper(self):
        from weather_kr.sources import upper as m
        from unittest.mock import patch
        from datetime import datetime
        with patch.object(m,"hub_text",return_value="") as source,patch.object(m,"stations",return_value={}) as lookup, \
             patch.object(m,"utc_now",return_value=datetime(2025,1,1,5)):
            m.make_upper()
            m.make_wpf()
            self.assertEqual([c.args[0] for c in lookup.call_args_list],["UPP","WPF"])
            self.assertEqual([c.args[1]["tm"] for c in source.call_args_list[:2]],["202501010000","202412311200"])


class WeatherKrSourcesTyphoonsTests(unittest.TestCase):
    def test_typhoons(self):
        from weather_kr.sources import typhoons as m
        from unittest.mock import patch
        with patch.object(m,"hub_text",return_value="") as source,patch.object(m,"cached",side_effect=lambda _,ttl,load:load()) as cache:
            result=m.make_typ()
            self.assertEqual(result["points"]["rows"],[])
            self.assertEqual(result["track"]["features"],[])
            self.assertEqual(cache.call_args.args[:2],("kma:typ_names",21600))
            self.assertEqual(source.call_count,2)


class WeatherKrTyphoonLayersTests(unittest.TestCase):
    def test_typhoon_layers(self):
        from weather_kr import typhoon_layers as m
        from unittest.mock import patch
        with patch.object(m,"conf",side_effect=["","",True,True]),patch.object(m,"guarded",return_value={"points":1,"track":2}) as load:
            self.assertEqual(m.live_typ({})["rows"],[])
            self.assertEqual(m.live_typ_track({})["features"],[])
            load.assert_not_called()
            self.assertEqual((m.live_typ({}),m.live_typ_track({})),(1,2))
            a,b=load.call_args_list
            self.assertEqual(a,b)
