import asyncio
import os

from sqlalchemy import select
from db.database import AsyncSessionLocal, User, init_db
from utils.auth import get_password_hash


async def initialize():
    await init_db()
    password = os.getenv("INITIAL_ADMIN_PASSWORD")
    if not password:
        return
    if not 16 <= len(password.encode()) <= 72:
        raise RuntimeError("Use a private admin password of 16 to 72 bytes")
    async with AsyncSessionLocal.begin() as db:
        if not await db.scalar(select(User.id).limit(1)):
            db.add(User(name="Nexora Admin", email="admin@company.com", role="admin",
                        hashed_password=get_password_hash(password)))


if __name__ == "__main__":
    asyncio.run(initialize())
