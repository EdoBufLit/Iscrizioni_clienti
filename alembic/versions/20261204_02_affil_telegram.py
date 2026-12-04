"""Persist Telegram delivery for submitted affiliation requests."""

import sqlalchemy as sa
from alembic import op

revision = "20261204_02_affil_telegram"
down_revision = "20261204_01_affiliation_access"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "affiliation_telegram_outbox",
        sa.Column("event_id", sa.Integer(), nullable=False),
        sa.Column("message_text", sa.Text(), nullable=True),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("provider_message_id", sa.String(64), nullable=True),
        sa.ForeignKeyConstraint(["event_id"], ["affiliation_events.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("event_id"),
    )
    op.create_index(
        "ix_affiliation_telegram_outbox_available_at",
        "affiliation_telegram_outbox",
        ["available_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_affiliation_telegram_outbox_available_at", table_name="affiliation_telegram_outbox"
    )
    op.drop_table("affiliation_telegram_outbox")
