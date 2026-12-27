"""История прогнозов SOH."""

import sqlalchemy as sa
from alembic import op

revision = "001"
down_revision = None


def upgrade():
    op.create_table(
        "predictions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("owner", sa.String, nullable=False),
        sa.Column("battery_id", sa.String, nullable=False),
        sa.Column("soh_percent", sa.Float, nullable=False),
    )


def downgrade():
    op.drop_table("predictions")
