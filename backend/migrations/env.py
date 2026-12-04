import asyncio

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from config import settings
from db.database import Base
from db.operations import OperationsBase
import db.workflows
import services.sla


def run(connection=None):
    options = {"target_metadata": [Base.metadata, OperationsBase.metadata]}
    if connection is None:
        context.configure(url=settings.DATABASE_URL, literal_binds=True, **options)
    else:
        context.configure(connection=connection, **options)
    with context.begin_transaction():
        context.run_migrations()


async def online():
    engine = create_async_engine(settings.DATABASE_URL, poolclass=NullPool)
    try:
        async with engine.connect() as connection:
            await connection.run_sync(run)
    finally:
        await engine.dispose()


if context.is_offline_mode():
    run()
else:
    asyncio.run(online())
