from alembic import op
from db.workflows import OnboardingLink

revision = "0007_links"
down_revision = "0006_sla"


def upgrade():
    OnboardingLink.__table__.create(op.get_bind(), checkfirst=True)


def downgrade():
    OnboardingLink.__table__.drop(op.get_bind(), checkfirst=True)
