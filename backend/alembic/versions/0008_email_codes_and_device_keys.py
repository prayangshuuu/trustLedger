"""Email codes, device keys for biometric sign-in, and loans the borrower already has."""

import sqlalchemy as sa
from alembic import op

revision = "0008_email_and_device_keys"
down_revision = "0007_snapshot_insights"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("portal_accounts", sa.Column("email", sa.String(254), nullable=True))
    op.create_index("ix_portal_accounts_email", "portal_accounts", ["email"], unique=True)
    op.add_column("applications", sa.Column("existing_monthly_bdt", sa.Integer(), nullable=True))
    op.create_table(
        "device_keys",
        sa.Column("credential_id", sa.String(1400), primary_key=True),
        sa.Column(
            "account_id",
            sa.String(36),
            sa.ForeignKey("portal_accounts.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("kind", sa.String(8), nullable=False),
        sa.Column("public_key", sa.Text(), nullable=False),
        sa.Column("sign_count", sa.BigInteger(), nullable=False),
        sa.Column("last_used_at", sa.BigInteger(), nullable=False),
    )
    op.create_table(
        "sign_in_steps",
        sa.Column("digest", sa.String(64), primary_key=True),
        sa.Column(
            "account_id",
            sa.String(36),
            sa.ForeignKey("portal_accounts.id", ondelete="CASCADE"),
            nullable=True,
            index=True,
        ),
        sa.Column("email", sa.String(254), nullable=False, index=True),
        sa.Column("lang", sa.String(2), nullable=False),
        sa.Column("pending", sa.JSON(), nullable=True),
        sa.Column("code_hash", sa.String(64), nullable=False),
        sa.Column("sends", sa.Integer(), nullable=False),
        sa.Column("tries", sa.Integer(), nullable=False),
        sa.Column("verified", sa.Boolean(), nullable=False),
        sa.Column("challenge", sa.String(64), nullable=True),
        sa.Column("sent_at", sa.BigInteger(), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.Column("expires_at", sa.BigInteger(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("sign_in_steps")
    op.drop_table("device_keys")
    op.drop_column("applications", "existing_monthly_bdt")
    op.drop_index("ix_portal_accounts_email", table_name="portal_accounts")
    op.drop_column("portal_accounts", "email")
