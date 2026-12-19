"""Add private generated documents and versioned templates."""

import sqlalchemy as sa

from alembic import op
from app.services.modulistica.catalog_v1 import seed

revision = "20261219_02_modulistica"
down_revision = "20261219_01_member_status_text"
branch_labels = None
depends_on = None


def upgrade():
    templates = op.create_table(
        "document_templates",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("org_id", sa.Integer(), nullable=True),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("available", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["org_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_template_scope", "document_templates", ["org_id", "available"], unique=False
    )
    versions = op.create_table(
        "document_template_versions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("template_id", sa.Integer(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("author_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("spec", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(["author_id"], ["admin_users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(
            ["template_id"], ["document_templates.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("template_id", "revision", name="uq_doc_revision"),
    )
    op.create_table(
        "document_favorites",
        sa.Column("org_id", sa.Integer(), nullable=False),
        sa.Column("template_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["org_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["template_id"], ["document_templates.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("org_id", "template_id"),
    )
    op.create_table(
        "document_generation_jobs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("org_id", sa.Integer(), nullable=False),
        sa.Column("author_id", sa.Integer(), nullable=True),
        sa.Column("version_id", sa.Integer(), nullable=False),
        sa.Column("request_key", sa.String(length=80), nullable=False),
        sa.Column("digest", sa.String(length=64), nullable=False),
        sa.Column("state", sa.String(length=16), nullable=False),
        sa.Column("total", sa.Integer(), nullable=False),
        sa.Column("succeeded", sa.Integer(), nullable=False),
        sa.Column("pending", sa.JSON(), nullable=False),
        sa.Column("errors", sa.JSON(), nullable=False),
        sa.Column("inputs", sa.JSON(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["author_id"], ["admin_users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["org_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["version_id"], ["document_template_versions.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("org_id", "request_key", name="uq_generation_key"),
    )
    op.create_index(
        "ix_job_org", "document_generation_jobs", ["org_id", "id"], unique=False
    )
    op.create_index(
        "ix_job_ready",
        "document_generation_jobs",
        ["state", "updated_at"],
        unique=False,
    )
    op.create_table(
        "generated_documents",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("org_id", sa.Integer(), nullable=False),
        sa.Column("author_id", sa.Integer(), nullable=True),
        sa.Column("version_id", sa.Integer(), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=True),
        sa.Column("position", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column("number", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("archived", sa.Boolean(), nullable=False),
        sa.Column("storage_key", sa.String(length=32), nullable=True),
        sa.Column("size", sa.Integer(), nullable=True),
        sa.Column("snapshot", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(["author_id"], ["admin_users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(
            ["job_id"], ["document_generation_jobs.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(["org_id"], ["organizations.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["version_id"], ["document_template_versions.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("job_id", "position", name="uq_document_job_position"),
        sa.UniqueConstraint("storage_key"),
    )
    op.create_index(
        "ix_doc_scope_category",
        "generated_documents",
        ["org_id", "category"],
        unique=False,
    )
    op.create_index(
        "ix_doc_scope_time",
        "generated_documents",
        ["org_id", "archived", "created_at", "id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_generated_documents_job_id"),
        "generated_documents",
        ["job_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_generated_documents_version_id"),
        "generated_documents",
        ["version_id"],
        unique=False,
    )
    op.create_table(
        "generated_document_subjects",
        sa.Column("document_id", sa.Integer(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("member_id", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["document_id"], ["generated_documents.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["member_id"], ["members.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("document_id", "position"),
    )
    op.create_index(
        op.f("ix_generated_document_subjects_member_id"),
        "generated_document_subjects",
        ["member_id"],
        unique=False,
    )
    seed(op.get_bind(), templates, versions)


def downgrade():
    # Never drop an archive or an administrator's changes on rollback.
    raise RuntimeError(
        "Keep the additive document schema and restore a verified backup for schema rollback."
    )
