import asyncio
import logging
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from db.database import AsyncSessionLocal
from db.operations import DemoOrder, DemoPayment, RecoveryCase

logger = logging.getLogger(__name__)
PROCESSING_GRACE = timedelta(seconds=15)


async def simulate_payment_mismatch(db: AsyncSession, amount_minor: int):
    order_id = str(uuid4())
    db.add(DemoOrder(id=order_id, amount_minor=amount_minor, status="Pending"))
    await db.flush()
    db.add(DemoPayment(order_id=order_id, amount_minor=amount_minor, status="Succeeded",
                       paid_at=datetime.now(timezone.utc)))
    return order_id


async def reconcile_payments(db: AsyncSession, now: datetime):
    candidates = select(DemoOrder.id, DemoOrder.amount_minor).join(DemoPayment).where(
        DemoOrder.status == "Pending", DemoPayment.status == "Succeeded",
        DemoOrder.amount_minor == DemoPayment.amount_minor,
        DemoPayment.paid_at <= now - PROCESSING_GRACE,
    )
    for order_id, amount_minor in await db.execute(candidates):
        await db.execute(insert(RecoveryCase).values(
            order_id=order_id, detected_at=now, amount_minor=amount_minor,
        ).on_conflict_do_nothing(index_elements=[RecoveryCase.order_id]))


async def run_reconciliation():
    while True:
        try:
            async with AsyncSessionLocal.begin() as db:
                await reconcile_payments(db, datetime.now(timezone.utc))
        except Exception:
            logger.exception("Demo payment reconciliation failed")
        await asyncio.sleep(5)


async def lock_case(db: AsyncSession, order_id: str):
    if db.get_bind().dialect.name == "sqlite":
        await db.execute(update(RecoveryCase).where(RecoveryCase.order_id == order_id)
                         .values(amount_minor=RecoveryCase.amount_minor))
    case = await db.get(RecoveryCase, order_id, with_for_update=True)
    if case is None:
        raise HTTPException(404, "Recovery case not found")
    return case


async def approve_case(db: AsyncSession, order_id: str, user_id: str):
    case = await lock_case(db, order_id)
    if case.approved_at is None:
        case.approved_by = user_id
        case.approved_at = datetime.now(timezone.utc)
    return case


async def execute_case(db: AsyncSession, order_id: str, user_id: str):
    case = await lock_case(db, order_id)
    if case.approved_at is None:
        raise HTTPException(409, "Approve recovery before execution")
    order = await db.get(DemoOrder, order_id, with_for_update=True)
    payment = await db.get(DemoPayment, order_id, with_for_update=True)
    if (order is None or payment is None or payment.status != "Succeeded"
            or order.amount_minor != case.amount_minor or payment.amount_minor != case.amount_minor):
        raise HTTPException(409, "Stored payment and order no longer match the approved evidence")
    if case.verified_at is not None:
        if order.status != "Confirmed" or order.processed_at is None:
            raise HTTPException(409, "Previously verified order has changed")
        return case
    if order.status != "Pending" or order.processed_at is not None:
        raise HTTPException(409, "Order is no longer in the approved pending state")
    order.status = "Confirmed"
    order.processed_at = datetime.now(timezone.utc)
    await db.flush()
    await db.refresh(order)
    if order.status != "Confirmed" or order.processed_at is None:
        raise HTTPException(409, "Recovery verification failed")
    case.executed_by = user_id
    case.verified_at = datetime.now(timezone.utc)
    return case
