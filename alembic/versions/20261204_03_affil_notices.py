"""Store per-admin read receipts for affiliation submissions."""

import sqlalchemy as sa
from alembic import op

revision = "20261204_03_affil_notices"
down_revision = "20261204_02_affil_telegram"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "super_admin_affiliation_notice_reads",
        sa.Column("admin_id", sa.Integer(), nullable=False),
        sa.Column("event_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["admin_id"], ["admin_users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["event_id"], ["affiliation_events.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("admin_id", "event_id"),
    )


def downgrade():
    op.drop_table("super_admin_affiliation_notice_reads")
