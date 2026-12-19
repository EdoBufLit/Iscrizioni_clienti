from __future__ import annotations

import logging

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models import Organization

logger = logging.getLogger(__name__)

SCOPE_LOCK_NAMESPACE = 1

def _advisory_lock_key(domain_id: int, year: int, *, namespace: int = 0) -> int:
    raw_key = (
        ((namespace & 0xFFFF) << 48)
        | ((domain_id & 0xFFFF) << 32)
        | (year & 0xFFFFFFFF)
    )
    if raw_key >= (1 << 63):
        raw_key -= (1 << 64)
    return raw_key

def _acquire_allocation_lock(
    db: Session,
    *,
    domain_id: int,
    year: int,
    namespace: int = 0,
    immediate_sqlite: bool = True,
) -> None:
    dialect = db.get_bind().dialect.name
    if dialect == "postgresql":
        db.execute(
            text("SELECT pg_advisory_xact_lock(:lock_key)"),
            {"lock_key": _advisory_lock_key(domain_id, year, namespace=namespace)},
        )
        return
    if dialect == "sqlite":
        if immediate_sqlite:
            if db.in_transaction():
                logger.debug("sqlite_allocation_lock_skipped_existing_transaction")
                return
            # Acquire the SQLite writer lock before the first ORM SELECT.  A
            # Session.execute(PRAGMA ...) auto-begins the SQLAlchemy
            # transaction, which previously made the guard above skip
            # ``BEGIN IMMEDIATE`` on every call and allowed parallel workers
            # to read the same ``next_no`` value.
            connection = db.connection()
            connection.exec_driver_sql("PRAGMA busy_timeout = 5000")
            connection.exec_driver_sql("BEGIN IMMEDIATE")
            return
        db.execute(text("PRAGMA busy_timeout = 5000"))

def _acquire_sqlite_allocation_lock_before_read(db: Session) -> None:
    """Serialize SQLite allocation before resolving the organization.

    PostgreSQL uses the narrower advisory lock once the numbering domain is
    known.  SQLite only supports a database-level writer lock, so taking it
    before the first SELECT is both the smallest safe critical section and
    the only way to avoid a deferred read transaction racing another worker.
    """

    bind = db.get_bind()
    if bind is None or bind.dialect.name != "sqlite":
        return
    connection = db.connection()
    connection.exec_driver_sql("PRAGMA busy_timeout = 5000")
    # An ORM SELECT can autobegin the Session without starting a SQLite
    # transaction. Acquire the writer lock in that case too; never nest BEGIN
    # after a write or an already acquired request lock.
    if not connection.connection.driver_connection.in_transaction:
        connection.exec_driver_sql("BEGIN IMMEDIATE")

def lock_card_allocation(
    db: Session, org_id: int, year: int, *, require_active: bool = False
) -> Organization:
    """Lock the complete uniqueness domain until the caller commits/rolls back."""
    if year <= 0:
        raise HTTPException(status_code=400, detail="card_year non valido")
    _acquire_sqlite_allocation_lock_before_read(db)
    # Member uniqueness is per organization across all years. Always acquire
    # the organization before its shared scope, including legacy fallback lots.
    _acquire_allocation_lock(db, domain_id=org_id, year=0)
    db.flush()
    query = db.query(Organization).filter(Organization.id == org_id).populate_existing()
    if require_active:
        query = query.with_for_update(read=True)
    org = query.first()
    if org is None:
        raise HTTPException(status_code=404, detail="Organization not found")
    if require_active and (not org.is_active or org.deleted_at is not None):
        raise HTTPException(status_code=409, detail="Associazione inattiva")
    if org.numbering_scope_id is not None:
        _acquire_allocation_lock(db, domain_id=org.numbering_scope_id, year=0, namespace=SCOPE_LOCK_NAMESPACE)
    return org
