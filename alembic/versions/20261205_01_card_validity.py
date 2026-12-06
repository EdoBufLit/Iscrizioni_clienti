"""Store optional issue-date validity for dedicated annual cards."""

import sqlalchemy as sa
from alembic import op

revision = "20261205_01_card_validity"
down_revision = "20261204_03_affil_notices"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "organizations",
        sa.Column("annual_card_rolling_validity", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column("members", sa.Column("annual_rolling_valid_through", sa.Date(), nullable=True))
    op.add_column(
        "annual_membership_terms",
        sa.Column("rolling_validity", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade():
    op.drop_column("annual_membership_terms", "rolling_validity")
    op.drop_column("members", "annual_rolling_valid_through")
    op.drop_column("organizations", "annual_card_rolling_validity")
