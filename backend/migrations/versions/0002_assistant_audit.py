"""Add assistant tool execution history."""
from alembic import op
import sqlalchemy as sa

revision = "0002_assistant_audit"
down_revision = "0001_monitoring"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "assistant_tool_executions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.String, nullable=False),
        sa.Column("tool", sa.String(40), nullable=False),
        sa.Column("outcome", sa.String(20), nullable=False),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_assistant_tool_executions_user_id", "assistant_tool_executions", ["user_id"])


def downgrade():
    op.drop_table("assistant_tool_executions")
