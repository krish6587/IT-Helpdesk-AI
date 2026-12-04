from datetime import datetime, timedelta
from unittest import IsolatedAsyncioTestCase

from fastapi import HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from db.database import Base, User, Ticket
from db.operations import OperationsBase
from db.workflows import Asset, Membership, Event, Task
from services.workflows import submit, transition
from services.sla import Alert, scan
from routers.tickets import feedback, Rating


class WorkflowTests(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        engine = create_async_engine("sqlite+aiosqlite://")
        self.addAsyncCleanup(engine.dispose)
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            await conn.run_sync(OperationsBase.metadata.create_all)
        self.db = async_sessionmaker(engine, expire_on_commit=False)()
        self.addAsyncCleanup(self.db.close)
        for role in ("user", "manager", "agent", "other"):
            user = User(id=role, role="manager" if role == "other" else role,
                        email=role + "@example.com", name=role, hashed_password="unused")
            setattr(self, role, user)
            self.db.add(user)
            self.db.add(Membership(user_id=role, department="Sales" if role == "other" else "Engineering"))
        self.db.add(Asset(serial="NX-1", kind="Laptop", model="Example"))
        await self.db.commit()

    async def test_department_approval_and_double_allocation(self):
        first = await submit(self.db, self.user, "Laptop allocation", "New project")
        second = await submit(self.db, self.user, "Laptop allocation", "Another project")
        with self.assertRaises(HTTPException) as denied:
            await transition(self.db, self.other, first.id, "approve", "", "", None)
        self.assertEqual(denied.exception.status_code, 403)
        for req in (first, second):
            await transition(self.db, self.manager, req.id, "approve", "", "", None)
        await transition(self.db, self.agent, first.id, "complete", "", "NX-1", None)
        await self.db.commit()
        self.assertEqual((await self.db.get(Asset, "NX-1")).owner, self.user.id)
        self.assertEqual(first.status, "Completed")
        with self.assertRaises(HTTPException):
            await transition(self.db, self.agent, second.id, "complete", "", "NX-1", None)
        self.assertEqual(second.status, "Approved")
        self.assertTrue(await self.db.scalar(select(Event).where(Event.recipient == "user",
                             Event.message.contains("Allocated NX-1"))))

    async def test_onboarding_dependencies_and_owner(self):
        req = await submit(self.db, self.manager, "Employee onboarding", "Aarav Sharma")
        tasks = list(await self.db.scalars(select(Task).order_by(Task.position)))
        self.assertEqual(len(tasks), 7)
        with self.assertRaises(HTTPException):
            await transition(self.db, self.agent, req.id, "task", "Early", "", tasks[1].id)
        for task in tasks:
            actor = self.manager if task.team == "Manager" else self.agent
            await transition(self.db, actor, req.id, "task", "Verified", "", task.id)
            self.assertEqual(task.owner, actor.id)
        self.assertEqual(req.status, "Completed")

    async def test_sla_deduplication_and_feedback(self):
        now = datetime.utcnow()
        ticket = Ticket(ticket_number="DEMO-1", requester_id="user", subject="Printer", description="Offline",
                        created_at=now-timedelta(hours=3), priority="Critical")
        self.db.add(ticket)
        await self.db.flush()
        await scan(self.db, now)
        await scan(self.db, now)
        self.assertTrue(ticket.escalated)
        self.assertEqual(await self.db.scalar(select(func.count()).select_from(Alert)), 4)
        ticket.status = "Resolved"
        await self.db.commit()
        with self.assertRaises(HTTPException):
            await feedback(ticket.id, Rating(score=1, reopen=True), self.db, self.other)
        await feedback(ticket.id, Rating(score=2, reopen=True), self.db, self.user)
        self.assertEqual(ticket.status, "Open")

