"""Allow successive demo outages on SQLite."""
from alembic import op
import sqlalchemy as sa

revision = "0004_sqlite_active"
down_revision = "0003_demo_recovery"


def upgrade():
    if op.get_bind().dialect.name == "sqlite":
        op.drop_index("uq_active_service_incident", table_name="service_incidents")
        op.create_index("uq_active_service_incident", "service_incidents", ["service_id"],
                        unique=True, sqlite_where=sa.text("recovered_at IS NULL"))


def downgrade():
    # Historical outages preclude restoring a unique constraint across all rows.
    pass
