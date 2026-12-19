from app.time_utils import utcnow_naive
import uuid
from datetime import datetime, timedelta

import pytest

from app.db import SessionLocal
from app.models import AdminRole, AdminUser, OperationLog, Organization
from app.models_affiliation import AffiliationApplication


@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()


def _login_super_admin(client):
    client.post("/api/super-admin/auth/logout")
    response = client.post(
        "/api/super-admin/auth/login",
        json={"email": "admin@assonam.it", "password": "admin"},
    )
    assert response.status_code == 200, response.text


def _seed_organizations(db, *, prefix: str, count: int):
    base_dt = datetime(2026, 1, 1, 12, 0, 0)
    organizations = []
    for index in range(count):
        organizations.append(
            Organization(
                name=f"{prefix} Association {index:03d}",
                slug=f"{prefix}-{index:03d}",
                email=f"{prefix}-{index:03d}@example.com",
                privacy_version="v1",
                is_active=True,
                created_at=base_dt + timedelta(minutes=index),
            )
        )

    db.add_all(organizations)
    db.commit()


def test_super_admin_organizations_paginates_filtered_results(client, db):
    _login_super_admin(client)
    prefix = f"org-page-{uuid.uuid4().hex[:8]}"
    _seed_organizations(db, prefix=prefix, count=120)

    page_1 = client.get(
        "/api/admin/organizations",
        params={"q": prefix, "page": 1, "page_size": 50},
    )
    assert page_1.status_code == 200, page_1.text
    payload_1 = page_1.json()
    assert payload_1["page"] == 1
    assert payload_1["page_size"] == 50
    assert payload_1["total"] == 120
    assert payload_1["total_pages"] == 3
    assert len(payload_1["items"]) == 50

    page_3 = client.get(
        "/api/admin/organizations",
        params={"q": prefix, "page": 3, "page_size": 50},
    )
    assert page_3.status_code == 200, page_3.text
    payload_3 = page_3.json()
    assert payload_3["page"] == 3
    assert payload_3["page_size"] == 50
    assert payload_3["total"] == 120
    assert payload_3["total_pages"] == 3
    assert len(payload_3["items"]) == 20


def test_super_admin_organizations_searches_name_slug_and_email(client, db):
    _login_super_admin(client)
    prefix = f"org-search-{uuid.uuid4().hex[:8]}"
    search_term = f"oasi-{uuid.uuid4().hex[:6]}"
    base_dt = datetime(2026, 1, 2, 9, 0, 0)
    organizations = [
        Organization(
            name=f"{prefix} {search_term} club",
            slug=f"{prefix}-name-match",
            email=f"{prefix}-a@example.com",
            privacy_version="v1",
            is_active=True,
            created_at=base_dt,
        ),
        Organization(
            name=f"{prefix} Delta Club",
            slug=f"{prefix}-slug-{search_term}",
            email=f"{prefix}-b@example.com",
            privacy_version="v1",
            is_active=True,
            created_at=base_dt + timedelta(minutes=1),
        ),
        Organization(
            name=f"{prefix} Gamma Club",
            slug=f"{prefix}-email-match",
            email=f"contatti-{search_term}-{prefix}@example.com",
            privacy_version="v1",
            is_active=True,
            created_at=base_dt + timedelta(minutes=2),
        ),
        Organization(
            name=f"{prefix} Extra Club",
            slug=f"{prefix}-no-match",
            email=f"{prefix}-no-match@example.com",
            privacy_version="v1",
            is_active=True,
            created_at=base_dt + timedelta(minutes=3),
        ),
    ]
    db.add_all(organizations)
    db.commit()

    response = client.get(
        "/api/admin/organizations",
        params={"q": search_term, "page": 1, "page_size": 50},
    )
    assert response.status_code == 200, response.text

    payload = response.json()
    assert payload["page"] == 1
    assert payload["page_size"] == 50
    assert payload["total"] == 3
    assert payload["total_pages"] == 1
    matching_slugs = {item["slug"] for item in payload["items"] if item["slug"].startswith(prefix)}
    assert matching_slugs == {
        f"{prefix}-name-match",
        f"{prefix}-slug-{search_term}",
        f"{prefix}-email-match",
    }


