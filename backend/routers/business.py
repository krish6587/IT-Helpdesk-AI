from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from db.database import User, get_db
from db.operations import DemoOrder, DemoPayment, RecoveryCase
from services.reconciliation import approve_case, execute_case, simulate_payment_mismatch
from utils.auth import get_support_staff

router = APIRouter(dependencies=[Depends(get_support_staff)])


class DemoPaymentRequest(BaseModel):
    amount_minor: int = Field(gt=0, le=100_000_000)


@router.get("/recovery")
async def cases(db: AsyncSession = Depends(get_db)):
    rows = await db.execute(select(RecoveryCase, DemoOrder, DemoPayment)
                            .select_from(RecoveryCase).join(DemoOrder, DemoOrder.id == RecoveryCase.order_id)
                            .join(DemoPayment, DemoPayment.order_id == DemoOrder.id)
                            .order_by(RecoveryCase.detected_at.desc()).limit(100))
    return {"demo_enabled": settings.DEMO_CONTROLS_ENABLED, "cases": [
        {
            "order_id": case.order_id, "amount_minor": case.amount_minor,
            "detected_at": case.detected_at, "approved_at": case.approved_at,
            "verified_at": case.verified_at, "order_status": order.status,
            "payment_status": payment.status, "paid_at": payment.paid_at,
        }
        for case, order, payment in rows
    ]}


@router.post("/demo/payment-mismatch", status_code=201)
async def simulate(body: DemoPaymentRequest, db: AsyncSession = Depends(get_db)):
    if not settings.DEMO_CONTROLS_ENABLED:
        raise HTTPException(404, "Demo controls are disabled")
    order_id = await simulate_payment_mismatch(db, body.amount_minor)
    await db.commit()
    return {"order_id": order_id}


@router.put("/recovery/{order_id}/approval")
async def approve(order_id: UUID, db: AsyncSession = Depends(get_db),
                  user: User = Depends(get_support_staff)):
    case = await approve_case(db, str(order_id), user.id)
    await db.commit()
    return {"approved_at": case.approved_at}


@router.put("/recovery/{order_id}/execution")
async def execute(order_id: UUID, db: AsyncSession = Depends(get_db),
                  user: User = Depends(get_support_staff)):
    case = await execute_case(db, str(order_id), user.id)
    await db.commit()
    return {"verified_at": case.verified_at}
