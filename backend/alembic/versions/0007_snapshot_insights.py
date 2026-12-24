"""Store shop and farm metrics next to the features they shaped."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0007_snapshot_insights"
down_revision = "0006_bhorsha_sessions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "feature_snapshots",
        sa.Column(
            "insights",
            sa.JSON().with_variant(postgresql.JSONB(), "postgresql"),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("feature_snapshots", "insights")
