import unittest


class TranslationNumbersDigitsTests(unittest.TestCase):
    def test_digits(self):
        from translation_numbers.digits import digits
        self.assertEqual(digits("१२३\u200b۱۲٣４"),"123 1234")
        self.assertEqual(digits("e\u0301²"),"é²")


class TranslationNumbersIndianTests(unittest.TestCase):
    def test_indian(self):
        from translation_numbers.indian import intl_units
        for a,b in [("Rs 1,793 crore","Rs 17.93 billion"),("99 lakh","9.9 million"),("₹1L cr","₹1 trillion"),("४००० करोड़","40 billion")]:
            self.assertEqual(intl_units(a),b)


class TranslationNumbersDecimalTests(unittest.TestCase):
    def test_decimal(self):
        from translation_numbers.decimal import num, alts
        self.assertEqual(num("1.234,5",True),1234.5)
        self.assertEqual(num("1,234.5",False),1234.5)
        self.assertEqual(num("1\u202f234\u00a0567",False),1234567)
        self.assertEqual(alts("23,000",False),[23000,23])
        self.assertEqual(alts("23,000",True),[23,23000])


class TranslationNumbersCombineTests(unittest.TestCase):
    def test_combine(self):
        from translation_numbers.combine import merge
        seq = [(20000,True,0,2),(5000,False,3,7)]
        self.assertEqual(merge(seq,plain_tail=1),[(25000,True)])
        self.assertEqual(merge(seq,plain_tail=0),[(20000,True),(5000,False)])
        self.assertEqual(merge([]),[])


class TranslationNumbersKoreanTests(unittest.TestCase):
    def test_korean(self):
        from translation_numbers.korean import ko_values
        self.assertEqual(ko_values("제12조 2항"),[(12,False),(2,False)])
        self.assertEqual(ko_values("2억 5천만"),[(250000000,True)])
        self.assertEqual(ko_values("2026.12.01"),[(2026,False),(12,False),(1,False)])
        self.assertEqual(ko_values("25 조정"),[(25,False)])


class TranslationNumbersScalesTests(unittest.TestCase):
    def test_scales(self):
        from translation_numbers import scales as s
        self.assertEqual(s.SCALE_ALL["billion"],1e9)
        self.assertEqual(s.SCALE_LANG["de"]["billion"],1e12)
        self.assertIn("de",s.COMMA_DECIMAL)
        self.assertNotIn("en",s.COMMA_DECIMAL)
        self.assertIn(("mil millones",1e9),s.PHRASES)


class TranslationNumbersPatternsTests(unittest.TestCase):
    def test_patterns(self):
        from translation_numbers import patterns as p
        import re
        self.assertTrue(re.fullmatch(p.RANGE," to "))
        self.assertTrue(re.fullmatch(p.NUM,"1,234.56"))
        self.assertFalse(re.match(p.WORD,"$"))
        self.assertIn("and",p.CONJ)
        self.assertNotIn("9876",p.LINKS.sub(" ", "x "+"https"+"://example.invalid/9876"))


class TranslationNumbersEastAsianTests(unittest.TestCase):
    def test_east_asian(self):
        from translation_numbers.east_asian import CJK_BIG, CJK_SMALL, LATIN_SCALE
        self.assertEqual(CJK_BIG["亿"],CJK_BIG["億"])
        self.assertEqual(CJK_BIG["万"],CJK_BIG["萬"])
        self.assertEqual(CJK_SMALL["千"],1000)
        self.assertEqual(LATIN_SCALE["bn"],1e9)


class TranslationNumbersWordsTests(unittest.TestCase):
    def test_words(self):
        from translation_numbers.words import bare_scales
        self.assertIn(1e6,bare_scales("two million","en-US"))
        self.assertIn(1e12,bare_scales("Billion","de"))
        self.assertEqual(bare_scales("億万","ja"),{1e8,1e4})


class TranslationNumbersCurrencyTests(unittest.TestCase):
    def test_currency(self):
        from translation_numbers.currency import WON_AMOUNT, WON_SRC, OTHER_CUR
        self.assertTrue(WON_AMOUNT.search("30억 원"))
        self.assertTrue(WON_SRC.search("KRW 300"))
        self.assertTrue(OTHER_CUR.search("$300"))
        self.assertFalse(WON_AMOUNT.search("30 원인"))


