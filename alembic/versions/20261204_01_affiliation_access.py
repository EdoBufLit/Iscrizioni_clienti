"""Track approved affiliations whose organization access awaits activation."""

import sqlalchemy as sa
from alembic import op

revision = "20261204_01_affiliation_access"
down_revision = "20261201_02_standard_card_design"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("affiliation_applications") as batch:
        batch.add_column(sa.Column("pending_org_admin_id", sa.Integer(), nullable=True))
        batch.create_foreign_key(
            "fk_affiliations_pending_org_admin",
            "admin_users",
            ["pending_org_admin_id"],
            ["id"],
        )


def downgrade():
    with op.batch_alter_table("affiliation_applications") as batch:
        batch.drop_constraint("fk_affiliations_pending_org_admin", type_="foreignkey")
        batch.drop_column("pending_org_admin_id")
