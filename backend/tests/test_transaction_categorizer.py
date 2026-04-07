"""Tests for rule-based categorization, feedback, and optional ML."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from app.services import transaction_categorizer as tc


class TestCategorizeTransaction(unittest.TestCase):
    def test_food_keywords(self):
        self.assertEqual(tc.categorize_transaction("Starbucks", None), "Food")
        self.assertEqual(tc.categorize_transaction("Dominos", ""), "Food")
        self.assertEqual(tc.categorize_transaction(None, "paid to Zomato order"), "Food")

    def test_travel_keywords(self):
        self.assertEqual(tc.categorize_transaction("Uber", None), "Travel")
        self.assertEqual(tc.categorize_transaction("Rapido", ""), "Travel")

    def test_shopping_keywords(self):
        self.assertEqual(tc.categorize_transaction("Amazon", None), "Shopping")
        self.assertEqual(tc.categorize_transaction("Flipkart", ""), "Shopping")

    def test_bills_keywords(self):
        self.assertEqual(tc.categorize_transaction("Jio", "recharge bill"), "Bills")

    def test_entertainment_keywords(self):
        self.assertEqual(tc.categorize_transaction("Netflix", None), "Entertainment")

    def test_fallback_others(self):
        self.assertEqual(tc.categorize_transaction("Unknown Shop XYZ", "random text"), "Others")

    def test_user_feedback_overrides_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "user_category_feedback.json"
            path.write_text(json.dumps({"random cafe": "Travel"}), encoding="utf-8")
            with mock.patch.object(tc, "_get_feedback_path", return_value=path):
                # Would normally be Food due to "cafe" in text - but user said Travel
                self.assertEqual(tc.categorize_transaction("Random Cafe", ""), "Travel")

    def test_save_user_feedback(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "user_category_feedback.json"
            with mock.patch.object(tc, "_get_feedback_path", return_value=path):
                tc.save_user_feedback("My Local Store", "Food")
                self.assertEqual(tc.load_user_feedback().get("my local store"), "Food")
                self.assertEqual(tc.categorize_transaction("My Local Store", ""), "Food")


class TestOptionalML(unittest.TestCase):
    def test_ml_only_when_enabled(self):
        # Unknown merchant -> Others without ML
        self.assertEqual(tc.categorize_transaction("XyzUnknown", None, use_ml=False), "Others")

    def test_ml_may_classify_when_sklearn_available(self):
        try:
            import sklearn  # noqa: F401
        except ImportError:
            self.skipTest("sklearn not installed")
        # "swiggy" is in Food training keywords - obscure phrasing might still get Food with ML
        cat = tc.categorize_transaction(None, "payment swiggy delivery", use_ml=True)
        self.assertIn(cat, ("Food", "Others"))


if __name__ == "__main__":
    unittest.main()
