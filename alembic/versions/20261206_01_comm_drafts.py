"""Persist private Super Admin communication drafts."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261206_01_comm_drafts"
down_revision = "20261205_01_card_validity"
branch_labels = None
depends_on = None


def upgrade():
    # Development can create newly declared tables before running Alembic.
    op.create_table(
        "affiliate_communication_drafts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("owner_admin_id", sa.Integer(), sa.ForeignKey("admin_users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("subject", sa.String(200), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("audience", sa.String(16), nullable=False),
        sa.Column("organization_ids", sa.JSON().with_variant(postgresql.JSONB(), "postgresql"), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        if_not_exists=True,
    )
    op.create_index(
        "ix_affiliate_communication_drafts_owner_updated", "affiliate_communication_drafts", ["owner_admin_id", "updated_at"],
        if_not_exists=True,
    )


def downgrade():
    op.drop_index("ix_affiliate_communication_drafts_owner_updated", table_name="affiliate_communication_drafts")
    op.drop_table("affiliate_communication_drafts")
