import asyncio
from datetime import date
from sqlalchemy import select
from db.database import AsyncSessionLocal, User, init_db
from db.workflows import Membership, Asset
from utils.auth import get_password_hash
from config import settings


async def seed():
    if not settings.DEMO_CONTROLS_ENABLED:
        raise RuntimeError("Enable local demo controls first")
    await init_db()
    async with AsyncSessionLocal.begin() as db:
        manager = await db.scalar(select(User).where(User.email == "manager@company.com"))
        if not manager:
            manager = User(name="Engineering Manager", email="manager@company.com", role="manager",
                           hashed_password=get_password_hash("manager123"))
            db.add(manager)
            await db.flush()
        for user in await db.scalars(select(User).where(User.email.in_([
            "user@company.com", "manager@company.com", "admin@company.com", "agent@company.com"]))):
            if not await db.get(Membership, user.id):
                db.add(Membership(user_id=user.id, department="IT Support" if user.role in
                                  ("agent", "admin") else "Engineering"))
        for i in range(190):
            serial = f"NX-{i+1:04}"
            if await db.get(Asset, serial):
                continue
            kind, model = ("Software licence", "Office suite") if i >= 150 else [
                ("Laptop", "ThinkPad E14"), ("Desktop", "OptiPlex"), ("Monitor", "P2422H"),
                ("Keyboard", "K120"), ("Headset", "H390"), ("Mobile", "Galaxy A35")][i % 6]
            db.add(Asset(serial=serial, kind=kind, model=model, expiry=date(2028, 12, 31)))


if __name__ == "__main__":
    asyncio.run(seed())

