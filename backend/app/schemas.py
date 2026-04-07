from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


TransactionType = Literal["debit", "credit", "unknown"]


class SmsIngestRequest(BaseModel):
    sms_text: str = Field(min_length=5, max_length=5000)
    received_at: datetime | None = None

    # Optional GPS location from phone at time of SMS/transaction
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)

    # Optional hint: bank sender/id
    sender: str | None = None


class TransactionOut(BaseModel):
    id: UUID
    occurred_at: datetime
    raw_sms: str
    source: str
    amount: float
    currency: str
    merchant: str | None
    transaction_type: TransactionType
    category: str
    latitude: float | None
    longitude: float | None
    location_source: str | None
    nlp: dict


class MapPoint(BaseModel):
    id: UUID
    latitude: float
    longitude: float
    amount: float
    category: str
    merchant: str | None
    occurred_at: datetime


class HeatPoint(BaseModel):
    latitude: float
    longitude: float
    weight: float = 1.0


class InsightsOut(BaseModel):
    total_spent: float
    total_received: float
    by_category: list[dict]
    top_merchants: list[dict]
    top_locations: list[dict]