class TranslationNumbersCjkTests(unittest.TestCase):
    def test_cjk(self):
        from translation_numbers.cjk import cjk_values
        self.assertEqual(cjk_values("15億3000万"),[([1530000000],True,"")])
        self.assertEqual(cjk_values("24年"),[([24,2024,1924],False,"")])
        self.assertEqual(cjk_values("2 million"),[([2000000],True,"")])


class TranslationNumbersNormalizeTests(unittest.TestCase):
    def test_normalize(self):
        from translation_numbers.normalize import normalize_text
        for text,lang,expected in [("miliyan 3","ha","3 miliyan"),("2 de milioane","ro","2 milioane"),("3 mil 100","pt","3100"),("5 mil 600","es","5600")]:
            self.assertEqual(normalize_text(text,lang),expected)


class TranslationNumbersTokensTests(unittest.TestCase):
    def test_tokens(self):
        from translation_numbers.tokens import number_tokens
        self.assertEqual(number_tokens("12:30",False,{}),[])
        self.assertEqual(number_tokens("fy26",False,{})[0][0],[26,1926,2026,2025])
        self.assertEqual(number_tokens("3m",False,{})[0][0],[3,3000000])
        self.assertEqual(number_tokens("$3m",False,{})[0][0],[3000000])


class TranslationNumbersRangesTests(unittest.TestCase):
    def test_ranges(self):
        from translation_numbers.ranges import resolve_ranges
        from translation_numbers.tokens import number_tokens
        table = {"million":1e6,"thousand":1e3}
        def parse(s):
            return resolve_ranges(s,number_tokens(s,False,table))
        self.assertEqual(parse("5-7 million")[0][0],[5,5000000])
        self.assertEqual(parse("3 million and 40 thousand"),[([3040000,3000000],True,"3")])


class TranslationNumbersSourceTests(unittest.TestCase):
    def test_source(self):
        from translation_numbers.source import src_values
        self.assertEqual(src_values("2 Billion","de-DE")[0][0],[2e12])
        self.assertEqual(src_values("2 billion","en-US")[0][0],[2e9])
        self.assertEqual(src_values("23,000","en")[0][0],[23000,23])
        self.assertEqual(src_values("3 mil 100","pt")[0][0],[3100])
        self.assertEqual(src_values("15億3000万","ja")[0][0],[1530000000])


class TranslationNumbersToleranceTests(unittest.TestCase):
    def test_tolerance(self):
        from translation_numbers.tolerance import close
        self.assertTrue(close(12,12,False))
        self.assertFalse(close(100,99,False))
        self.assertTrue(close(100,97,True))
        self.assertFalse(close(100,96,True))
        self.assertFalse(close(0,1,True))


class TranslationNumbersMeasuresTests(unittest.TestCase):
    def test_measures(self):
        from translation_numbers.measures import imperial_values
        self.assertEqual(imperial_values("35 miles at 40 mph","en"),{35,40})
        self.assertIn(1.5,imperial_values("1,5 feet","de"))
        self.assertFalse(imperial_values("2 mi","pt"))


class TranslationNumbersMissingTests(unittest.TestCase):
    def test_missing(self):
        from translation_numbers.missing import missing_number
        from translation_numbers.source import src_values
        from translation_numbers.korean import ko_values
        def check(s,k):
            return missing_number(s,k,"en",src_values(s,"en"),ko_values(k))
        self.assertIsNone(check("15","오후 3시"))
        self.assertIsNone(check("25 miles","40km"))
        self.assertIsNone(check("2026","올해"))
        self.assertFalse(check("25","다른 값 20")[0])


class TranslationNumbersExtraTests(unittest.TestCase):
    def test_extra(self):
        from translation_numbers.extra import extra_number
        self.assertFalse(extra_number("test","en",[],[(100,False)])[0])
        self.assertTrue(extra_number("test","en",[],[(99,False)])[0])
        self.assertTrue(extra_number("۱۴۰۵","fa",[],[(2026,False)])[0])


class TranslationNumbersContractTests(unittest.TestCase):
    def test_contract(self):
        from numcheck import check, intl_units
        for s,k,l in [("4 mil millones","40억","es"),("15億3000万","15억 3천만","ja"),("FY26","2026년","en"),("2 billion 300 million","23억","en"),("2,5 Mio.","250만","de")]:
            self.assertEqual(check(s,k,l),(True,""))
        self.assertFalse(check("2 million","2000만","en")[0])
        self.assertEqual(check("€2 million","200만 원","en"),(False,"통화가 원으로 바뀜"))
        self.assertEqual(intl_units("1 crore"),"10 million")
