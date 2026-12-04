import asyncio
import logging
from datetime import datetime, timedelta

from sqlalchemy import select, func
from sqlalchemy.orm import Mapped, mapped_column
from db.database import AsyncSessionLocal, Ticket, TicketMessage, User
from db.operations import OperationsBase
from db.workflows import Membership

DEFAULTS = {"Critical": (15, 120), "High": (30, 240), "Medium": (120, 1440), "Low": (480, 4320)}


class Policy(OperationsBase):
    __tablename__ = "sla_policies"
    priority: Mapped[str] = mapped_column(primary_key=True)
    response: Mapped[int]
    resolution: Mapped[int]


class Feedback(OperationsBase):
    __tablename__ = "resolution_feedback"
    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_id: Mapped[str] = mapped_column(index=True)
    score: Mapped[int]
    comment: Mapped[str]
    reopened: Mapped[bool]
    created: Mapped[datetime] = mapped_column(default=datetime.utcnow)


class Alert(OperationsBase):
    __tablename__ = "ticket_alerts"
    key: Mapped[str] = mapped_column(primary_key=True)
    recipient: Mapped[str] = mapped_column(index=True)
    message: Mapped[str]
    seen: Mapped[bool] = mapped_column(default=False)
    created: Mapped[datetime] = mapped_column(default=datetime.utcnow)


async def policies(db):
    result = dict(DEFAULTS)
    for row in await db.scalars(select(Policy)):
        result[row.priority] = (row.response, row.resolution)
    return result


async def deadlines(db, tickets):
    rules = await policies(db)
    first = dict((await db.execute(select(TicketMessage.ticket_id, func.min(TicketMessage.created_at))
        .where(TicketMessage.sender_role.in_(["agent", "admin"]),
               TicketMessage.ticket_id.in_([t.id for t in tickets])).group_by(TicketMessage.ticket_id))).all())
    result = {}
    for ticket in tickets:
        response, resolution = rules.get(ticket.priority, DEFAULTS["Medium"])
        result[ticket.id] = {
            "first_response": first.get(ticket.id),
            "response_due": ticket.created_at + timedelta(minutes=response),
            "resolution_due": ticket.created_at + timedelta(minutes=resolution),
        }
    return result


async def scan(db, now):
    tickets = list(await db.scalars(select(Ticket).where(Ticket.status.in_(["Open", "In Progress", "Escalated"]))))
    times = await deadlines(db, tickets)
    for ticket in tickets:
        row = times[ticket.id]
        for phase in ("response", "resolution"):
            if phase == "response" and row["first_response"]:
                continue
            due = row[phase + "_due"]
            if now < due - (due - ticket.created_at) / 5:
                continue
            state = "overdue" if now >= due else "due soon"
            if state == "overdue":
                ticket.escalated = True
            team = select(User.id).where(User.role.in_(["agent", "admin"]))
            member = await db.get(Membership, ticket.requester_id) if ticket.requester_id else None
            recipients = set(await db.scalars(team))
            if member:
                recipients.update(await db.scalars(select(User.id).join(Membership, Membership.user_id == User.id)
                    .where(User.role == "manager", Membership.department == member.department)))
            for recipient in recipients:
                key = f"{ticket.id}:{phase}:{state}:{recipient}"
                if not await db.get(Alert, key):
                    db.add(Alert(key=key, recipient=recipient,
                                 message=f"{ticket.ticket_number} · {phase} {state}"))


async def run_sla():
    while True:
        try:
            async with AsyncSessionLocal.begin() as db:
                await scan(db, datetime.utcnow())
        except Exception:
            logging.exception("SLA scan failed")
        await asyncio.sleep(60)

