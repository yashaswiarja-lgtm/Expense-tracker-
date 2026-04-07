from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app import crud
from app.db.session import get_db
from app.schemas import HeatPoint, MapPoint, TransactionOut

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.get("", response_model=list[TransactionOut])
async def get_transactions(
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    txs = await crud.list_transactions(db, limit=limit, offset=offset)
    return [
        TransactionOut(
            id=t.id,
            occurred_at=t.occurred_at,
            raw_sms=t.raw_sms,
            source=t.source,
            amount=t.amount,
            currency=t.currency,
            merchant=t.merchant,
            transaction_type=t.transaction_type,
            category=t.category,
            latitude=t.latitude,
            longitude=t.longitude,
            location_source=t.location_source,
            nlp=t.nlp,
        )
        for t in txs
    ]


@router.get("/map/markers", response_model=list[MapPoint])
async def get_map_markers(
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
):
    txs = await crud.map_points(db, days=days)
    return [
        MapPoint(
            id=t.id,
            latitude=float(t.latitude),
            longitude=float(t.longitude),
            amount=t.amount,
            category=t.category,
            merchant=t.merchant,
            occurred_at=t.occurred_at,
        )
        for t in txs
        if t.latitude is not None and t.longitude is not None
    ]


@router.get("/map/heat", response_model=list[HeatPoint])
async def get_heatmap_points(
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
):
    pts = await crud.heat_points(db, days=days)
    return [HeatPoint(**p) for p in pts]

