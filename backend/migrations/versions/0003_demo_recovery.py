"""Store synthetic orders, payments and verified recovery cases."""
from alembic import op
import sqlalchemy as sa

revision = "0003_demo_recovery"
down_revision = "0002_assistant_audit"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "demo_orders",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("amount_minor", sa.Integer, nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("amount_minor > 0", name="ck_demo_order_amount"),
    )
    op.create_table(
        "demo_payments",
        sa.Column("order_id", sa.String(36), sa.ForeignKey("demo_orders.id"), primary_key=True),
        sa.Column("amount_minor", sa.Integer, nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("amount_minor > 0", name="ck_demo_payment_amount"),
    )
    op.create_index("ix_demo_payments_paid_at", "demo_payments", ["paid_at"])
    op.create_table(
        "demo_recovery_cases",
        sa.Column("order_id", sa.String(36), sa.ForeignKey("demo_orders.id"), primary_key=True),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("amount_minor", sa.Integer, nullable=False),
        sa.Column("approved_by", sa.String),
        sa.Column("approved_at", sa.DateTime(timezone=True)),
        sa.Column("executed_by", sa.String),
        sa.Column("verified_at", sa.DateTime(timezone=True)),
    )


def downgrade():
    op.drop_table("demo_recovery_cases")
    op.drop_table("demo_payments")
    op.drop_table("demo_orders")
