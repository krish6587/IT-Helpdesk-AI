import asyncio
import logging
from datetime import datetime, timezone
from time import monotonic

import httpx
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from db.database import AsyncSessionLocal
from db.operations import HealthCheck, Incident, Service
from services.health_policy import service_status

logger = logging.getLogger(__name__)

# Service identifiers also map to private Docker Compose DNS names.
DEMO_SERVICES = {
    "attendance": "Employee Attendance",
    "payroll": "Payroll",
    "erp": "Internal ERP",
    "orders": "Order Management",
    "notifications": "Notification Service",
}

if settings.LOCAL_DEMO:
    from fastapi import FastAPI
    from demo_service import create_service

    local_services = FastAPI()
    for name in DEMO_SERVICES:
        local_services.mount(f"/{name}", create_service(name))


def demo_client():
    transport = httpx.ASGITransport(app=local_services) if settings.LOCAL_DEMO else None
    return httpx.AsyncClient(timeout=3, trust_env=False, transport=transport)


def demo_url(service_id: str, path: str) -> str:
    if service_id not in DEMO_SERVICES:
        raise ValueError("Unknown demo service")
    if settings.LOCAL_DEMO:
        return f"http://local-demo/{service_id}/{path}"
    return f"http://demo-{service_id}:8080/{path}"


async def active_incident(db: AsyncSession, service_id: str):
    return await db.scalar(select(Incident).where(
        Incident.service_id == service_id, Incident.recovered_at.is_(None),
    ))


async def check_service(client: httpx.AsyncClient, service_id: str):
    async with AsyncSessionLocal.begin() as db:
        await db.execute(insert(Service).values(
            id=service_id, name=DEMO_SERVICES[service_id],
        ).on_conflict_do_nothing(index_elements=[Service.id]))
        service = await db.get(Service, service_id, with_for_update=True)
        started = datetime.now(timezone.utc)
        service.last_check_at = started
        if service.maintenance:
            service.status = "Maintenance"
            service.consecutive_failures = 0
            db.add(HealthCheck(service_id=service_id, checked_at=started,
                               status="Maintenance", detail="Probe paused"))
            return

        timer = monotonic()
        try:
            response = await client.get(demo_url(service_id, "health"))
            payload = response.json()
            healthy = (
                response.status_code == 200 and isinstance(payload, dict)
                and payload.get("status") == "operational"
                and payload.get("service") == service_id
            )
            detail = f"HTTP {response.status_code}"
        except (httpx.HTTPError, ValueError) as exc:
            healthy = False
            detail = type(exc).__name__
        elapsed = round((monotonic() - timer) * 1000)
        service.status, service.consecutive_failures = service_status(
            service.status, service.consecutive_failures, healthy, elapsed,
        )
        if healthy:
            service.last_success_at = started
        sample = HealthCheck(
            service_id=service_id, checked_at=started, response_ms=elapsed,
            status=service.status, detail=detail, healthy=healthy,
        )
        db.add(sample)
        await db.flush()
        incident = await active_incident(db, service_id)
        if not healthy and service.status == "Unavailable" and incident is None:
            db.add(Incident(service_id=service_id, severity="P2", opened_at=started,
                            opening_check_id=sample.id))
        elif healthy and incident is not None:
            incident.recovered_at = started
            incident.recovery_check_id = sample.id


async def run_monitor():
    async with demo_client() as client:
        while True:
            for service_id in DEMO_SERVICES:
                try:
                    await check_service(client, service_id)
                except Exception:
                    logger.exception("Health check could not be recorded for %s", service_id)
            await asyncio.sleep(settings.MONITOR_INTERVAL_SECONDS)
