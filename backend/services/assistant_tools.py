import re
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from db.database import Ticket
from db.operations import DemoOrder, DemoPayment, RecoveryCase, Service, ToolExecution
from services.health_policy import current_status
from services.monitoring import DEMO_SERVICES

SERVICE_ALIASES = {
    "attendance": "attendance",
    "payroll": "payroll",
    "erp": "erp",
    "orders": "order management",
    "notifications": "notification service",
}
HEALTH_QUERY = re.compile(r"\b(available|unavailable|operational|online|offline|down|status|health)\b")
TICKET_ID = re.compile(r"\b(INC\d{8}[A-F0-9]{4}|TKT-[A-Z0-9-]{3,32})\b", re.IGNORECASE)
RECOVERY_ID = re.compile(r"\brecovery\s+([a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12})\b", re.IGNORECASE)


async def run_read_tool(db: AsyncSession, user_id: str, role: str, query: str) -> dict | None:
    message = query.casefold()
    service_ids = [key for key, alias in SERVICE_ALIASES.items()
                   if re.search(rf"\b{alias}\b", message)]
    ticket = TICKET_ID.search(query)
    recovery = RECOVERY_ID.search(query)
    now = datetime.now(timezone.utc)
    outcome = "success"
    if recovery:
        tool = "explain_demo_recovery"
        if role not in ("agent", "admin"):
            outcome = "denied"
            response = "This recovery evidence is available to IT support staff."
        else:
            order_id = recovery[1].lower()
            case = await db.get(RecoveryCase, order_id)
            order = await db.get(DemoOrder, order_id) if case else None
            payment = await db.get(DemoPayment, order_id) if case else None
            if case is None or order is None or payment is None:
                outcome = "unavailable"
                response = "I couldn't find evidence for that demo recovery case."
            else:
                response = (
                    f"Reconciliation recorded a **Pending** order with a **Succeeded** payment "
                    f"for ₹{case.amount_minor / 100:,.2f} in synthetic data. "
                    f"The order remained pending past the processing grace period. "
                    f"Current stored state is order **{order.status}**, payment **{payment.status}**. "
                )
                if case.verified_at:
                    response += f"Order confirmation was verified at {case.verified_at.isoformat()}."
                elif case.approved_at:
                    response += "Recovery is approved and can be executed in Business Operations."
                else:
                    response += "Approve the proposed order confirmation in Business Operations before executing it."
    elif ticket:
        tool = "get_ticket_status"
        record = await db.scalar(select(Ticket).where(
            Ticket.requester_id == user_id, func.upper(Ticket.ticket_number) == ticket[1].upper(),
        ))
        if record is None:
            outcome = "unavailable"
            response = "I couldn't find that ticket among the tickets you submitted."
        else:
            response = f"Ticket **{record.ticket_number}** is **{record.status}**."
    elif re.search(r"\b(?:show|list|view)\b.*\bmy (?:support )?tickets\b", message):
        tool = "get_my_tickets"
        rows = await db.scalars(select(Ticket).where(Ticket.requester_id == user_id)
                                .order_by(Ticket.created_at.desc()).limit(10))
        lines = [f"- {record.ticket_number} · {record.status}" for record in rows]
        response = "Your latest support tickets\n\n" + "\n".join(lines) if lines else "You have no support tickets."
    elif len(service_ids) == 1 and HEALTH_QUERY.search(message):
        tool = "get_service_health"
        service_id = service_ids[0]
        record = await db.get(Service, service_id) if settings.MONITOR_ENABLED else None
        status = current_status(record.status, record.last_check_at, now,
                                settings.MONITOR_INTERVAL_SECONDS) if record else "Unknown"
        name = DEMO_SERVICES[service_id]
        if status == "Unknown":
            outcome = "unavailable"
            response = f"Current health data for **{name}** is unavailable."
        else:
            checked_at = record.last_check_at.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
            response = f"The local demo service **{name}** was **{status}** at {checked_at}."
    else:
        return None

    db.add(ToolExecution(user_id=user_id, tool=tool, outcome=outcome, executed_at=now))
    return {"final_response": response, "agent_used": "operations tool", "confidence": 0.0, "sources": []}
