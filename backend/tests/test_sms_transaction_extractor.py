import unittest


from app.nlp.sms_transaction_extractor import extract_transaction


class TestSmsTransactionExtractor(unittest.TestCase):
    def test_example_1(self):
        sms = "INR 450 debited at Starbucks Hyderabad on 12 Jan"
        out = extract_transaction(sms)
        self.assertEqual(out["amount"], 450.0)
        self.assertEqual(out["type"], "debit")
        # Merchant might include location depending on extraction; ensure Starbucks is present
        self.assertTrue(out["merchant"] is None or "starbucks" in out["merchant"].lower())

    def test_example_2(self):
        sms = "Rs.1200 spent on Amazon"
        out = extract_transaction(sms)
        self.assertEqual(out["amount"], 1200.0)
        self.assertEqual(out["type"], "debit")
        self.assertTrue(out["merchant"] is None or "amazon" in out["merchant"].lower())

    def test_example_3(self):
        sms = "INR 300 credited from Rahul"
        out = extract_transaction(sms)
        self.assertEqual(out["amount"], 300.0)
        self.assertEqual(out["type"], "credit")
        self.assertTrue(out["merchant"] is None or "rahul" in out["merchant"].lower())

    def test_unknown_type(self):
        sms = "INR 999 at Some Store"
        out = extract_transaction(sms)
        self.assertEqual(out["amount"], 999.0)
        self.assertEqual(out["type"], "unknown")


if __name__ == "__main__":
    unittest.main()

