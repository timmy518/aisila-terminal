import unittest


class ResearchTipranksTests(unittest.TestCase):
    def test_tipranks(self):
        from research import tipranks as t
        from unittest.mock import patch
        with patch.object(t.requests, "post") as post:
            r = post.return_value
            r.status_code = 200
            r.headers = {"content-type": "text/event-stream"}
            r.content = b'data: {"id":2}\ndata: {"id":1, "result":{"structuredContent":{"result":["example"]}}}\n'
            self.assertEqual(t.tipranks_tool("sample", {}, "example"), ["example"])
            r.status_code = 429
            with self.assertRaises(RuntimeError):
                t.tipranks_tool("sample", {}, "example")


class ResearchTipranksSiteTests(unittest.TestCase):
    def test_tipranks_site(self):
        from research import tipranks_site as t
        import main
        from unittest.mock import patch
        with patch.dict(t.TR_SITE, skip=0, last=0), patch.object(t.SESSION, "get") as get:
            get.return_value.status_code = 404
            with self.assertRaises(LookupError):
                t.load_tipranks_site("ABC")
            self.assertEqual(get.call_count, int(len(main.app.routes) == 86))


class ResearchAnalystTests(unittest.TestCase):
    def test_analyst(self):
        from research import analyst as a
        from unittest.mock import patch
        nq = {"consensusOverview": {"buy": 2, "hold": 1, "sell": 1, "priceTarget": 123}}
        with patch.object(a, "yahoo_summary", return_value={}), patch.object(a, "load_tipranks_site", side_effect=LookupError), \
             patch.object(a, "nasdaq_api", return_value=nq) as requested:
            self.assertEqual(a.load_stock_analyst("123456.KQ")["source"], "yahoo")
            requested.assert_not_called()
            data = a.load_stock_analyst("ABC")
            self.assertEqual((data["source"], data["count"], data["mean"], data["score"]), ("nasdaq", 4, 123, 2.5))


class ResearchRatingsTests(unittest.TestCase):
    def test_ratings(self):
        from research import ratings as r
        from unittest.mock import patch
        from fastapi import HTTPException
        with patch.object(r, "tipranks_key", return_value="") as key, patch.object(r, "tipranks_tool", return_value=[1]) as request, \
             patch.dict(r.TIPRANKS, cache={}):
            self.assertEqual(r.tipranks_status(), {"enabled": False})
            with self.assertRaises(HTTPException):
                r.fetch_tipranks_ratings("ABC")
            self.assertEqual(r.get_tipranks_ratings("ABC"), {"rows": None})
            request.assert_not_called()
            key.return_value = "example"
            first = r.fetch_tipranks_ratings("abc")
            self.assertEqual(r.fetch_tipranks_ratings("ABC"), first)
            self.assertEqual(r.get_tipranks_ratings("ABC"), first)
            request.assert_called_once()


class ResearchRecommendationsTests(unittest.TestCase):
    def test_recommendations(self):
        from research.recommendations import recommendations
        data={"financialData":{"numberOfAnalystOpinions":8,"targetMeanPrice":{"raw":104}},"recommendationTrend":{"trend":[{"strongBuy":3,"buy":2,"hold":1,"sell":1,"strongSell":1}]},"upgradeDowngradeHistory":{"history":[{"firm":str(i)} for i in range(91)]}}
        value=recommendations(data)
        self.assertEqual((value["count"],value["mean"],value["buy"],value["sell"]),(8,104,5,2))
        self.assertEqual(len(value["recent"]),80)
        self.assertEqual(value["recent"][-1]["firm"],"79")
        self.assertEqual(recommendations({})["count"],0)


class ResearchConsensusTests(unittest.TestCase):
    def test_consensus(self):
        from research.consensus import apply_consensus
        whole={"mean":121,"count":21}
        for counts,rating in [((3,0,0),"strong_buy"),((1,1,0),"buy"),((0,1,0),"hold"),((0,1,1),"underperform"),((0,0,1),"sell")]:
            out={"source":"old"}
            c=dict(zip(("buy","hold","sell"),counts),priceTarget=99)
            apply_consensus({"consensusOverview":c,"historicalConsensus":[{"y":100,"x":10},{}]},out,whole)
            self.assertEqual((out["source"],out["rating"],out["all"]),("nasdaq",rating,whole))
            self.assertEqual(len(out["trend"]),1)
        out={"source":"old"}
        apply_consensus({"consensusOverview":{"priceTarget":30}},out,None)
        self.assertEqual(out,{"source":"old"})


class ResearchRatingLabelsTests(unittest.TestCase):
    def test_rating_labels(self):
        from research.rating_labels import TR_SITE_ACTION,TR_SITE_RATING
        self.assertEqual([TR_SITE_ACTION[a] for a in ("upgraded","downgraded","resumed")],["up","down","init"])
        self.assertEqual(TR_SITE_RATING["moderateSell"],"underperform")
        self.assertEqual(TR_SITE_RATING["strongBuy"],"strong_buy")


class ResearchTargetMeanTests(unittest.TestCase):
    def test_target_mean(self):
        from research.target_mean import target_mean
        summary={"total":2,"priceTarget":{"value":106}}
        models={"stocks":[{"_id":"X"},{"_id":"abc","analystRatings":{"all":summary}}]}
        self.assertEqual(target_mean(models,"ABC"),(summary,106))
        with self.assertRaises(RuntimeError):
            target_mean(models,"X")


class ResearchRatingOrderTests(unittest.TestCase):
    def test_rating_order(self):
        from research.rating_order import rating_order
        data={"stocks_extra":[{"_id":"abc","analysts":{"ratings":["b","a"]}}],"ratings":[{"_id":"a","date":"2025"},{"_id":"b","date":"2024"},{"_id":"c","date":"2026"}]}
        ratings,shown=rating_order(data,"ABC")
        self.assertEqual([r["_id"] for r in ratings],["c","a","b"])
        self.assertEqual(shown,{"b":0,"a":1})


class ResearchRatingHistoryTests(unittest.TestCase):
    def test_rating_history(self):
        from research.rating_history import rating_history
        item=dict(_id="a",expert={"uid":1},date="2025-01-01T00:00:00Z",action="upgraded",priceTarget={"value":11},oldPriceTarget=10)
        experts=[{"_id":1,"firm":"sample","rank":{"rank":0.9}},{"_id":2,"firm":"no","aiModel":True},{"_id":3}]
        ratings=[item,dict(item,date="bad"),dict(item,expert={"uid":2}),dict(item,expert={"uid":3})]
        row,=rating_history({"experts":experts,"ratings":ratings},"X")
        self.assertEqual((row["stars"],row["action"],row["pt"],row["ptPrior"]),(4.5,"up",11,10))
