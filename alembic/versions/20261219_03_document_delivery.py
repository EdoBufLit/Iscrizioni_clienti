"""Explicit individual PDF delivery and accounting provenance."""
from alembic import op
import sqlalchemy as sa

revision = "20261219_03_document_delivery"
down_revision = "20261219_02_modulistica"
branch_labels = depends_on = None


def upgrade():
    with op.batch_alter_table("generated_documents") as batch:
        batch.add_column(sa.Column("allocation_id", sa.Integer()))
        batch.add_column(sa.Column("membership_year", sa.Integer()))
        batch.create_foreign_key("fk_doc_allocation", "accounting_allocations",
                                 ["allocation_id"], ["id"], ondelete="RESTRICT")
        batch.create_index("ix_doc_allocation", ["org_id", "allocation_id"])
    op.create_table(
        "document_publications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("org_id", sa.Integer(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("document_id", sa.Integer(), sa.ForeignKey("generated_documents.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("member_id", sa.Integer(), sa.ForeignKey("members.id", ondelete="SET NULL")),
        sa.Column("version_id", sa.Integer(), nullable=False),
        sa.Column("digest", sa.String(64), nullable=False),
        sa.Column("required", sa.Boolean(), nullable=False),
        sa.Column("published_at", sa.DateTime(), nullable=False),
        sa.Column("confirmed_by", sa.String(80)),
        *[sa.Column(key, sa.DateTime()) for key in
          ("viewed_at", "downloaded_at", "confirmed_at", "revoked_at", "notified_at", "emailed_at")],
    )
    op.create_index("ix_delivery_member", "document_publications", ["org_id", "member_id", "revoked_at", "id"])
    op.create_index("ix_delivery_doc", "document_publications", ["document_id", "id"])
    live = sa.text("revoked_at IS NULL")
    op.create_index("uq_live_delivery", "document_publications", ["document_id"], unique=True,
                    postgresql_where=live, sqlite_where=live)
    op.create_table(
        "document_publication_batches",
        sa.Column("job_id", sa.Integer(), sa.ForeignKey("document_generation_jobs.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("author_id", sa.Integer(), sa.ForeignKey("admin_users.id", ondelete="SET NULL")),
        sa.Column("pending", sa.JSON(), nullable=False),
        sa.Column("required", sa.Boolean(), nullable=False),
        sa.Column("done", sa.Boolean(), nullable=False, index=True),
        sa.Column("succeeded", sa.Integer(), nullable=False),
        sa.Column("skipped", sa.Integer(), nullable=False),
    )


def downgrade():
    raise RuntimeError("Conservare lo storico delle prese visione. Ripristinare il backup per il rollback.")
