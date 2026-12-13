import unittest


class WeatherKrObservationsAwsTests(unittest.TestCase):
    def test_aws(self):
        from weather_kr.observations import aws as m
        line="202501011200,1,10,6,0,0,90,-9,-7.5,0,0,10,20,30,50,1,2,-10"
        result=m.parse_aws(line+"\n"+line.replace(",1,",",2,",1),{},{"1":[128,36,"sample"]})
        row,=result["rows"]
        self.assertEqual(result["miss"],1)
        self.assertEqual(row[3:8],[-7.5,50,6,10,190])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsAsosTests(unittest.TestCase):
    def test_asos(self):
        from weather_kr.observations import asos as m
        fields=["202501011200","1","7","6"]+["1"]*42
        fields[-14]="2000"
        fields[-21]="5"
        result=m.parse_asos(" ".join(fields)+"\nshort",{"1":[128,36,"sample"]})
        row,=result["rows"]
        self.assertEqual(row[7:9],[70,250])
        self.assertEqual(row[13:15],[20,5])
        self.assertEqual(m.parse_asos(" ".join(fields),{})["rows"],[])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsVisibilityTests(unittest.TestCase):
    def test_visibility(self):
        from weather_kr.observations import visibility as m
        result=m.parse_vis("202501011200 12 126 36 0 4200 -9 -9 30",{"12":[126,36,"sample"]})
        row,=result["rows"]
        self.assertEqual(row[2:6],["sample",4.2,"안개",30])
        self.assertEqual(m.ww_ko(75),"눈")
        self.assertEqual(m.ww_ko(None),"")
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsCloudsTests(unittest.TestCase):
    def test_clouds(self):
        from weather_kr.observations import clouds as m
        result=m.parse_cloud("202501011200,12,126,36,200,800,-9,7",{},{"12":[126,36,"sample"]})
        row,=result["rows"]
        self.assertEqual(row[2:7],["sample",7,200,800,None])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsRoadTests(unittest.TestCase):
    def test_road(self):
        from weather_kr.observations import road as m
        line="202501011200,12,관측소,노선,1,36,126,1,2,-1.5,5000,72,0,0,-3,180,6"
        result=m.parse_road(line+"\n"+line.replace("202501011200","0"))
        row,=result["rows"]
        self.assertEqual(row[:8],[126,36,"관측소","노선",2,-1.5,-3,5])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsDustTests(unittest.TestCase):
    def test_dust(self):
        from weather_kr.observations import dust as m
        result=m.parse_pm10("202501011200,1,32\n202501011100,1,50\n202501011300,1,-9\n202501011300,2,70",{"1":[126,36,"sample"]})
        row,=result["rows"]
        self.assertEqual(row[3],32)
        self.assertEqual(result["miss"],1)
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsUvTests(unittest.TestCase):
    def test_uv(self):
        from weather_kr.observations import uv as m
        result=m.parse_uv("TIME 1 B A EUV UVB UVA\n202501011200 1 0 0 1 4 7",{},{"1":[126,36,"sample"]})
        row,=result["rows"]
        self.assertEqual(row[2:5],["sample",4,7])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsNorthTests(unittest.TestCase):
    def test_north(self):
        from weather_kr.observations import north as m
        result=m.parse_nko("202501011200 47001 -5 0 0 1 18 3 0 40 0 10 2 0 0 1 1010",{"1":[126,39,"sample"]})
        row,=result["rows"]
        self.assertEqual(row[3:8],[-5,40,3,180,0])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsBoundsTests(unittest.TestCase):
    def test_bounds(self):
        from weather_kr.observations.bounds import EAST_ASIA
        self.assertEqual(EAST_ASIA,(100,0,165,60))
