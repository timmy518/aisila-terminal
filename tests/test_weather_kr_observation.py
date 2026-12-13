import unittest


class WeatherKrObservationsSeaTests(unittest.TestCase):
    def test_sea(self):
        from weather_kr.observations import sea as m
        line="B,202501011200,12,부이,127,35,2.1,270,6,8,10,11,1010,50"
        result=m.parse_sea(line.replace("2.1,","0.5,")+"\n"+line)
        row,=result["rows"]
        self.assertEqual(row[3:9],["해양기상부이",10,2.1,6,270,90])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsShipsTests(unittest.TestCase):
    def test_ships(self):
        from weather_kr.observations import ships as m
        line="202501011200 50 127 35 270 8 2 4 0 -2 0 0 0 0 55 1011 1 12 0 2"
        result=m.parse_kship(line+"\n"+line.replace("1200","1100").replace("127","124")+"\n"+line.replace("50 127 35","51 0 0"))
        row,=result["rows"]
        self.assertEqual(row[:5],[127,35,"관측 선박 50",-2,55])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsGtsShipsTests(unittest.TestCase):
    def test_gts_ships(self):
        from weather_kr.observations import gts_ships as m
        line="202501011200 SHIP 35 127 "+" ".join(["2"]*27)
        result=m.parse_gts_ship(line+"\n"+line.replace("127","80")+"\n"+line.replace("127","130"))
        self.assertEqual([r[0] for r in result["rows"]],[127,130])
        row=result["rows"][0]
        self.assertEqual(row[1:4],[35,"SHIP",2])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsGtsBuoysTests(unittest.TestCase):
    def test_gts_buoys(self):
        from weather_kr.observations import gts_buoys as m
        line="202501011200 51 127 35 0 0 0 90 7 -4 0 0 1010 0 0 0 0 12"
        result=m.parse_gts_buoy(line+"\n"+line.replace("127","180"))
        row,=result["rows"]
        self.assertEqual(row[3:6],[12,-4,7])
        self.assertIsNone(row[9])
        self.assertEqual(m.parse_gts_buoy(line,box=(0,0,1,1))["rows"],[])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsAirportsTests(unittest.TestCase):
    def test_airports(self):
        from weather_kr.observations import airports as m
        line="1 202501011200 650 900 500 400 100 -12 -90 48 10110 10000 0 0 0 0 0 0 0 0 0 180 0 0 32 70 0"
        result=m.parse_amos(line,{"1":[127,35,"sample"]})
        row,=result["rows"]
        self.assertEqual(row[3:8],[650,400,100,-1.2,-9])
        self.assertEqual(row[10:14],[3.2,180,0,7])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsAircraftTests(unittest.TestCase):
    def test_aircraft(self):
        from weather_kr.observations import aircraft as m
        result=m.parse_amdar("202501011200,128,37,1100,-10,270,10,0,0,A,0,AAA,BBB")
        row,=result["rows"]
        self.assertEqual(row[2:9],["AAA→BBB 1100m",1100,-10,5.1,270,90,"상승"])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsUpperTests(unittest.TestCase):
    def test_upper(self):
        from weather_kr.observations import upper as m
        result=m.parse_upper("202501011200 47001 850 0 -5 0 190 3\n202501011200 47001 300 0 -37 0 270 18\n202501011200 47001 150 0 -38 0 180 20",{"1":[127,36,"sample"]})
        row,=result["rows"]
        self.assertEqual(row[3:9],[-5,None,None,-37,None,None])
        self.assertEqual(row[11:16],[18,None,270,90,150])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsWindProfileTests(unittest.TestCase):
    def test_wind_profile(self):
        from weather_kr.observations import wind_profile as m
        result=m.parse_wpf("202501011200 1 680 70 2\n202501011200 1 475 40 7\n202501011200 1 1510 180 8",{"1":[127,35,"sample"]})
        row,=result["rows"]
        self.assertEqual(row[3:12],[7,40,8,180,None,None,None,None,0])
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsLightningTests(unittest.TestCase):
    def test_lightning(self):
        from weather_kr.observations import lightning as m
        line="1 2025-01-01 12:00:00 0 sample 127 35 0 -23.5 0 1"
        result=m.parse_lgt(line+"\n"+line.replace("12:00:00","12:00:01"),limit=1)
        row,=result["rows"]
        self.assertEqual(row[3:6],[-23.5,23.5,"대지 방전"])
        self.assertEqual(result["shown"],2)
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsQuakesTests(unittest.TestCase):
    def test_quakes(self):
        from weather_kr.observations import quakes as m
        import kma
        result=m.parse_eqk("3 202501011210 1 202501011200 3.1 36 127 시험 지역,최대진도 Ⅳ(가),Ⅲ(나),참고\n문구,수정,=")
        row,=result["rows"]
        self.assertEqual(row[:7],[127,36,"시험 지역",3.1,"최대진도 Ⅳ(가), Ⅲ(나)","국내","참고 문구"])
        self.assertIs(kma.parse_eqk,m.parse_eqk)
        self.assertEqual(len(row),len(result["cols"]))


class WeatherKrObservationsTyphoonsTests(unittest.TestCase):
    def test_typhoons(self):
        from weather_kr.observations import typhoons as m
        names=m.parse_typ_names("2025 1 0 0 0 0 예시")
        rows=[
            "1 2025 1 1 12 0 202501020000 34 129 N 10 970 25 330 160 0 0 0 앞바다",
            "0 2025 1 1 0 0 202501011200 33 128 N 12 970 25 330 160 0 0 0 앞바다",
            "0 2025 1 1 0 0 202501010000 32 127 N 15 970 25 330 160 0 0 0 앞바다",
        ]
        table,geo=m.parse_typ("\n".join(rows),names)
        self.assertEqual(len(table["rows"]),3)
        self.assertEqual(table["rows"][0][-1],"제1호 태풍 예시")
        past,future=geo["features"]
        self.assertEqual(past["geometry"]["coordinates"],[[127,32],[128,33]])
        self.assertEqual(future["geometry"]["coordinates"],[[128,33],[129,34]])
