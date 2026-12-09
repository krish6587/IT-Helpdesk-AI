from unittest import IsolatedAsyncioTestCase
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from db.database import Base, User
from db.operations import OperationsBase
from routers.demo_admin import inventory, Item, history, restore, issue, reset, Reset, preview
from utils.auth import get_password_hash, verify_password


class DemoTests(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        engine = create_async_engine("sqlite+aiosqlite://")
        self.addAsyncCleanup(engine.dispose)
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            await conn.run_sync(OperationsBase.metadata.create_all)
        self.db = async_sessionmaker(engine, expire_on_commit=False)()
        self.addAsyncCleanup(self.db.close)
        self.admin = User(role="admin", email="admin@example.org", name="Admin", hashed_password="unused")
        self.employee = User(role="user", email="demo@example.org", name="Demo", hashed_password=get_password_hash("previous"))
        self.db.add_all([self.admin, self.employee])
        await self.db.commit()

    async def test_inventory(self):
        item = Item(serial="NX-123", kind="Laptop", model="Test")
        await inventory("add", item, self.db, self.admin)
        await inventory("edit", item.model_copy(update={"owner": self.employee.id}), self.db, self.admin)
        with self.assertRaises(HTTPException):
            await inventory("delete", item, self.db, self.admin)
        await inventory("edit", item, self.db, self.admin)
        await inventory("delete", item, self.db, self.admin)
        number = (await history(self.db, self.admin))[0]["id"]
        await restore(number, [item.serial], self.db, self.admin)
        self.assertFalse((await preview(number, self.db, self.admin))["missing"])

    async def test_code(self):
        code = (await issue(self.employee.id, self.db, self.admin))["code"]
        body = Reset(email=self.employee.email, password="new-password", code=code)
        await reset(body, self.db)
        self.assertTrue(verify_password(body.password, self.employee.hashed_password))
        with self.assertRaises(HTTPException):
            await reset(body, self.db)

