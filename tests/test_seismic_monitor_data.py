import unittest

from monitor_fixture import _monitor_code


class SeismicMonitorTimesTests(unittest.TestCase):
    def test_times(self):
        if not _monitor_code(self, "times"):
            return
        from seismic.monitor.times import stamp,parse
        import jp_quake
        from datetime import timedelta
        t=parse("20250301000000")
        self.assertEqual(t.utcoffset(),timedelta(hours=9))
        self.assertEqual(stamp(t-timedelta(seconds=1)),"20250228235959")
        self.assertIs(jp_quake.parse,parse)
        with self.assertRaises(ValueError):
            parse("20250230000000")


class SeismicMonitorStateTests(unittest.TestCase):
    def test_state(self):
        if not _monitor_code(self, "state"):
            return
        from seismic.monitor import state as m
        self.assertEqual(len({id(v) for v in (m.LOCK,m.LINE,m.SLOCK)}),3)
        self.assertEqual(len({id(v) for v in (m.EEW,m.PICS,m.KEEP)}),3)
        with m.LINE:
            self.assertTrue(m.LINE.locked())
            self.assertFalse(m.LOCK.locked())
            self.assertFalse(m.SLOCK.locked())


class SeismicMonitorClientTests(unittest.TestCase):
    def test_client(self):
        if not _monitor_code(self, "client"):
            return
        from seismic.monitor import client as m
        from unittest.mock import patch
        with patch.dict(m.LAST,at=8.0),patch.object(m.time,"time",return_value=8.04),patch.object(m.time,"sleep") as pause,patch.object(m.HTTP,"get") as get:
            self.assertIs(m.get("/sample",2),get.return_value)
            get.assert_called_once_with(m.KMONI+"/sample",timeout=2)
            self.assertAlmostEqual(pause.call_args.args[0],0.08)
            get.side_effect=ValueError("sample address")
            with self.assertRaises(RuntimeError) as exc:
                m.get("/sample")
            self.assertNotIn("sample",str(exc.exception))
            self.assertEqual(m.LAST["at"],8.04)


class SeismicMonitorClockTests(unittest.TestCase):
    def test_clock(self):
        if not _monitor_code(self, "clock"):
            return
        from seismic.monitor import clock as m
        from unittest.mock import patch
        import jp_quake
        self.assertIs(jp_quake.now_t,m.now_t)
        with patch.dict(m.CLOCK,offset=None,at=0.0,error=""),patch.object(m.time,"time",return_value=100.0) as now,patch.object(m,"get") as get:
            get.side_effect=ValueError()
            with self.assertRaises(RuntimeError):
                m.now_t()
            get.side_effect=None
            get.return_value.json.return_value={"latest_time":"2025/01/01 00:00:00"}
            self.assertEqual(m.now_t(),"20241231235959")
            now.return_value+=5
            self.assertEqual(m.now_t(),"20250101000004")
            self.assertEqual(get.call_count,2)
            now.return_value+=11
            get.side_effect=ValueError()
            self.assertEqual(m.now_t(),"20250101000015")
            self.assertTrue(m.CLOCK["error"])
            self.assertEqual(m.CLOCK["at"],106)


class SeismicMonitorEarlyTests(unittest.TestCase):
    def test_early(self):
        if not _monitor_code(self, "early"):
            return
        from seismic.monitor import early as m
        from unittest.mock import patch
        import jp_quake
        self.assertIs(m.eew_at,jp_quake.eew_at)
        with patch.dict(m.EEW,{},clear=True),patch.object(m,"get") as get:
            get.return_value.json.return_value={}
            self.assertIsNone(m.eew_at("1"))
            self.assertIsNone(m.eew_at("1"))
            get.assert_called_once()
            get.return_value.json.return_value={"result":{"status":"success"},"report_time":"sample","unknown":2,"report_num":3}
            row=m.eew_at("2")
            self.assertEqual(set(row),set(m.EEW_FIELDS))
            self.assertEqual(row["report_num"],"3")
            self.assertIs(m.eew_at("2"),row)


