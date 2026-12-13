import unittest


class MonitoringDatasetsPeopleTests(unittest.TestCase):
    def test_people(self):
        from monitoring.datasets import people as p
        from unittest.mock import patch
        with patch.object(p, "read_set", return_value={"rows": []}), patch.object(p, "sparql", return_value=[]), patch("time.sleep"):
            result = p.build_people()
            self.assertEqual(len(result["cols"]), 9)
            self.assertEqual(result["rows"], [])


class MonitoringDatasetsSanctionsTests(unittest.TestCase):
    def test_sanctions(self):
        from monitoring.datasets import sanctions as s
        from unittest.mock import patch
        with patch.object(s, "fetch") as read, patch.object(s.requests, "get", side_effect=OSError()), patch("builtins.print"):
            read.return_value.content = b"type,risk,caption\nOTHER,,Sample"
            self.assertEqual(s.build_sanctions(), {"imo": {}, "reg": {}, "mmsi": {}})


class MonitoringDatasetsListingsTests(unittest.TestCase):
    def test_listings(self):
        from monitoring.datasets import listings as l
        from unittest.mock import patch
        with patch.object(l, "read_set", return_value={"mmsi": {"1": "a"}, "imo": {"2": "b"}}) as read:
            self.assertEqual(l.ship_listed(1, 2), "a")
            self.assertEqual(l.ship_listed(0, 2), "b")
            read.side_effect = ValueError()
            self.assertIsNone(l.ship_listed(1, None))


class MonitoringDatasetsLeadersTests(unittest.TestCase):
    def test_leaders(self):
        from monitoring.datasets.leaders import leader_rows
        from unittest.mock import patch,Mock
        land={"XX":["XX","","Example",0,10,20]}
        person={"iso":"XX","p":"example/Q1","en":"A"}
        query=Mock(side_effect=[[person,dict(person),{"p":"example/Q0","iso":"XX"}],[dict(person,ko="가")]])
        with patch("time.sleep") as sleep:
            rows=leader_rows(land,query)
            self.assertEqual([(r[0],r[2],r[3],r[-1]) for r in rows],[(10,"A","국가원수","Q1"),(10.35,"가","정부수반","Q1")])
            self.assertEqual(sleep.call_count,2)


class MonitoringDatasetsTermsTests(unittest.TestCase):
    def test_terms(self):
        from monitoring.datasets.terms import term_starts
        from unittest.mock import patch,Mock
        data=[{"iso":"X","start":"2025-01-02"},{"iso":"Y","start":"2023-01-02"},{"iso":"Y","start":"2022-01-02"}]
        query=Mock(side_effect=[data,[{"iso":"X","start":"2023-08-01"}]])
        with patch("time.sleep"):
            self.assertEqual(term_starts(query),{"X":"2023-08-01","Y":"2023-01-02"})


class MonitoringDatasetsAppointmentsTests(unittest.TestCase):
    def test_appointments(self):
        from monitoring.datasets.appointments import latest_appointments
        from unittest.mock import patch,Mock
        old={"iso":"XX","start":"2024-01-01"}
        new={"iso":"XX","start":"2025-01-01"}
        query=Mock(side_effect=[[old],ValueError("offline"),[new,old]])
        with patch("time.sleep"):
            self.assertEqual(latest_appointments("Q1",query),{"XX":new})
            self.assertEqual(query.call_count,3)


class MonitoringDatasetsCabinetTests(unittest.TestCase):
    def test_cabinet(self):
        from monitoring.datasets.cabinet import append_terms
        rows=[]
        land={"XX":["XX","","Example",0,10,20]}
        best={"XX":{"en":"A","p":"example/Q7","start":"2025-01-02T00:00:00"}}
        for starts in ({},{"XX":"2025-01-03"},{"XX":"2025-01-02"}):
            append_terms(rows,land,best,starts,"예시",0.7)
        self.assertEqual(rows,[[10.7,20,"A","예시","Example","XX","A","","Q7"]])
