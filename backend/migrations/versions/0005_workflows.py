from alembic import op
from db.workflows import Membership, Asset, Request, Task, Event

revision = "0005_workflows"
down_revision = "0004_sqlite_active"
tables = [Membership, Asset, Request, Task, Event]


def upgrade():
    for model in tables:
        model.__table__.create(op.get_bind())


def downgrade():
    for model in reversed(tables):
        model.__table__.drop(op.get_bind())

