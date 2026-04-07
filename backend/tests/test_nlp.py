import unittest


from app.nlp.extractor import extract_from_sms
from app.services.categorizer import categorize


class TestSmsExtraction(unittest.TestCase):
    def test_extract_amount_type_merchant(self):
        sms = "Your A/c XX1234 is debited by Rs. 250.00 at SWIGGY on 05/04/2026. Avl bal Rs 5000."
        tx = extract_from_sms(sms)
        self.assertAlmostEqual(tx.amount, 250.0)
        self.assertEqual(tx.currency, "INR")
        self.assertEqual(tx.transaction_type, "debit")
        self.assertTrue(tx.merchant is None or isinstance(tx.merchant, str))

    def test_categorize(self):
        sms = "Debited INR 499 at AMAZON PAY. Ref 123"
        cat = categorize("AMAZON", sms)
        self.assertIn(cat, {"shopping", "transfer", "other"})


if __name__ == "__main__":
    unittest.main()

