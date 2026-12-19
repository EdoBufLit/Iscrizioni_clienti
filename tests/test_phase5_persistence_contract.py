"""Characterize the SQLAlchemy registry and renewal access policy across extractions."""
import hashlib
from types import SimpleNamespace

from app import models
from app.db import Base
from app.services.renewals import can_access_member_account


def test_model_registry_and_columns():
    rows = []
    for mapper in sorted(Base.registry.mappers, key=lambda m: m.local_table.name):
        if mapper.class_.__module__ in {
            "app.models", "app.models_wallet", "app.models_accounting", "app.models_member_bulk",
            "app.models_members", "app.models_bookings", "app.models_organization", "app.models_payments",
        }:
            table = mapper.local_table
            assert getattr(models, mapper.class_.__name__) is mapper.class_
            columns = [(c.name, str(c.type), c.nullable, c.primary_key,
                        sorted(f.target_fullname for f in c.foreign_keys)) for c in table.columns]
            relationships = sorted((r.key, r.mapper.class_.__name__, r.back_populates) for r in mapper.relationships)
            rows.append((table.name, columns, relationships))
    assert hashlib.sha256(repr(rows).encode()).hexdigest() == "edfc3c89adb1029ae93145a4b25be3bf8ae7dcd4662ddf74e8ee503b94ee87a1"


def test_renewal_access_requires_proven_prior_card_for_expired_member():
    member = SimpleNamespace(status=models.MemberStatus.EXPIRED, deleted_at=None, card_no=11, card_year=2025)
    assert can_access_member_account(member)
    member.card_year = None
    assert not can_access_member_account(member)
    member.status = " ACTIVE "
    assert can_access_member_account(member)
    member.deleted_at = object()
    assert not can_access_member_account(member)
    assert not can_access_member_account(None)
