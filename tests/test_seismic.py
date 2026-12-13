import unittest


class SeismicReportsTests(unittest.TestCase):
    def test_reports(self):
        from seismic import reports as m
        from unittest.mock import patch
        import jp_quake,main
        self.assertIs(jp_quake.layer_jma,m.layer_jma)
        self.assertIs(jp_quake.LAYERS["jp_jma"],m.layer_jma)
        if len(main.app.routes)==81:
            self.assertEqual(set(jp_quake.LAYERS),{"jp_jma"})
            self.assertFalse(jp_quake.router.routes)
            self.assertFalse(hasattr(jp_quake,"eew_at"))
        else:
            self.assertEqual(set(jp_quake.LAYERS),{"jp_jma","jp_shake","jp_eew"})
            self.assertEqual(len(jp_quake.router.routes),5)
            self.assertTrue(callable(jp_quake.eew_at))
        sample=dict(eid="sample",at="2025-01-01T00:00:00Z",rdt="2025-01-01T00:05:00Z",cod="+32.4+130.6-10000/",maxi="5-",mag="6.0")
        with patch.dict(m.JMA,at=0,rows=None,error=""),patch.object(m.requests,"get") as get,patch.object(m.time,"time",return_value=1735690000):
            get.return_value.json.return_value=[sample]
            data=m.layer_jma({})
            row,=data["rows"]
            self.assertEqual(row[:3],[130.6,32.4,6])
            self.assertEqual(row[5:8],[10,"5-","5약"])
            self.assertEqual(m.layer_jma({})["rows"],[row])
            self.assertEqual(get.call_count,1)


class SeismicLabelsTests(unittest.TestCase):
    def test_labels(self):
        from seismic.labels import PREF_KO,SHINDO_KO
        self.assertEqual(len(PREF_KO),48)
        self.assertEqual(PREF_KO[13],"도쿄")
        self.assertEqual(PREF_KO[47],"오키나와")
        self.assertEqual([SHINDO_KO[k] for k in ("5-","5+","6-","6+")],["5약","5강","6약","6강"])


class SeismicHypocenterTests(unittest.TestCase):
    def test_hypocenter(self):
        from seismic.hypocenter import where
        self.assertEqual(where("+32.4+130.6-10000/"),(32.4,130.6,10))
        self.assertEqual(where("-33.5-174.25/"),(-33.5,-174.25,None))
        self.assertIsNone(where(None))


class SeismicCombineTests(unittest.TestCase):
    def test_combine(self):
        from seismic.combine import merge_bulletins
        sample={"eid":"1","rdt":"a","at":"time","cod":"+34+131-5000/","anm":"sample"}
        later={"eid":"1","rdt":"b","maxi":"5-","ttl":"test"}
        skipped={"eid":"2","rdt":"c","ift":"取消"}
        data=merge_bulletins([later,sample,skipped])
        self.assertEqual(set(data),{"1"})
        self.assertEqual(data["1"]["lat"],34)
        self.assertEqual(data["1"]["depth"],5)
        self.assertEqual(data["1"]["maxi"],"5-")
        self.assertEqual(data["1"]["ttl"],"test")