class SeismicMonitorPicturesTests(unittest.TestCase):
    def test_pictures(self):
        if not _monitor_code(self, "pictures"):
            return
        from seismic.monitor import pictures as m
        from unittest.mock import patch
        with patch.dict(m.PICS,{},clear=True),patch.object(m,"get") as get:
            get.return_value.status_code=200
            get.return_value.content=b"not a GIF"
            self.assertIsNone(m.picture("rt","20250101000000"))
            self.assertFalse(m.PICS)
            get.return_value.content=b"GIF-test"
            m.PICS.update({("rt",f"{n:014}"):b"old" for n in range(241)})
            self.assertEqual(m.picture("rt","20250101000000"),b"GIF-test")
            self.assertEqual(m.picture("rt","20250101000000"),b"GIF-test")
            self.assertEqual(get.call_count,2)
            self.assertEqual(len(m.PICS),122)
            self.assertNotIn(("rt","00000000000000"),m.PICS)


class SeismicMonitorDistanceTests(unittest.TestCase):
    def test_distance(self):
        if not _monitor_code(self, "distance"):
            return
        from seismic.monitor.distance import km
        a,b=(35,138),(36,139)
        self.assertEqual(km(a,a),0)
        self.assertAlmostEqual(km(a,(36,138)),111.32)
        self.assertAlmostEqual(km(a,b),km(b,a))


class SeismicMonitorThresholdsTests(unittest.TestCase):
    def test_thresholds(self):
        if not _monitor_code(self, "thresholds"):
            return
        from seismic.monitor import thresholds as m
        self.assertEqual((m.NEAR_KM,m.RISE,m.FLOOR,m.MIN_PTS),(60,1,-0.5,3))
        self.assertEqual((m.EVENT_HOLD,m.APART_KM,m.SHOW_FROM),(60,300,0.5))


class SeismicMonitorNeighborsTests(unittest.TestCase):
    def test_neighbors(self):
        if not _monitor_code(self, "neighbors"):
            return
        from seismic.monitor.neighbors import neighbors
        lst=[[0]*4+[lat,lon] for lat,lon in ((35.39,139.19),(35.41,139.21),(36.8,140.6))]
        self.assertEqual(neighbors(lst),[[1],[0],[]])
        self.assertEqual(neighbors([]),[])


class SeismicMonitorStationsTests(unittest.TestCase):
    def test_stations(self):
        if not _monitor_code(self, "stations"):
            return
        from seismic.monitor import stations as m
        from unittest.mock import patch,mock_open
        from pathlib import Path
        import jp_quake
        self.assertEqual(Path(m.POINTS_FILE),Path(jp_quake.__file__).parent/"atlas_data/jp_quake/points.json")
        with patch.dict(m.PTS,list=None,error="",near=None),patch("builtins.open",mock_open(read_data='{"source":"sample","points":[[1,2,3,4,35,139]]}')) as file:
            self.assertEqual(len(m.points()),1)
            self.assertIs(m.PTS["list"],m.points())
            self.assertEqual(m.PTS["near"],[[]])
            self.assertEqual(m.PTS["about"],"sample")
            file.assert_called_once()
        with patch.dict(m.PTS,list=None,error=""),patch("builtins.open",side_effect=OSError("sample")):
            self.assertIsNone(m.points())
            self.assertIn("OSError",m.PTS["error"])
            self.assertNotIn("sample",m.PTS["error"])


class SeismicMonitorColorsTests(unittest.TestCase):
    def test_colors(self):
        if not _monitor_code(self, "colors"):
            return
        from seismic.monitor.colors import scale
        self.assertEqual(scale(0,0,0),0)
        self.assertEqual(scale(250,250,250),0)
        self.assertEqual(scale(10,0,0),0)
        self.assertAlmostEqual(scale(255,0,0),0.890229)
        self.assertGreater(scale(255,255,0),scale(0,0,255))


class SeismicMonitorPixelsTests(unittest.TestCase):
    def test_pixels(self):
        if not _monitor_code(self, "pixels"):
            return
        from seismic.monitor.pixels import read_image
        from PIL import Image
        import io
        with io.BytesIO() as buf,Image.new("RGBA",(2,1)) as pic:
            pic.putpixel((0,0),(255,0,0,255))
            pic.save(buf,"PNG")
            lst=[[0]*6+[x,0] for x in (0,1,2,-1)]
            self.assertEqual(read_image(buf.getvalue(),lst),[5.9,None,None,None])
