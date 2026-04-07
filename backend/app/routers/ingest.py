from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud import create_transaction
from app.db.session import get_db
from app.nlp.extractor import extract_from_sms
from app.schemas import SmsIngestRequest, TransactionOut
from app.services.categorizer import categorize
from app.services.location import infer_location_from_merchant

router = APIRouter(prefix="/ingest", tags=["ingest"])


@router.post("/sms", response_model=TransactionOut)
async def ingest_sms(payload: SmsIngestRequest, db: AsyncSession = Depends(get_db)):
    try:
        extracted = extract_from_sms(payload.sms_text, received_at=payload.received_at)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    category = categorize(extracted.merchant, payload.sms_text)

    lat = payload.latitude
    lng = payload.longitude
    location_source = "gps" if (lat is not None and lng is not None) else None

    if lat is None or lng is None:
        guess = infer_location_from_merchant(extracted.merchant)
        if guess:
            lat, lng, location_source = guess.latitude, guess.longitude, guess.source

    tx = await create_transaction(
        db,
        occurred_at=extracted.occurred_at,
        raw_sms=payload.sms_text,
        amount=extracted.amount,
        currency=extracted.currency,
        merchant=extracted.merchant,
        transaction_type=extracted.transaction_type,
        category=category,
        latitude=lat,
        longitude=lng,
        location_source=location_source,
        nlp=extracted.nlp_debug,
    )

    return TransactionOut(
        id=tx.id,
        occurred_at=tx.occurred_at,
        raw_sms=tx.raw_sms,
        source=tx.source,
        amount=tx.amount,
        currency=tx.currency,
        merchant=tx.merchant,
        transaction_type=tx.transaction_type,
        category=tx.category,
        latitude=tx.latitude,
        longitude=tx.longitude,
        location_source=tx.location_source,
        nlp=tx.nlp,
    )

