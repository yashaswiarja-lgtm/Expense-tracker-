"""
Backward-compatible categorization.

Prefer `transaction_categorizer.categorize_transaction` for new code (Food, Travel, ...).
This module maps to legacy lowercase slugs used by earlier routes.
"""

from __future__ import annotations

from app.services.transaction_categorizer import categorize as legacy_categorize_from_new


def categorize(merchant: str | None, sms_text: str) -> str:
    return legacy_categorize_from_new(merchant, sms_text)
