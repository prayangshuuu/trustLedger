"""Store Bhorsha interview progress."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0006_bhorsha_sessions"
down_revision = "0005_portal_accounts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "bhorsha_sessions",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column(
            "user_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "state",
            sa.JSON().with_variant(postgresql.JSONB(), "postgresql"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_bhorsha_sessions_user_id", "bhorsha_sessions", ["user_id"])


def downgrade() -> None:
    op.drop_table("bhorsha_sessions")
