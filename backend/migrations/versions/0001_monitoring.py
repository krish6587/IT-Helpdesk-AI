"""Add health monitoring and incident history without changing legacy rows."""
from alembic import op
import sqlalchemy as sa

revision = "0001_monitoring"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "monitored_services",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("consecutive_failures", sa.Integer, nullable=False),
        sa.Column("maintenance", sa.Boolean, nullable=False),
        sa.Column("last_check_at", sa.DateTime(timezone=True)),
        sa.Column("last_success_at", sa.DateTime(timezone=True)),
    )
    op.create_table(
        "service_health_checks",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("service_id", sa.String(32), sa.ForeignKey("monitored_services.id"), nullable=False),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("response_ms", sa.Integer),
        sa.Column("healthy", sa.Boolean),
        sa.Column("detail", sa.String(100), nullable=False),
    )
    op.create_index("ix_service_checks_time", "service_health_checks", ["service_id", "checked_at"])
    op.create_table(
        "service_incidents",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("service_id", sa.String(32), sa.ForeignKey("monitored_services.id"), nullable=False),
        sa.Column("severity", sa.String(2), nullable=False),
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("recovered_at", sa.DateTime(timezone=True)),
        sa.Column("opening_check_id", sa.Integer, sa.ForeignKey("service_health_checks.id"), nullable=False),
        sa.Column("recovery_check_id", sa.Integer, sa.ForeignKey("service_health_checks.id")),
    )
    op.create_index("uq_active_service_incident", "service_incidents", ["service_id"],
                    unique=True, postgresql_where=sa.text("recovered_at IS NULL"))
    op.create_table(
        "service_complaints",
        sa.Column("incident_id", sa.Integer, sa.ForeignKey("service_incidents.id"), primary_key=True),
        sa.Column("employee_id", sa.String, primary_key=True),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("reported_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table("service_complaints")
    op.drop_table("service_incidents")
    op.drop_table("service_health_checks")
    op.drop_table("monitored_services")
