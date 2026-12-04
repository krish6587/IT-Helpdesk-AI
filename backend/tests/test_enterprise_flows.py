from datetime import datetime, timezone
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, MagicMock

from fastapi import FastAPI, HTTPException
from httpx import ASGITransport, AsyncClient

from db.database import User, get_db
from db.operations import DemoOrder, DemoPayment, RecoveryCase, ToolExecution
from routers import auth, business, operations, tickets
from services.assistant_tools import run_read_tool
from services.reconciliation import approve_case, execute_case
from utils.auth import get_current_user

ORDER_ID = "5731396b-b244-4d3c-b5aa-ddb713d9d51a"


class AuthorizationTest(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        api = FastAPI()
        api.include_router(auth.router, prefix="/auth")
        api.include_router(business.router, prefix="/business")
        api.include_router(operations.router, prefix="/operations")
        api.include_router(tickets.router, prefix="/tickets")
        api.dependency_overrides[get_current_user] = lambda: User(id="employee", role="user")
        self.db = AsyncMock()
        self.db.add = MagicMock()
        api.dependency_overrides[get_db] = lambda: self.db
        self.client = AsyncClient(transport=ASGITransport(app=api), base_url="http://test")
        self.addAsyncCleanup(self.client.aclose)

    async def test_employee_cannot_use_staff_endpoints(self):
        requests = [
            ("GET", "/business/recovery", None),
            ("PUT", f"/business/recovery/{ORDER_ID}/approval", None),
            ("PATCH", "/tickets/other-ticket", {"status": "Resolved"}),
            ("PUT", "/operations/demo/attendance", {"available": False}),
        ]
        for method, path, data in requests:
            with self.subTest(path=path):
                response = await self.client.request(method, path, json=data)
                self.assertEqual(response.status_code, 403)
        self.db.execute.assert_not_awaited()

    async def test_registration_rejects_role_elevation(self):
        response = await self.client.post("/auth/register", json={
            "email": "employee@example.com", "name": "Employee", "password": "demo-pass!",
            "role": "admin",
        })
        self.assertEqual(response.status_code, 403)
        self.db.execute.assert_not_awaited()

    async def test_assistant_denies_employee_access_to_business_evidence(self):
        result = await run_read_tool(self.db, "employee", "user", f"Explain recovery {ORDER_ID}")
        self.assertIn("IT support staff", result["final_response"])
        self.db.get.assert_not_awaited()
        execution = self.db.add.call_args.args[0]
        self.assertIsInstance(execution, ToolExecution)
        self.assertEqual(execution.outcome, "denied")

    async def test_assistant_recognizes_existing_ticket_number_format(self):
        self.db.scalar.return_value = SimpleNamespace(ticket_number="INC20261204A123", status="Open")
        result = await run_read_tool(self.db, "employee", "user", "Check status of INC20261204A123")
        self.assertIn("Open", result["final_response"])
        query = self.db.scalar.call_args.args[0]
        self.assertIn("employee", query.compile().params.values())


class RecoveryTest(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.case = RecoveryCase(order_id=ORDER_ID, amount_minor=5000)
        self.order = DemoOrder(id=ORDER_ID, amount_minor=5000, status="Pending")
        self.payment = DemoPayment(order_id=ORDER_ID, amount_minor=5000, status="Succeeded")
        self.db = AsyncMock()
        self.db.get_bind = MagicMock()
        rows = {RecoveryCase: self.case, DemoOrder: self.order, DemoPayment: self.payment}
        self.db.get.side_effect = lambda model, *_args, **_kwargs: rows[model]

    async def test_approval_and_recovery_are_idempotent(self):
        with self.assertRaises(HTTPException) as unapproved:
            await execute_case(self.db, ORDER_ID, "engineer")
        self.assertEqual(unapproved.exception.status_code, 409)
        await approve_case(self.db, ORDER_ID, "approver")
        await approve_case(self.db, ORDER_ID, "another-approver")
        await execute_case(self.db, ORDER_ID, "engineer")
        original_processing = self.order.processed_at
        original_verification = self.case.verified_at
        await execute_case(self.db, ORDER_ID, "another-engineer")
        self.assertEqual(self.case.approved_by, "approver")
        self.assertEqual(self.case.executed_by, "engineer")
        self.assertEqual(self.order.status, "Confirmed")
        self.assertEqual(self.order.processed_at, original_processing)
        self.assertEqual(self.case.verified_at, original_verification)
        self.db.flush.assert_awaited_once()
        self.db.refresh.assert_awaited_once_with(self.order)

    async def test_changed_evidence_blocks_recovery(self):
        self.case.approved_at = datetime.now(timezone.utc)
        self.payment.amount_minor = 4999
        with self.assertRaises(HTTPException) as conflict:
            await execute_case(self.db, ORDER_ID, "engineer")
        self.assertEqual(conflict.exception.status_code, 409)
        self.assertEqual(self.order.status, "Pending")
        self.db.flush.assert_not_awaited()
