"""Use the six textual member states understood by the application.

Revision ID: 20261219_01_member_status_text
Revises: 20261207_01_manual_bool
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261219_01_member_status_text"
down_revision = "20261207_01_manual_bool"
branch_labels = None
depends_on = None

# Freeze the mapping here. Future application releases must not change this DDL.
_STATES = (
    "PENDING_VERIFICATION", "PENDING_DOCS", "PENDING_CARDS",
    "ACTIVE", "REJECTED", "EXPIRED",
)


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    column = next(c for c in sa.inspect(bind).get_columns("members") if c["name"] == "status")
    current = column["type"]
    if isinstance(current, postgresql.ENUM):
        if (current.name != "memberstatus" or column["default"] is not None
                or not set(current.enums).issubset(_STATES)):
            raise RuntimeError("Unexpected members.status enum or server default")
        # Convert and normalize in one rewrite. Preserve NULL and leave the
        # named type alone, since other objects could still depend on it.
        cases = " ".join(f"WHEN '{s}' THEN '{s.lower()}'" for s in _STATES)
        op.alter_column(
            "members", "status", existing_type=current, type_=sa.Text(),
            postgresql_using=f"CASE status::text {cases} ELSE status::text END",
        )
    elif isinstance(current, (sa.Text, sa.VARCHAR)):
        # Do not rewrite the live table or fire UPDATE triggers when canonical.
        members = sa.table("members", sa.column("status", sa.Text()))
        status = members.c.status
        legacy = status.in_(_STATES)
        if bind.scalar(sa.select(sa.exists().where(legacy))):
            mapping = {s: s.lower() for s in _STATES}
            bind.execute(members.update().where(legacy).values(
                status=sa.case(mapping, value=status, else_=status)
            ))
    else:
        raise RuntimeError("Unexpected members.status type")


def downgrade() -> None:
    # Compatibility downgrade only. The previous application expects lower-case
    # strings too. Reinstating the four-value enum would reject valid records
    # and would also change installations which have always used TEXT.
    pass
