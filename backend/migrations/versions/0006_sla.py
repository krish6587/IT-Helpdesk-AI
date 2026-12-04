from alembic import op
from services.sla import Policy, Feedback, Alert

revision = "0006_sla"
down_revision = "0005_workflows"


def upgrade():
    for model in (Policy, Feedback, Alert):
        model.__table__.create(op.get_bind())


def downgrade():
    for model in (Alert, Feedback, Policy):
        model.__table__.drop(op.get_bind())

