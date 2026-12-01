"""Store the design chosen when a card is issued."""

from alembic import op
import sqlalchemy as sa

revision = "20261201_02_standard_card_design"
down_revision = "20261201_01_apple_wallet"
branch_labels = None
depends_on = None

_CARD_TABLES = ("members", "annual_membership_terms", "temporary_membership_purchases")


def upgrade():
    for table in _CARD_TABLES:
        op.add_column(table, sa.Column("card_design_variant", sa.String(32), nullable=True))


def downgrade():
    for table in reversed(_CARD_TABLES):
        op.drop_column(table, "card_design_variant")
