import asyncio
from demo_inventory import seed_inventory
from sqlalchemy import select
from db.database import AsyncSessionLocal, User, init_db
from db.workflows import Membership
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
        await seed_inventory(db)


if __name__ == "__main__":
    asyncio.run(seed())

