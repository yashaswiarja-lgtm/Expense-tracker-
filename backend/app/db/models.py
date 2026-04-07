from __future__ import annotations

import uuid
from datetime import UTC, datetime

from geoalchemy2 import Geometry
from sqlalchemy import DateTime, Float, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    raw_sms: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(32), default="sms", index=True)

    amount: Mapped[float] = mapped_column(Float)
    currency: Mapped[str] = mapped_column(String(8), default="INR")

    merchant: Mapped[str | None] = mapped_column(String(255), index=True, nullable=True)
    transaction_type: Mapped[str] = mapped_column(String(32), index=True)  # debit|credit|unknown
    category: Mapped[str] = mapped_column(String(64), index=True)

    # Optional location
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    location_source: Mapped[str | None] = mapped_column(String(32), nullable=True)  # sms|merchant_map|gps|unknown

    # PostGIS geometry for spatial queries (EPSG:4326)
    geom: Mapped[str | None] = mapped_column(Geometry(geometry_type="POINT", srid=4326), nullable=True)

    # Extracted entities / debug data
    nlp: Mapped[dict] = mapped_column(JSONB, default=dict)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True)


Index("ix_transactions_geom_gist", Transaction.geom, postgresql_using="gist")

