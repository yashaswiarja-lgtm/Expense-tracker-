from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from dateutil import parser as date_parser

TransactionType = Literal["debit", "credit", "unknown"]


AMOUNT_RE = re.compile(
    r"(?P<currency>(?:INR|Rs\.?|₹))\s*(?P<amount>[0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)",
    re.IGNORECASE,
)

# Common debit/credit cues in Indian bank SMS
DEBIT_CUES = ("debited", "spent", "purchase", "paid", "withdrawn", "dr", "txn of", "sent")
CREDIT_CUES = ("credited", "received", "deposit", "cr", "refund")

# Merchant-ish patterns
MERCHANT_RE = re.compile(
    r"(?:at|to|in|on)\s+(?P<merchant>[A-Z0-9][A-Z0-9 &._-]{2,})",
    re.IGNORECASE,
)

DATE_RE = re.compile(
    r"(?P<date>(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4})|(?:\d{1,2}\s+[A-Za-z]{3,9}\s+\d{2,4})|(?:[A-Za-z]{3,9}\s+\d{1,2},\s*\d{4}))",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ExtractedTransaction:
    amount: float
    currency: str
    merchant: str | None
    transaction_type: TransactionType
    occurred_at: datetime
    nlp_debug: dict


def _parse_amount(text: str) -> tuple[float | None, str | None, dict]:
    m = AMOUNT_RE.search(text)
    if not m:
        return None, None, {"amount_match": None}
    raw_amount = m.group("amount")
    currency = m.group("currency").upper().replace(".", "")
    normalized = raw_amount.replace(",", "")
    try:
        amount = float(normalized)
    except ValueError:
        return None, None, {"amount_match": m.group(0), "amount_parse_error": raw_amount}
    return amount, "INR" if "INR" in currency or "RS" in currency or "₹" in currency else currency, {"amount_match": m.group(0)}


def _infer_type(text: str) -> TransactionType:
    t = text.lower()
    if any(cue in t for cue in DEBIT_CUES):
        return "debit"
    if any(cue in t for cue in CREDIT_CUES):
        return "credit"
    return "unknown"


def _parse_merchant(text: str) -> tuple[str | None, dict]:
    m = MERCHANT_RE.search(text)
    if not m:
        return None, {"merchant_match": None}
    merchant = m.group("merchant").strip()
    # cleanup common trailing parts
    merchant = re.split(r"(?:\s+ref|\s+upi|\s+txn|\s+avl|\s+bal)", merchant, flags=re.IGNORECASE)[0].strip()
    merchant = merchant[:255]
    return merchant, {"merchant_match": m.group(0)}


def _parse_datetime(text: str, fallback: datetime) -> tuple[datetime, dict]:
    m = DATE_RE.search(text)
    if not m:
        return fallback, {"date_match": None}
    raw = m.group("date")
    try:
        dt = date_parser.parse(raw, fuzzy=True)
        # if parsed dt has no tz, keep naive; backend stores timezone-aware in DB driver; acceptable for MVP
        return dt, {"date_match": raw}
    except Exception:
        return fallback, {"date_match": raw, "date_parse_error": True}


def extract_from_sms(sms_text: str, received_at: datetime | None = None) -> ExtractedTransaction:
    received_at = received_at or datetime.now(UTC)
    amount, currency, amount_dbg = _parse_amount(sms_text)
    if amount is None or currency is None:
        raise ValueError("Could not extract amount/currency from SMS")

    merchant, merch_dbg = _parse_merchant(sms_text)
    txn_type = _infer_type(sms_text)
    occurred_at, date_dbg = _parse_datetime(sms_text, fallback=received_at)

    nlp_debug = {
        "parser": "rules_v1",
        "amount": amount_dbg,
        "merchant": merch_dbg,
        "date": date_dbg,
        "type": txn_type,
    }
    return ExtractedTransaction(
        amount=amount,
        currency=currency,
        merchant=merchant,
        transaction_type=txn_type,
        occurred_at=occurred_at,
        nlp_debug=nlp_debug,
    )

