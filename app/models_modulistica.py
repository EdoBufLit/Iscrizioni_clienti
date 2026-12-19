"""Private administrative documents. Only an unowned template can be global."""

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    event,
)

from app.model_base import Base
from app.time_utils import utcnow_naive


class Template(Base):
    __tablename__ = "document_templates"
    id = Column(Integer, primary_key=True)
    org_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"))
    revision = Column(Integer, nullable=False, default=1)
    available = Column(Boolean, nullable=False, default=False)
    __table_args__ = (Index("ix_template_scope", "org_id", "available"),)


class Version(Base):
    __tablename__ = "document_template_versions"
    id = Column(Integer, primary_key=True)
    template_id = Column(
        Integer, ForeignKey("document_templates.id", ondelete="CASCADE"), nullable=False
    )
    revision = Column(Integer, nullable=False)
    author_id = Column(Integer, ForeignKey("admin_users.id", ondelete="SET NULL"))
    created_at = Column(DateTime, nullable=False, default=utcnow_naive)
    spec = Column(JSON, nullable=False)
    __table_args__ = (
        UniqueConstraint("template_id", "revision", name="uq_doc_revision"),
    )


class Favorite(Base):
    __tablename__ = "document_favorites"
    org_id = Column(
        Integer, ForeignKey("organizations.id", ondelete="CASCADE"), primary_key=True
    )
    template_id = Column(
        Integer,
        ForeignKey("document_templates.id", ondelete="CASCADE"),
        primary_key=True,
    )


class Job(Base):
    __tablename__ = "document_generation_jobs"
    id = Column(Integer, primary_key=True)
    org_id = Column(
        Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    author_id = Column(Integer, ForeignKey("admin_users.id", ondelete="SET NULL"))
    version_id = Column(
        Integer,
        ForeignKey("document_template_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    request_key = Column(String(80), nullable=False)
    digest = Column(String(64), nullable=False)
    state = Column(String(16), nullable=False)
    total = Column(Integer, nullable=False)
    succeeded = Column(Integer, default=0, nullable=False)
    pending = Column(JSON, nullable=False)
    errors = Column(JSON, nullable=False, default=list)
    inputs = Column(JSON, nullable=False)
    attempts = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=utcnow_naive)
    updated_at = Column(
        DateTime, nullable=False, default=utcnow_naive, onupdate=utcnow_naive
    )
    __table_args__ = (
        UniqueConstraint("org_id", "request_key", name="uq_generation_key"),
        Index("ix_job_ready", "state", "updated_at"),
        Index("ix_job_org", "org_id", "id"),
    )


class Document(Base):
    __tablename__ = "generated_documents"
    id = Column(Integer, primary_key=True)
    org_id = Column(
        Integer, ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False
    )
    author_id = Column(Integer, ForeignKey("admin_users.id", ondelete="SET NULL"))
    version_id = Column(
        Integer,
        ForeignKey("document_template_versions.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    job_id = Column(
        Integer,
        ForeignKey("document_generation_jobs.id", ondelete="SET NULL"),
        index=True,
    )
    position = Column(Integer)
    title = Column(String(160), nullable=False)
    category = Column(String(80), nullable=False)
    number = Column(String(64))
    created_at = Column(DateTime, nullable=False, default=utcnow_naive)
    archived = Column(Boolean, default=False, nullable=False)
    storage_key = Column(String(32), unique=True)
    size = Column(Integer)
    allocation_id = Column(Integer, ForeignKey("accounting_allocations.id", ondelete="RESTRICT"))
    membership_year = Column(Integer)
    snapshot = Column(JSON, nullable=False)
    __table_args__ = (
        UniqueConstraint("job_id", "position", name="uq_document_job_position"),
        Index("ix_doc_allocation", "org_id", "allocation_id"),
        Index("ix_doc_scope_time", "org_id", "archived", "created_at", "id"),
        Index("ix_doc_scope_category", "org_id", "category"),
        {"sqlite_autoincrement": True},
    )


class Subject(Base):
    __tablename__ = "generated_document_subjects"
    document_id = Column(
        Integer,
        ForeignKey("generated_documents.id", ondelete="CASCADE"),
        primary_key=True,
    )
    position = Column(Integer, primary_key=True)
    member_id = Column(
        Integer, ForeignKey("members.id", ondelete="SET NULL"), index=True
    )


@event.listens_for(Version.__table__, "after_create")
def seed_fresh_schema(table, connection, **kwargs):
    # Local create_all + stamp head bypasses data migrations.
    from app.services.modulistica.catalog_v1 import seed

    seed(connection, Template.__table__, table)


class Publication(Base):
    """One delivery of one immutable PDF. Revocation closes this delivery."""
    __tablename__ = "document_publications"
    id = Column(Integer, primary_key=True)
    org_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    document_id = Column(Integer, ForeignKey("generated_documents.id", ondelete="RESTRICT"), nullable=False)
    member_id = Column(Integer, ForeignKey("members.id", ondelete="SET NULL"))
    version_id = Column(Integer, nullable=False)
    digest = Column(String(64), nullable=False)
    required = Column(Boolean, nullable=False)
    published_at = Column(DateTime, nullable=False, default=utcnow_naive)
    viewed_at = Column(DateTime)
    downloaded_at = Column(DateTime)
    confirmed_at = Column(DateTime)
    confirmed_by = Column(String(80))
    revoked_at = Column(DateTime)
    notified_at = Column(DateTime)
    emailed_at = Column(DateTime)
    __table_args__ = (
        Index("ix_delivery_member", "org_id", "member_id", "revoked_at", "id"),
        Index("ix_delivery_doc", "document_id", "id"),
        Index("uq_live_delivery", "document_id", unique=True,
              postgresql_where=revoked_at.is_(None), sqlite_where=revoked_at.is_(None)),
    )


class PublicationBatch(Base):
    __tablename__ = "document_publication_batches"
    job_id = Column(Integer, ForeignKey("document_generation_jobs.id", ondelete="CASCADE"), primary_key=True)
    author_id = Column(Integer, ForeignKey("admin_users.id", ondelete="SET NULL"))
    pending = Column(JSON, nullable=False)
    required = Column(Boolean, nullable=False)
    done = Column(Boolean, nullable=False, default=False, index=True)
    succeeded = Column(Integer, nullable=False, default=0)
    skipped = Column(Integer, nullable=False, default=0)
