"""
Transaction categorization (rule-based + optional ML + user feedback).

Output categories: Food, Travel, Shopping, Bills, Entertainment, Others
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Literal

# Public category names (as you want them in the UI / API).
Category = Literal["Food", "Travel", "Shopping", "Bills", "Entertainment", "Others"]

# -----------------------------------------------------------------------------
# 1) Keyword dictionary — easy to update without touching code logic
#    Keys are display categories. Values are lowercase keywords (merchant or text).
# -----------------------------------------------------------------------------
CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "Food": [
        "starbucks",
        "dominos",
        "domino's",
        "mcdonald",
        "kfc",
        "pizza",
        "swiggy",
        "zomato",
        "cafe",
        "coffee",
        "restaurant",
        "biryani",
        "subway",
        "burger",
        "food",
    ],
    "Travel": [
        "uber",
        "ola",
        "rapido",
        "irctc",
        "metro",
        "flight",
        "airlines",
        "makemytrip",
        "goibibo",
        "redbus",
        "hotel",
        "oyo",
        "taxi",
        "cab",
    ],
    "Shopping": [
        "amazon",
        "flipkart",
        "myntra",
        "ajio",
        "nykaa",
        "meesho",
        "snapdeal",
        # Avoid bare "shop" — substring of "recharge" etc.; use phrases / boundaries in matcher
        "shopping",
        "mall",
        "online store",
    ],
    "Bills": [
        "electric",
        "electricity",
        "water",
        "gas",
        "broadband",
        "recharge",
        "bill",
        "utility",
        "jio",
        "airtel",
        "vi ",
        "bsnl",
        "postpaid",
        "prepaid",
        "insurance",
        "lic",
        "emi",
        "loan",
    ],
    "Entertainment": [
        "netflix",
        "prime video",
        "amazon prime",
        "hotstar",
        "spotify",
        "youtube",
        "cinema",
        "movie",
        "bookmyshow",
        "gaming",
        "playstation",
    ],
}


def _normalize(s: str) -> str:
    """Lowercase and strip for matching."""
    return s.strip().lower()


def _build_keyword_lookup() -> dict[str, str]:
    """
    Map each keyword -> category (first keyword wins if duplicate).
    Used for fast substring lookup.
    """
    lookup: dict[str, str] = {}
    for category, keywords in CATEGORY_KEYWORDS.items():
        for kw in keywords:
            k = _normalize(kw)
            if k and k not in lookup:
                lookup[k] = category
    return lookup


# Precomputed once at import (fast lookup).
_KEYWORD_TO_CATEGORY: dict[str, str] = _build_keyword_lookup()


def _keyword_present(text: str, kw: str) -> bool:
    """
    True if keyword appears in text without false positives like 'jio' inside 'ajio'.

    - Multi-word phrases: simple substring (e.g. 'prime video').
    - Single token: word-boundary match (whole word only).
    """
    kw = _normalize(kw)
    if not kw:
        return False
    text = _normalize(text)
    if " " in kw:
        return kw in text
    # Whole-word match for single tokens
    return re.search(rf"(?<!\w){re.escape(kw)}(?!\w)", text) is not None


def _match_rules(merchant: str | None, text: str | None) -> str:
    """
    Rule-based category matching.
    Combines merchant + text and matches keywords (longest first).
    """
    combined = _normalize(f"{merchant or ''} {text or ''}")
    if not combined:
        return "Others"

    m = _normalize(merchant or "")

    # 1) Longest keyword first (e.g. 'prime video' before 'movie')
    for kw, cat in sorted(_KEYWORD_TO_CATEGORY.items(), key=lambda x: -len(x[0])):
        if _keyword_present(combined, kw):
            return cat

    # 2) Exact merchant-only match (e.g. merchant is exactly "jio")
    if m:
        for kw, cat in _KEYWORD_TO_CATEGORY.items():
            if kw == m:
                return cat

    return "Others"


# -----------------------------------------------------------------------------
# Optional ML: sklearn classifier trained on synthetic examples from keywords.
# If sklearn is not installed, ML is skipped and rules-only is used.
# -----------------------------------------------------------------------------
def _try_ml_predict(merchant: str | None, text: str | None) -> str | None:
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import Pipeline
    except ImportError:
        return None

    # Build tiny training set from CATEGORY_KEYWORDS (same words as positives per class).
    X: list[str] = []
    y: list[str] = []
    for cat, words in CATEGORY_KEYWORDS.items():
        for w in words:
            X.append(w)
            y.append(cat)

    if len(X) < 5:
        return None

    pipe = Pipeline(
        [
            ("tfidf", TfidfVectorizer(max_features=200, ngram_range=(1, 2))),
            ("clf", LogisticRegression(max_iter=500, random_state=42)),
        ]
    )
    pipe.fit(X, y)
    combined = f"{merchant or ''} {text or ''}".strip()
    if not combined:
        return None
    pred = pipe.predict([combined])[0]
    return pred if pred in CATEGORY_KEYWORDS else None


def _get_feedback_path() -> Path:
    """Path to JSON file storing user overrides (merchant -> category)."""
    # .../backend/app/services/this_file.py -> backend/
    base = Path(__file__).resolve().parent.parent.parent
    data_dir = base / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir / "user_category_feedback.json"


def load_user_feedback() -> dict[str, str]:
    """
    Load saved user corrections: normalized merchant key -> category.
    """
    path = _get_feedback_path()
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            return {str(k): str(v) for k, v in raw.items()}
    except (json.JSONDecodeError, OSError):
        pass
    return {}


def save_user_feedback(merchant: str, category: str) -> None:
    """
    Store user correction: when user fixes a category, reuse it next time.
    """
    key = _normalize(merchant)
    if not key:
        return
    valid = set(CATEGORY_KEYWORDS.keys()) | {"Others"}
    if category not in valid:
        return
    feedback = load_user_feedback()
    feedback[key] = category
    path = _get_feedback_path()
    path.write_text(json.dumps(feedback, indent=2, ensure_ascii=False), encoding="utf-8")


def categorize_transaction(
    merchant: str | None,
    text: str | None = None,
    *,
    use_ml: bool = False,
) -> str:
    """
    Main API: return one of Food, Travel, Shopping, Bills, Entertainment, Others.

    1) User feedback override (if merchant was corrected before)
    2) Rule-based keyword matching
    3) Optional ML (LogisticRegression on TF-IDF) if use_ml=True and sklearn installed
    """
    # 1) User feedback wins
    m = _normalize(merchant or "")
    if m:
        feedback = load_user_feedback()
        if m in feedback:
            return feedback[m]

    # 2) Rules
    rule_cat = _match_rules(merchant, text)
    if rule_cat != "Others":
        return rule_cat

    # 3) Optional ML (only when rules say Others and user asked for ML)
    if use_ml:
        ml_cat = _try_ml_predict(merchant, text)
        if ml_cat:
            return ml_cat

    return "Others"


# Backward-compatible alias for older code
def categorize(merchant: str | None, sms_text: str) -> str:
    """Legacy: returns lowercase category slug for old API; map to new names."""
    cat = categorize_transaction(merchant, sms_text)
    lower_map = {
        "Food": "food",
        "Travel": "travel",
        "Shopping": "shopping",
        "Bills": "utilities",
        "Entertainment": "entertainment",
        "Others": "other",
    }
    return lower_map.get(cat, "other")
