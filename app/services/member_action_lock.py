"""Shared SQLite writer lock for individual and bulk member operations."""
from __future__ import annotations

from sqlalchemy.orm import Session


def acquire_sqlite_member_action_lock(db: Session) -> None:
    """SQLite ignores FOR UPDATE: take its writer lock before reading throttle.

    This also serializes the legacy single-member access endpoint against a
    bulk run across processes. PostgreSQL uses the narrower run/member locks.
    """
    if db.get_bind().dialect.name != "sqlite":
        return
    connection = db.connection()
    connection.exec_driver_sql("PRAGMA busy_timeout = 5000")
    if not connection.connection.driver_connection.in_transaction:
        connection.exec_driver_sql("BEGIN IMMEDIATE")
