"""
Beginner-friendly SMS Transaction Extractor
==========================================

Goal:
    Convert messy SMS text into structured transaction JSON:
        - amount
        - merchant
        - type (debit/credit)

Design choices:
    - Regex is used for *amount* (reliable, fast).
    - spaCy is used for *merchant extraction* (via a small rule-based pipeline).
    - If spaCy is not installed, we fall back to a simple regex-based merchant extractor.

This module is intentionally simple and easy to extend.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from typing import Literal

TransactionType = Literal["debit", "credit", "unknown"]


# -----------------------------
# 1) Regex for amount detection
# -----------------------------
# Matches: "INR 450", "Rs.1200", "₹ 300", "INR 1,250.50"
AMOUNT_RE = re.compile(
    # Note: order matters. Put the most permissive numeric pattern first to avoid partial matches
    r"(?P<currency>(?:INR|Rs\.?|₹))\s*(?P<amount>[0-9]+(?:,[0-9]{3})*(?:\.[0-9]{1,2})?)",
    re.IGNORECASE,
)


# -----------------------------------
# 2) Simple cues for debit / credit
# -----------------------------------
DEBIT_CUES = ("debited", "spent", "purchase", "paid", "withdrawn", "dr", "txn of")
CREDIT_CUES = ("credited", "received", "deposit", "cr", "refund")


# ---------------------------------------------------------
# 3) Regex fallback for merchant (used if spaCy not present)
# ---------------------------------------------------------
MERCHANT_FALLBACK_RE = re.compile(
    r"(?:at|on|to|from)\s+(?P<merchant>[A-Za-z0-9][A-Za-z0-9 &._-]{2,})",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Transaction:
    """Structured transaction output."""

    amount: float
    merchant: str | None
    type: TransactionType

    def to_json(self) -> str:
        """Return a JSON string (useful for APIs/logging)."""
        return json.dumps(asdict(self), ensure_ascii=False)


def _extract_amount(text: str) -> float:
    """Extract numeric amount using regex. Raises ValueError if missing."""
    m = AMOUNT_RE.search(text)
    if not m:
        raise ValueError("Amount not found")

    raw_amount = m.group("amount").replace(",", "")
    try:
        return float(raw_amount)
    except ValueError as e:
        raise ValueError(f"Invalid amount format: {raw_amount}") from e


def _infer_type(text: str) -> TransactionType:
    """Infer debit/credit from common keywords."""
    t = text.lower()
    if any(c in t for c in DEBIT_CUES):
        return "debit"
    if any(c in t for c in CREDIT_CUES):
        return "credit"
    return "unknown"


def _clean_merchant(s: str) -> str:
    """Clean up extracted merchant string (remove trailing location/date words)."""
    s = s.strip()
    # Remove trailing parts that often appear after merchant
    s = re.split(r"\b(on|at|ref|txn|avl|bal)\b", s, flags=re.IGNORECASE)[0].strip()
    # Keep it short and neat
    return s[:60].strip(" ,.-")


def _extract_merchant_with_spacy(text: str) -> str | None:
    """
    Extract merchant using spaCy.

    We keep it light: a blank English pipeline + EntityRuler patterns.
    This works without downloading large ML models and is easy to understand.
    """
    try:
        import spacy
    except Exception:
        return None

    nlp = spacy.blank("en")

    # EntityRuler lets us tag spans using patterns.
    ruler = nlp.add_pipe("entity_ruler")  # type: ignore[assignment]

    # Patterns capture phrases after "at/on/to/from" as an ORG-like entity.
    # Example: "debited at Starbucks Hyderabad" -> merchant span includes Starbucks Hyderabad
    patterns = [
        # spaCy token patterns support IS_ALPHA/IS_DIGIT etc. (IS_ALNUM is not supported in patterns)
        {"label": "MERCHANT", "pattern": [{"LOWER": {"IN": ["at", "on", "to", "from"]}}, {"IS_ALPHA": True, "OP": "+"}]},
    ]
    ruler.add_patterns(patterns)  # type: ignore[arg-type]

    doc = nlp(text)

    # Take the first MERCHANT entity if present.
    for ent in doc.ents:
        if ent.label_ == "MERCHANT":
            merchant = ent.text
            # Remove the leading preposition word (at/on/to/from)
            merchant = re.sub(r"^(at|on|to|from)\s+", "", merchant, flags=re.IGNORECASE).strip()
            merchant = _clean_merchant(merchant)
            return merchant or None
    return None


def _extract_merchant_fallback(text: str) -> str | None:
    """Regex fallback merchant extractor (works even without spaCy)."""
    m = MERCHANT_FALLBACK_RE.search(text)
    if not m:
        return None
    merchant = _clean_merchant(m.group("merchant"))
    return merchant or None


def extract_transaction(text: str) -> dict:
    """
    Main function:
        Input: raw SMS string
        Output: JSON-like dict {amount, merchant, type}
    """
    amount = _extract_amount(text)
    txn_type = _infer_type(text)

    # Prefer spaCy extraction; if unavailable or empty, fall back to regex.
    merchant = _extract_merchant_with_spacy(text) or _extract_merchant_fallback(text)

    return {"amount": amount, "merchant": merchant, "type": txn_type}

