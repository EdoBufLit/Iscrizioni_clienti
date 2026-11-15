"""Per-association next-year issuance, without rewriting issued cards."""

from alembic import op
import sqlalchemy as sa

revision = "20261115_01_card_year_override"
down_revision = "20261113_01_central_whatsapp"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("organizations", sa.Column("next_year_card_requests_source_year", sa.Integer(), nullable=True))
    op.add_column("organizations", sa.Column("next_year_card_requests_enabled_at", sa.DateTime(), nullable=True))
    op.add_column("card_batches", sa.Column("issuance_year", sa.Integer(), nullable=True))


def downgrade():
    op.drop_column("card_batches", "issuance_year")
    op.drop_column("organizations", "next_year_card_requests_enabled_at")
    op.drop_column("organizations", "next_year_card_requests_source_year")
