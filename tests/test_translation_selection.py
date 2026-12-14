import unittest


class TranslationLinksTests(unittest.TestCase):
    def test_links(self):
        from translation.links import _link_only
        url = "https" + "://example.org/a"
        self.assertTrue(_link_only(url))
        self.assertTrue(_link_only("RT: " + url))
        self.assertFalse(_link_only("report " + url))
        self.assertFalse(_link_only(""))


class TranslationBatchesTests(unittest.TestCase):
    def test_batches(self):
        from translation.batches import TR_BATCH, TR_BATCH_CHARS, _tr_chunks
        self.assertEqual(_tr_chunks([]), [])
        self.assertEqual(list(map(len, _tr_chunks(["a"] * (TR_BATCH + 1)))), [TR_BATCH, 1])
        texts = ["a" * TR_BATCH_CHARS, "b", "c" * (TR_BATCH_CHARS + 1)]
        self.assertEqual(_tr_chunks(texts), [[s] for s in texts])


class TranslationPromptsTests(unittest.TestCase):
    def test_prompts(self):
        from translation.prompts import TR_PROMPT, TR_PROMPT_SOCIAL
        suffix = TR_PROMPT[TR_PROMPT.index("Use the terms Korean financial media use"):]
        self.assertTrue(TR_PROMPT_SOCIAL.endswith(suffix))
        self.assertIn("@handles", TR_PROMPT_SOCIAL)


class TranslationCacheTests(unittest.TestCase):
    def test_cache(self):
        from translation import cache as c
        from unittest.mock import patch
        from pathlib import Path
        import tempfile, json
        with tempfile.TemporaryDirectory() as tmp, patch.dict(c.TR, cache=None):
            path, log = Path(tmp, "main.json"), Path(tmp, "delta.jsonl")
            path.write_text('{"first": "먼저"}', encoding="utf-8")
            log.write_text('["more", "추가"]\n["bad"', encoding="utf-8")
            with patch.object(c, "TR_FILE", str(path)), patch.object(c, "TR_LOG", str(log)), patch.object(c, "TR_CACHE_MAX", 2):
                data = c._tr_cache()
                self.assertEqual(data, {"first": "먼저", "more": "추가"})
                data["latest"] = "최근"
                c.TR["saved_at"] = 0
                c._tr_save({"latest": "최근"})
                self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"more": "추가", "latest": "최근"})
                self.assertEqual(log.read_bytes(), b"")


class TranslationPrepareTests(unittest.TestCase):
    def test_prepare(self):
        from translation import prepare as p
        from unittest.mock import patch
        titles = ["first", "second"]
        with patch.object(p.claude_tr, "prep", side_effect=str.upper):
            self.assertEqual(p._tr_prep(titles), ["FIRST", "SECOND"])
        with patch.object(p, "claude_tr", None):
            self.assertEqual(p._tr_prep(titles), ["first", "second"])


class TranslationLocalTitlesTests(unittest.TestCase):
    def test_local_titles(self):
        from translation.local_titles import keep_local
        from translation.links import TR_LINK_KO
        link="https"+"://example.org"
        out={}
        self.assertEqual(keep_local(["한국어","123","@sample #tag",link,"see "+link,"뉴스 Test"],out),["see "+link,"뉴스 Test"])
        self.assertEqual(out,{"한국어":"한국어","123":"123","@sample #tag":"@sample #tag",link:TR_LINK_KO})


class TranslationTitleSourcesTests(unittest.TestCase):
    def test_title_sources(self):
        from translation import title_sources as m
        from unittest.mock import patch
        news=[dict(title="market",lang="en",id=1),dict(title="other",lang="de",id=2)]
        with patch.dict(m.NEWS_ALL,items=[]),patch.dict(m.NEWS_SCOPE,core={1}),patch.object(m.NEWS,"data",news),patch.object(m.SOCIAL,"data",[dict(title="other",lang="fr")]):
            self.assertEqual(m.title_sources(),({"market":"en","other":"fr"},{"market"},{"other"}))
            m.NEWS_ALL["items"]=[dict(title="all",lang="es")]
            self.assertEqual(m.title_sources()[0],{"all":"es","other":"fr"})


class TranslationAudienceTests(unittest.TestCase):
    def test_audience(self):
        from translation.audience import audience_tools
        from translation.prompts import TR_PROMPT, TR_PROMPT_SOCIAL
        prompt,split=audience_tools({"post","reply"})
        groups=split(["post","one","two","reply"])
        self.assertEqual(groups,[["one","two"],["post","reply"]])
        self.assertEqual([prompt(g) for g in groups],[TR_PROMPT,TR_PROMPT_SOCIAL])
        self.assertEqual(split([]),[])
