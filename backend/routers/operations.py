from datetime import datetime, timezone

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, StringConstraints
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated

from config import settings
from db.database import User, get_db
from db.operations import Complaint, HealthCheck, Incident, Service
from services.health_policy import current_status
from services.monitoring import DEMO_SERVICES, active_incident, demo_client, demo_url
from utils.auth import get_current_user, get_support_staff

router = APIRouter()


class ComplaintRequest(BaseModel):
    description: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=2000)]


class Availability(BaseModel):
    available: bool


class Maintenance(BaseModel):
    enabled: bool


@router.get("/services")
async def services(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    stored = {}
    if settings.MONITOR_ENABLED:
        stored = {service.id: service for service in await db.scalars(select(Service))}
    now = datetime.now(timezone.utc)
    results = []
    for key, name in DEMO_SERVICES.items():
        service = stored.get(key)
        checked = service.last_check_at if service else None
        results.append({
            "id": key, "name": name,
            "status": current_status(service.status if service else "Unknown", checked,
                                     now, settings.MONITOR_INTERVAL_SECONDS),
            "maintenance": service.maintenance if service else False,
            "last_check_at": checked,
            "last_success_at": service.last_success_at if service else None,
        })
    return {
        "services": results,
        "demo_controls": settings.MONITOR_ENABLED and settings.DEMO_CONTROLS_ENABLED
        and user.role in ("agent", "admin"),
    }


@router.get("/services/{service_id}/history")
async def history(service_id: str, db: AsyncSession = Depends(get_db),
                  user: User = Depends(get_current_user)):
    check_service_id(service_id)
    if not settings.MONITOR_ENABLED:
        return []
    samples = await db.scalars(select(HealthCheck).where(HealthCheck.service_id == service_id)
                               .order_by(HealthCheck.id.desc()).limit(60))
    return list(samples)[::-1]


@router.get("/incidents")
async def incidents(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    if not settings.MONITOR_ENABLED:
        return []
    counts = select(func.count()).where(Complaint.incident_id == Incident.id).scalar_subquery()
    mine = select(Complaint.incident_id).where(
        Complaint.incident_id == Incident.id, Complaint.employee_id == user.id,
    ).exists()
    rows = await db.execute(select(Incident, counts, mine).order_by(Incident.id.desc()).limit(100))
    return [{
        "id": incident.id, "service_id": incident.service_id, "severity": incident.severity,
        "opened_at": incident.opened_at, "recovered_at": incident.recovered_at,
        "opening_check_id": incident.opening_check_id, "recovery_check_id": incident.recovery_check_id,
        "affected_employees": count, "reported_by_me": reported,
    } for incident, count, reported in rows]


def check_service_id(service_id: str):
    if service_id not in DEMO_SERVICES:
        raise HTTPException(404, "Unknown demo service")


async def lock_service(db: AsyncSession, service_id: str):
    check_service_id(service_id)
    if not settings.MONITOR_ENABLED:
        raise HTTPException(503, "Demo monitoring is disabled")
    service = await db.get(Service, service_id, with_for_update=True)
    if service is None:
        raise HTTPException(409, "Waiting for the first health check")
    return service


@router.post("/services/{service_id}/complaints")
async def report(service_id: str, body: ComplaintRequest, db: AsyncSession = Depends(get_db),
                 user: User = Depends(get_current_user)):
    await lock_service(db, service_id)
    incident = await active_incident(db, service_id)
    if incident is None:
        raise HTTPException(409, "There is no active incident for this service")
    await db.execute(insert(Complaint).values(
        incident_id=incident.id, employee_id=user.id, description=body.description,
        reported_at=datetime.now(timezone.utc),
    ).on_conflict_do_nothing(index_elements=[Complaint.incident_id, Complaint.employee_id]))
    await db.commit()
    return {"incident_id": incident.id}


@router.put("/services/{service_id}/maintenance")
async def maintenance(service_id: str, body: Maintenance, db: AsyncSession = Depends(get_db),
                      user: User = Depends(get_support_staff)):
    service = await lock_service(db, service_id)
    if service.maintenance != body.enabled:
        service.maintenance = body.enabled
        service.status = "Maintenance" if body.enabled else "Unknown"
        service.consecutive_failures = 0
    await db.commit()
    return {"status": service.status}


@router.put("/demo/attendance")
async def simulate_attendance(body: Availability, user: User = Depends(get_support_staff)):
    if not settings.MONITOR_ENABLED or not settings.DEMO_CONTROLS_ENABLED:
        raise HTTPException(404, "Demo controls are disabled")
    async with demo_client() as client:
        try:
            response = await client.put(demo_url("attendance", "demo/availability"), json=body.model_dump())
            response.raise_for_status()
        except httpx.HTTPError:
            raise HTTPException(503, "Demo attendance service could not be reached")
    return {"available": body.available}
