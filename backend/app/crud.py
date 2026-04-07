from __future__ import annotations

from datetime import datetime

from geoalchemy2.shape import from_shape
from shapely.geometry import Point
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Transaction


async def create_transaction(
    db: AsyncSession,
    *,
    occurred_at: datetime,
    raw_sms: str,
    amount: float,
    currency: str,
    merchant: str | None,
    transaction_type: str,
    category: str,
    latitude: float | None,
    longitude: float | None,
    location_source: str | None,
    nlp: dict,
) -> Transaction:
    geom = None
    if latitude is not None and longitude is not None:
        geom = from_shape(Point(float(longitude), float(latitude)), srid=4326)

    tx = Transaction(
        occurred_at=occurred_at,
        raw_sms=raw_sms,
        amount=float(amount),
        currency=currency,
        merchant=merchant,
        transaction_type=transaction_type,
        category=category,
        latitude=latitude,
        longitude=longitude,
        location_source=location_source,
        geom=geom,
        nlp=nlp or {},
    )
    db.add(tx)
    await db.commit()
    await db.refresh(tx)
    return tx


async def list_transactions(db: AsyncSession, *, limit: int = 200, offset: int = 0) -> list[Transaction]:
    q = select(Transaction).order_by(Transaction.occurred_at.desc()).limit(limit).offset(offset)
    res = await db.execute(q)
    return list(res.scalars().all())


async def map_points(db: AsyncSession, *, days: int = 30) -> list[Transaction]:
    q = (
        select(Transaction)
        .where(Transaction.latitude.is_not(None), Transaction.longitude.is_not(None))
        .where(Transaction.occurred_at >= func.now() - func.make_interval(days=days))
        .order_by(Transaction.occurred_at.desc())
    )
    res = await db.execute(q)
    return list(res.scalars().all())


async def heat_points(db: AsyncSession, *, days: int = 30) -> list[dict]:
    # Snap to a small grid and aggregate weights for a lightweight heatmap dataset
    q = (
        select(
            func.round(Transaction.latitude, 3).label("lat"),
            func.round(Transaction.longitude, 3).label("lng"),
            func.count().label("count"),
            func.sum(Transaction.amount).label("amount_sum"),
        )
        .where(Transaction.latitude.is_not(None), Transaction.longitude.is_not(None))
        .where(Transaction.occurred_at >= func.now() - func.make_interval(days=days))
        .group_by(func.round(Transaction.latitude, 3), func.round(Transaction.longitude, 3))
    )
    res = await db.execute(q)
    return [
        {"latitude": float(r.lat), "longitude": float(r.lng), "weight": float(r.amount_sum or 0.0)}
        for r in res.all()
    ]


async def insights(db: AsyncSession, *, days: int = 30) -> dict:
    base = select(Transaction).where(Transaction.occurred_at >= func.now() - func.make_interval(days=days)).subquery()

    spent_q = select(func.coalesce(func.sum(base.c.amount), 0.0)).where(base.c.transaction_type == "debit")
    recv_q = select(func.coalesce(func.sum(base.c.amount), 0.0)).where(base.c.transaction_type == "credit")

    by_cat_q = (
        select(base.c.category, func.count().label("count"), func.sum(base.c.amount).label("amount"))
        .where(base.c.transaction_type == "debit")
        .group_by(base.c.category)
        .order_by(func.sum(base.c.amount).desc())
        .limit(10)
    )

    by_merch_q = (
        select(base.c.merchant, func.count().label("count"), func.sum(base.c.amount).label("amount"))
        .where(base.c.transaction_type == "debit")
        .where(base.c.merchant.is_not(None))
        .group_by(base.c.merchant)
        .order_by(func.sum(base.c.amount).desc())
        .limit(10)
    )

    top_loc_q = (
        select(
            func.round(base.c.latitude, 3).label("lat"),
            func.round(base.c.longitude, 3).label("lng"),
            func.count().label("count"),
            func.sum(base.c.amount).label("amount"),
        )
        .where(base.c.latitude.is_not(None), base.c.longitude.is_not(None))
        .where(base.c.transaction_type == "debit")
        .group_by(func.round(base.c.latitude, 3), func.round(base.c.longitude, 3))
        .order_by(func.sum(base.c.amount).desc())
        .limit(10)
    )

    spent = float((await db.execute(spent_q)).scalar_one())
    received = float((await db.execute(recv_q)).scalar_one())
    by_category = [
        {"category": r.category, "count": int(r.count), "amount": float(r.amount or 0.0)}
        for r in (await db.execute(by_cat_q)).all()
    ]
    top_merchants = [
        {"merchant": r.merchant, "count": int(r.count), "amount": float(r.amount or 0.0)}
        for r in (await db.execute(by_merch_q)).all()
    ]
    top_locations = [
        {"latitude": float(r.lat), "longitude": float(r.lng), "count": int(r.count), "amount": float(r.amount or 0.0)}
        for r in (await db.execute(top_loc_q)).all()
    ]

    return {
        "total_spent": spent,
        "total_received": received,
        "by_category": by_category,
        "top_merchants": top_merchants,
        "top_locations": top_locations,
    }