def test_super_admin_can_enable_custom_membership_types_per_organization(client):
    _login_super_admin(client)
    suffix = uuid.uuid4().hex[:8]

    create_res = client.post(
        "/api/super-admin/organizations",
        json={
            "name": f"Membership Org {suffix}",
            "slug": f"membership-org-{suffix}",
            "email": f"membership-org-{suffix}@example.com",
            "privacy_version": "v1",
            "custom_membership_types_enabled": True,
        },
    )
    assert create_res.status_code == 200, create_res.text
    created = create_res.json()
    assert created["custom_membership_types_enabled"] is True

    patch_res = client.patch(
        f"/api/super-admin/organizations/{created['id']}",
        json={"custom_membership_types_enabled": False},
    )
    assert patch_res.status_code == 200, patch_res.text
    patched = patch_res.json()
    assert patched["custom_membership_types_enabled"] is False


def test_suspend_reactivate_and_find_an_association_without_changing_admin_flags(client, db):
    _login_super_admin(client)
    prefix = f"org-suspension-{uuid.uuid4().hex[:8]}"
    _seed_organizations(db, prefix=prefix, count=3)
    organization, other_active, archived = db.query(Organization).filter(
        Organization.slug.startswith(prefix)
    ).order_by(Organization.id).all()
    archived.is_active = False
    archived.deleted_at = utcnow_naive()
    admins = [
        AdminUser(org_id=organization.id, email=f"{prefix}-{active}@example.com",
                  role=AdminRole.ORG_ADMIN, is_active=active)
        for active in (True, False)
    ]
    db.add_all(admins)
    db.commit()

    route = f"/api/admin/organizations/{organization.id}"
    for _ in range(2):
        response = client.patch(route, json={"is_active": False})
        assert response.status_code == 200, response.text
        assert response.json()["is_active"] is False
        assert response.json()["is_archived"] is False

    filtered = client.get("/api/admin/organizations", params={"q": prefix, "status": "suspended"})
    assert filtered.status_code == 200, filtered.text
    assert [item["id"] for item in filtered.json()["items"]] == [organization.id]
    assert filtered.json()["summary"]["suspended"] == 1
    active = client.get("/api/admin/organizations", params={"q": prefix, "status": "active"}).json()
    assert [item["id"] for item in active["items"]] == [other_active.id]
    assert client.patch(f"/api/admin/organizations/{archived.id}", json={"is_active": True}).status_code == 409

    response = client.patch(route, json={"is_active": True})
    assert response.status_code == 200, response.text
    assert response.json()["is_active"] is True
    assert client.get("/api/admin/organizations", params={"q": prefix, "status": "suspended"}).json()["total"] == 0
    db.expire_all()
    assert [admin.is_active for admin in admins] == [True, False]
    events = db.query(OperationLog).filter_by(org_id=organization.id, action="org.update").order_by(OperationLog.id).all()
    assert [event.metadata_json for event in events] == [
        {"is_active": False, "previous_is_active": True},
        {"is_active": True, "previous_is_active": False},
    ]


def test_suspended_affiliation_is_linked_and_still_requires_affiliation_activation(client, db):
    _login_super_admin(client)
    prefix = f"org-pending-access-{uuid.uuid4().hex[:8]}"
    _seed_organizations(db, prefix=prefix, count=1)
    organization = db.query(Organization).filter(Organization.slug.startswith(prefix)).one()
    organization.is_active = False
    admin = AdminUser(org_id=organization.id, role=AdminRole.ORG_ADMIN,
                      email=f"{prefix}@example.com", is_active=False)
    db.add(admin)
    db.flush()
    application = AffiliationApplication(
        public_token=uuid.uuid4().hex, approved_org_id=organization.id, pending_org_admin_id=admin.id,
        status="approved", payment_method="bank_transfer", payment_status="payment_under_review",
    )
    db.add(application)
    db.commit()

    route = f"/api/admin/organizations/{organization.id}"
    for payload in (
        client.get("/api/admin/organizations", params={"q": prefix, "status": "suspended"}).json()["items"][0],
        client.get(route).json(),
        client.patch(route, json={"description": "Segreteria"}).json(),
    ):
        assert payload["affiliation_application_id"] == application.id
        assert payload["affiliation_status"] == "approved"
        assert payload["affiliation_activation_pending"] is True

    assert client.patch(route, json={"is_active": True}).status_code == 409
    verify = client.post(f"/api/super-admin/affiliations/{application.id}/payment/verify", json={"verified": True})
    assert verify.status_code == 200, verify.text
    assert client.patch(route, json={"is_active": True}).status_code == 409
    db.refresh(organization)
    assert organization.is_active is False
