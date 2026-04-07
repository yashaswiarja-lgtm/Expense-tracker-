from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import insights
from app.db.session import get_db
from app.schemas import InsightsOut

router = APIRouter(prefix="/insights", tags=["insights"])


@router.get("", response_model=InsightsOut)
async def get_insights(
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
):
    data = await insights(db, days=days)
    return InsightsOut(**data)

