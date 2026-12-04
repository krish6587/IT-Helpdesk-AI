"""Integration checks for an explicitly enabled, disposable PostgreSQL database."""
from datetime import datetime, timezone
from os import environ
from unittest import IsolatedAsyncioTestCase, skipUnless
from unittest.mock import patch
from uuid import uuid4

import asyncio
import httpx
from sqlalchemy import delete, func, select

from config import settings
from db.database import AsyncSessionLocal, User, engine
from db.operations import Complaint, DemoOrder, DemoPayment, HealthCheck, Incident, RecoveryCase, Service
from routers.operations import ComplaintRequest, report
from services.monitoring import DEMO_SERVICES, check_service
from services.reconciliation import (
    PROCESSING_GRACE, approve_case, execute_case, reconcile_payments, simulate_payment_mismatch,
)


@skipUnless(environ.get("RUN_POSTGRES_TESTS") == "1", "Requires a migrated disposable PostgreSQL database")
class PostgresWorkflowTest(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.addAsyncCleanup(engine.dispose)

    async def test_monitor_records_one_incident_and_verifies_recovery(self):
        service_id = "test-" + uuid4().hex[:12]
        DEMO_SERVICES[service_id] = "Integration test service"
        self.addCleanup(DEMO_SERVICES.pop, service_id)
        healthy = False

        async def probe(request):
            self.assertEqual(request.url.host, f"demo-{service_id}")
            return httpx.Response(200 if healthy else 503, json={
                "service": service_id, "status": "operational" if healthy else "unavailable",
            })

        try:
            async with httpx.AsyncClient(transport=httpx.MockTransport(probe)) as client:
                await asyncio.gather(*(check_service(client, service_id) for _ in range(5)))
                async with AsyncSessionLocal() as db:
                    incidents = list(await db.scalars(select(Incident).where(Incident.service_id == service_id)))
                    self.assertEqual(len(incidents), 1)
                    self.assertIsNone(incidents[0].recovered_at)
                with patch.object(settings, "MONITOR_ENABLED", True):
                    for employee_id in ("employee-a", "employee-b", "employee-a"):
                        async with AsyncSessionLocal() as db:
                            result = await report(
                                service_id, ComplaintRequest(description="Attendance is unavailable"),
                                db, User(id=employee_id, role="user"),
                            )
                            self.assertEqual(result["incident_id"], incidents[0].id)
                async with AsyncSessionLocal() as db:
                    count = await db.scalar(select(func.count()).select_from(Complaint)
                                            .where(Complaint.incident_id == incidents[0].id))
                    self.assertEqual(count, 2)
                healthy = True
                await check_service(client, service_id)
                async with AsyncSessionLocal() as db:
                    incident = await db.get(Incident, incidents[0].id)
                    self.assertIsNotNone(incident.recovered_at)
                    recovery = await db.get(HealthCheck, incident.recovery_check_id)
                    self.assertTrue(recovery.healthy)
        finally:
            async with AsyncSessionLocal.begin() as db:
                incident_ids = select(Incident.id).where(Incident.service_id == service_id)
                await db.execute(delete(Complaint).where(Complaint.incident_id.in_(incident_ids)))
                await db.execute(delete(Incident).where(Incident.service_id == service_id))
                await db.execute(delete(HealthCheck).where(HealthCheck.service_id == service_id))
                await db.execute(delete(Service).where(Service.id == service_id))

    async def test_repeated_scans_and_concurrent_execution_leave_one_verified_order(self):
        async with AsyncSessionLocal.begin() as db:
            order_id = await simulate_payment_mismatch(db, 149900)
        try:
            async with AsyncSessionLocal.begin() as db:
                await reconcile_payments(db, datetime.now(timezone.utc))
                self.assertIsNone(await db.get(RecoveryCase, order_id))
                payment = await db.get(DemoPayment, order_id)
                scan_time = payment.paid_at + PROCESSING_GRACE
                await reconcile_payments(db, scan_time)
                await reconcile_payments(db, scan_time)
                await approve_case(db, order_id, "integration-test")

            async def recover():
                async with AsyncSessionLocal.begin() as db:
                    case = await execute_case(db, order_id, "integration-test")
                    return case.verified_at

            first, second = await asyncio.gather(recover(), recover())
            self.assertEqual(first, second)
            async with AsyncSessionLocal() as db:
                self.assertEqual((await db.get(DemoOrder, order_id)).status, "Confirmed")
                payments = await db.scalar(select(func.count()).select_from(DemoPayment)
                                           .where(DemoPayment.order_id == order_id))
                self.assertEqual(payments, 1)
        finally:
            async with AsyncSessionLocal.begin() as db:
                await db.execute(delete(RecoveryCase).where(RecoveryCase.order_id == order_id))
                await db.execute(delete(DemoPayment).where(DemoPayment.order_id == order_id))
                await db.execute(delete(DemoOrder).where(DemoOrder.id == order_id))
