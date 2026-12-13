import unittest


class TranslationNumbersDigitsTests(unittest.TestCase):
    def test_digits(self):
        from translation_numbers.digits import digits
        self.assertEqual(digits("१२३\u200b۱۲٣４"),"123 1234")
        self.assertEqual(digits("e\u0301²"),"é²")
