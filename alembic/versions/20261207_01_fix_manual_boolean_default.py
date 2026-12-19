"""Use a PostgreSQL-compatible default for manual member flags.

Revision ID: 20261207_01_manual_bool
Revises: 20261206_01_comm_drafts
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261207_01_manual_bool"
down_revision: Union[str, Sequence[str], None] = "20261206_01_comm_drafts"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    # SQLite already uses DEFAULT 0 and cannot ALTER COLUMN in place.
    if bind.dialect.name != "postgresql":
        return
    for column in sa.inspect(bind).get_columns("members"):
        if column["name"] == "is_manual" and column["default"] is None:
            op.alter_column("members", "is_manual", server_default=sa.false())
            break


def downgrade() -> None:
    # The preceding revision and the old application also expect DEFAULT false.
    pass
