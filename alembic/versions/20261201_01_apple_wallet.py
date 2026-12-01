"""Organization branding for Apple Wallet passes."""

from alembic import op
import sqlalchemy as sa

revision = "20261201_01_apple_wallet"
down_revision = "20261115_01_card_year_override"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("organizations", sa.Column("apple_wallet_background_color", sa.String(7), nullable=True))
    op.add_column("organizations", sa.Column("apple_wallet_foreground_color", sa.String(7), nullable=True))
    op.add_column("organizations", sa.Column("apple_wallet_label_color", sa.String(7), nullable=True))
    op.add_column("organizations", sa.Column("apple_wallet_title", sa.String(40), nullable=True))


def downgrade():
    op.drop_column("organizations", "apple_wallet_title")
    op.drop_column("organizations", "apple_wallet_label_color")
    op.drop_column("organizations", "apple_wallet_foreground_color")
    op.drop_column("organizations", "apple_wallet_background_color")
