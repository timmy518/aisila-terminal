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
