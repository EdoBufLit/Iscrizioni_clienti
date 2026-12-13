import hashlib
import hmac
import json
import time
import uuid
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.config import settings
from app.db import SessionLocal
from app.models import AdminRole, AdminUser, EmailOutbox, Organization
from app.models_affiliation import AffiliationApplication, AffiliationEvent, AffiliationVideoMode, VideoJob, VideoJobStatus
from app.utils import clear_captured_emails, get_captured_emails


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def _login_super_admin(client):
    client.post("/api/super-admin/auth/logout")
    response = client.post(
        "/api/super-admin/auth/login",
        json={"email": "admin@assonam.it", "password": "admin"},
    )
    assert response.status_code == 200, response.text


def _create_draft(client, email: str) -> dict:
    response = client.post(
        "/api/affiliazione/draft",
        json={"applicant_email": email},
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_affiliation_draft_exposes_configured_fee(client, monkeypatch):
    monkeypatch.setattr(settings, "STRIPE_AFFILIATION_PRICE_CENTS", 12345, raising=False)
    monkeypatch.setattr(settings, "AFFILIATION_FEE_CURRENCY", "EUR", raising=False)

    draft = _create_draft(client, email=f"fee-{uuid.uuid4().hex[:10]}@example.com")

    assert draft["payment_amount_cents"] == 12345
    assert draft["payment_config"]["fee_amount_cents"] == 12345
    assert draft["payment_config"]["fee_amount"] == 123.45
    assert draft["payment_config"]["fee_currency"] == "EUR"
    assert draft["payment_config"]["payment_enabled"] is True


def test_affiliation_draft_handles_missing_fee_without_ready_payment(client, monkeypatch):
    monkeypatch.setattr(settings, "STRIPE_AFFILIATION_PRICE_CENTS", 0, raising=False)

    draft = _create_draft(client, email=f"missing-fee-{uuid.uuid4().hex[:10]}@example.com")

    assert draft["payment_amount_cents"] == 0
    assert draft["payment_config"]["fee_amount_cents"] is None
    assert draft["payment_config"]["fee_amount"] is None
    assert draft["payment_config"]["payment_enabled"] is False


@pytest.mark.parametrize(
    ("status", "stripe_session", "expected_cents"),
    [
        ("draft", None, 30000),
        ("draft", "cs_existing_quote", 9000),
        ("under_review", None, 9000),
    ],
)
def test_affiliation_fee_update_preserves_submitted_and_checkout_quotes(
    client, db, monkeypatch, status, stripe_session, expected_cents
):
    monkeypatch.setattr(settings, "STRIPE_AFFILIATION_PRICE_CENTS", 9000)
    draft = _create_draft(client, email=f"existing-quote-{uuid.uuid4().hex[:8]}@example.com")
    assert draft["payment_amount_cents"] == 9000
    application = db.get(AffiliationApplication, draft["id"])
    application.status = status
    application.stripe_checkout_session_id = stripe_session
    db.commit()
    monkeypatch.setattr(settings, "STRIPE_AFFILIATION_PRICE_CENTS", 30000)

    url = f"/api/affiliazione/draft/{draft['public_token']}"
    retrieved = client.get(url)
    assert retrieved.status_code == 200, retrieved.text
    assert retrieved.json()["payment_config"]["fee_amount_cents"] == expected_cents
    assert retrieved.json()["payment_amount_cents"] == expected_cents


def _patch_required_fields(client, token: str, *, email: str, payment_method: str):
    response = client.patch(
        f"/api/affiliazione/draft/{token}",
        json={
            "organization_name": f"Associazione Test {uuid.uuid4().hex[:8]}",
            "organization_legal_name": f"Associazione Legale {uuid.uuid4().hex[:8]}",
            "address_line1": "Via Test 1",
            "city": "Roma",
            "province": "RM",
            "postal_code": "00100",
            "country": "Italy",
            "applicant_full_name": "Mario Rossi",
            "applicant_email": email,
            "applicant_phone": "+3906000000",
            "payment_method": payment_method,
            "manual_contact": "Segreteria ASSONAM",
        },
    )
    assert response.status_code == 200, response.text


def _replace_required_people(client, token: str):
    response = client.put(
        f"/api/affiliazione/draft/{token}/people",
        json={
            "items": [
                {
                    "role": "presidente",
                    "full_name": "Mario Rossi",
                    "email": "presidente@example.com",
                    "phone": "+3906111111",
                },
                {
                    "role": "segretario",
                    "full_name": "Giulia Bianchi",
                    "email": "segretario@example.com",
                    "phone": "+3906222222",
                },
                {
                    "role": "tesoriere",
                    "full_name": "Luca Verdi",
                    "email": "tesoriere@example.com",
                    "phone": "+3906333333",
                },
            ]
        },
    )
    assert response.status_code == 200, response.text


def _upload_required_docs(client, token: str):
    pdf_bytes = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF"
    for doc_type in [
        "statuto",
        "atto_costitutivo",
        "documento_presidente",
        "codice_fiscale_presidente",
        "documento_vicepresidente",
        "documento_segretario_tesoriere",
    ]:
        response = client.post(
            f"/api/affiliazione/draft/{token}/documents",
            data={"doc_type": doc_type},
            files={"file": (f"{doc_type}.pdf", pdf_bytes, "application/pdf")},
        )
        assert response.status_code == 200, response.text


def test_affiliation_submit_requires_documents(client, db):
    email = f"draft-missing-docs-{uuid.uuid4().hex[:10]}@example.com"
    draft = _create_draft(client, email=email)
    token = draft["public_token"]

    _patch_required_fields(
        client,
        token,
        email=email,
        payment_method="cash",
    )
    _replace_required_people(client, token)

    response = client.post(f"/api/affiliazione/draft/{token}/submit")
    assert response.status_code == 422, response.text
    detail = response.json().get("detail") or {}
    issues = detail.get("issues") if isinstance(detail, dict) else []
    assert any(str(item.get("field", "")).startswith("documents.") for item in issues)
    assert db.query(EmailOutbox).count() == 0


def test_affiliation_submit_records_current_terms_and_quote(client, db, monkeypatch):
    monkeypatch.setattr(settings, "STRIPE_AFFILIATION_PRICE_CENTS", 30000)
    email = f"terms-quote-{uuid.uuid4().hex[:8]}@example.com"
    draft = _create_draft(client, email=email)
    token = draft["public_token"]
    _patch_required_fields(client, token, email=email, payment_method="cash")
    _replace_required_people(client, token)
    _upload_required_docs(client, token)
    url = f"/api/affiliazione/draft/{token}/submit"

    assert client.post(url, json={"terms_version": "2026-01-01", "quoted_fee_cents": 30000}).status_code == 409
    assert client.post(url, json={"terms_version": "2026-12-04", "quoted_fee_cents": 9000}).status_code == 409
    assert db.query(EmailOutbox).count() == 0

    submitted = client.post(url, json={"terms_version": "2026-12-04", "quoted_fee_cents": 30000})
    assert submitted.status_code == 200, submitted.text
    assert submitted.json()["application"]["payment_config"]["fee_amount"] == 300
    event = db.query(AffiliationEvent).filter_by(
        application_id=draft["id"], event_type="application_submitted"
    ).one()
    assert event.payload_json["terms_version"] == "2026-12-04"
    assert event.payload_json["quoted_fee_cents"] == 30000
    assert db.get(AffiliationApplication, draft["id"]).payment_amount_cents == 30000


@pytest.mark.parametrize(("charged_cents", "status"), [(9000, 503), (30000, 200)])
def test_affiliation_stripe_checkout_matches_quoted_annual_fee(client, db, monkeypatch, charged_cents, status):
    monkeypatch.setattr(settings, "STRIPE_AFFILIATION_PRICE_CENTS", 30000)
    monkeypatch.setattr(settings, "STRIPE_SECRET_KEY", "sk_test_affiliation")
    monkeypatch.setattr(settings, "STRIPE_WEBHOOK_SECRET", "whsec_test_affiliation")
    monkeypatch.setattr(settings, "STRIPE_PRICE_ID", "price_test_affiliation")
    monkeypatch.setattr(settings, "STRIPE_PUBLISHABLE_KEY", "pk_test_affiliation")
    monkeypatch.setattr(
        "app.routes.affiliation.requests.post",
        lambda *args, **kwargs: SimpleNamespace(
            ok=True,
            content=b"stripe",
            json=lambda: {
                "id": "cs_price_check",
                "url": "https://checkout.stripe.com/test",
                "amount_total": charged_cents,
                "currency": "eur",
            },
        ),
    )
    draft = _create_draft(client, email=f"stripe-quote-{uuid.uuid4().hex[:8]}@example.com")
    checkout = client.post(f"/api/affiliazione/draft/{draft['public_token']}/stripe/checkout")
    assert checkout.status_code == status, checkout.text
    application = db.get(AffiliationApplication, draft["id"])
    assert application.stripe_checkout_session_id == ("cs_price_check" if status == 200 else None)


def test_affiliation_stripe_checkout_disabled_returns_503(client):
    email = f"draft-stripe-disabled-{uuid.uuid4().hex[:10]}@example.com"
    draft = _create_draft(client, email=email)
    token = draft["public_token"]

    response = client.post(f"/api/affiliazione/draft/{token}/stripe/checkout")
    assert response.status_code == 503, response.text
    assert (
        response.json().get("detail")
        == "Stripe non configurato. Usa Bonifico o Contanti."
    )


def test_affiliation_stripe_payment_selection_rejected_when_disabled(client):
    email = f"draft-stripe-selection-{uuid.uuid4().hex[:10]}@example.com"
    draft = _create_draft(client, email=email)
    token = draft["public_token"]

    response = client.patch(
        f"/api/affiliazione/draft/{token}",
        json={"payment_method": "stripe"},
    )
    assert response.status_code == 400, response.text
    assert (
        response.json().get("detail")
        == "Pagamento con carta non disponibile. Seleziona Bonifico o Contanti."
    )


def test_super_admin_can_delete_draft_affiliation(client):
    email = f"draft-delete-{uuid.uuid4().hex[:10]}@example.com"
    draft = _create_draft(client, email=email)
    application_id = int(draft["id"])

    _login_super_admin(client)

    delete_response = client.delete(f"/api/super-admin/affiliations/{application_id}")
    assert delete_response.status_code == 200, delete_response.text
    payload = delete_response.json()
    assert payload.get("ok") is True
    assert int(payload.get("deleted_id")) == application_id

    detail_response = client.get(f"/api/super-admin/affiliations/{application_id}")
    assert detail_response.status_code == 404, detail_response.text


def test_super_admin_affiliation_views_redact_public_token(client):
    email = f"draft-admin-redaction-{uuid.uuid4().hex[:10]}@example.com"
    draft = _create_draft(client, email=email)
    application_id = int(draft["id"])

    _login_super_admin(client)

    list_response = client.get(
        "/api/super-admin/affiliations",
        params={"q": email, "page_size": 100},
    )
    assert list_response.status_code == 200, list_response.text
    items = list_response.json()["items"]
    current_item = next(item for item in items if int(item["id"]) == application_id)
    assert current_item["public_token"] is None

    detail_response = client.get(f"/api/super-admin/affiliations/{application_id}")
    assert detail_response.status_code == 200, detail_response.text
    detail_payload = detail_response.json()
    assert detail_payload["public_token"] is None
    assert detail_payload["resume_url"] is None
    assert (
        detail_payload["payment_config"]["reference_code"]
        == f"AFF-{application_id:06d}"
    )


def test_super_admin_affiliations_summary_uses_filtered_dataset_not_page(client, db):
    marker = f"summary-{uuid.uuid4().hex[:8]}"
    statuses = [
        ("under_review", "payment_under_review"),
        ("approved", "verified"),
        ("rejected", "checkout_pending"),
    ]

    application_ids = []
    for index, (status, payment_status) in enumerate(statuses):
        draft = _create_draft(client, email=f"{marker}-{index}@example.com")
        application_ids.append(int(draft["id"]))
        application = (
            db.query(AffiliationApplication)
            .filter(AffiliationApplication.id == int(draft["id"]))
            .first()
        )
        assert application is not None
        application.organization_name = f"{marker} associazione {index}"
        application.applicant_full_name = f"Referente {marker}-{index}"
        application.status = status
        application.payment_status = payment_status
    db.commit()

    _login_super_admin(client)
    response = client.get(
        "/api/super-admin/affiliations",
        params={"q": marker, "page_size": 1, "page": 1},
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert len(payload["items"]) == 1
    assert payload["total"] == len(application_ids)
    assert payload["summary"] == {
        "total": 3,
        "in_review": 1,
        "approved": 1,
        "rejected": 1,
        "payment_pending": 2,
    }
    assert payload["items"][0]["documents_approved"] == 0
    assert payload["items"][0]["documents_required"] == 6
    assert payload["items"][0]["id"] == application_ids[-1]

    oldest = client.get(
        "/api/super-admin/affiliations",
        params={"q": f"Referente {marker}", "order": "oldest", "page_size": 1},
    )
    assert oldest.status_code == 200, oldest.text
    assert oldest.json()["items"][0]["id"] == application_ids[0]
    assert oldest.json()["items"][0]["applicant_full_name"] == f"Referente {marker}-0"

    todo_response = client.get(
        "/api/super-admin/affiliations",
        params={"q": marker, "status": "todo", "page_size": 20},
    )
    assert todo_response.status_code == 200, todo_response.text
    todo_payload = todo_response.json()
    assert todo_payload["total"] == 1
    assert [item["status"] for item in todo_payload["items"]] == ["under_review"]
    assert todo_payload["summary"] == payload["summary"]


def test_affiliation_requires_document_review_and_manual_activation(client, db, drain_email_outbox, monkeypatch):
    monkeypatch.setattr(settings, "EMAIL_MODE", "test", raising=False)
    monkeypatch.setattr(settings, "ASSONAM_WHATSAPP_BOT_NUMBER", "+390299914307", raising=False)
    email = f"draft-approve-{uuid.uuid4().hex[:10]}@example.com"
    draft = _create_draft(client, email=email)
    token = draft["public_token"]
    application_id = int(draft["id"])

    _patch_required_fields(
        client,
        token,
        email=email,
        payment_method="cash",
    )
    _replace_required_people(client, token)
    _upload_required_docs(client, token)

    private_notes = "Messaggio riservato alla segreteria.\nSeconda riga."
    patch_response = client.patch(
        f"/api/affiliazione/draft/{token}", json={"notes": private_notes}
    )
    assert patch_response.status_code == 200, patch_response.text

    submit_response = client.post(f"/api/affiliazione/draft/{token}/submit")
    assert submit_response.status_code == 200, submit_response.text
    submit_payload = submit_response.json()
    assert submit_payload["status"] == "under_review"
    assert submit_payload["payment_status"] == "payment_under_review"

    _login_super_admin(client)

    blocked_approval = client.post(
        f"/api/super-admin/affiliations/{application_id}/approve",
        json={"notes": "Tentativo senza verifiche"},
    )
    assert blocked_approval.status_code == 409, blocked_approval.text

    detail_response = client.get(f"/api/super-admin/affiliations/{application_id}")
    assert detail_response.status_code == 200, detail_response.text
    detail_payload = detail_response.json()
    assert detail_payload["notes"] == private_notes

    for document in detail_payload.get("documents", []):
        review_response = client.post(
            f"/api/super-admin/affiliations/{application_id}/documents/{document['id']}/review",
            json={"status": "approved", "notes": "Documento ok"},
        )
        assert review_response.status_code == 200, review_response.text

    reviewed_list = client.get("/api/super-admin/affiliations", params={"q": email, "status": "todo"})
    assert reviewed_list.status_code == 200, reviewed_list.text
    reviewed_item = next(item for item in reviewed_list.json()["items"] if item["id"] == application_id)
    assert reviewed_item["documents_approved"] == reviewed_item["documents_required"] == len(detail_payload["required_document_types"])

    verify_payment = client.post(
        f"/api/super-admin/affiliations/{application_id}/payment/verify",
        json={"verified": True, "notes": "Pagamento manuale verificato"},
    )
    assert verify_payment.status_code == 200, verify_payment.text
    assert verify_payment.json()["payment_status"] == "verified"

    payment_route = f"/api/super-admin/affiliations/{application_id}/payment/verify"
    for _ in range(2):
        reset = client.post(payment_route, json={"verified": False})
        assert reset.status_code == 200, reset.text
        assert reset.json()["payment_status"] == "payment_under_review"
    assert db.get(AffiliationApplication, application_id).payment_verified_at is None
    transitions = db.query(AffiliationEvent).filter_by(
        application_id=application_id, event_type="payment_reviewed"
    ).order_by(AffiliationEvent.id).all()
    assert [event.payload_json["verified"] for event in transitions] == [True, False]

    assert client.post(payment_route, json={"verified": True}).status_code == 200
    clear_captured_emails()
    approve_response = client.post(
        f"/api/super-admin/affiliations/{application_id}/approve",
        json={"notes": "Approvata dopo verifiche complete"},
    )
    assert approve_response.status_code == 200, approve_response.text
    approve_payload = approve_response.json()
    assert approve_payload["status"] == "approved"
    assert approve_payload["approved_org_id"]
    assert approve_payload["org_admin_id"]
    assert approve_payload["activation_pending"] is True

    organization = (
        db.query(Organization)
        .filter(Organization.id == int(approve_payload["approved_org_id"]))
        .first()
    )
    assert organization is not None
    assert organization.is_active is False
    assert client.get(f"/api/organizations/{organization.slug}").status_code == 404
    assert db.query(EmailOutbox).filter_by(to_email=email).count() == 0
    enabled = client.post(f"/api/super-admin/affiliations/{application_id}/activate")
    assert enabled.status_code == 200, enabled.text
    public_detail = client.get(f"/api/organizations/{organization.slug}")
    assert public_detail.status_code == 200, public_detail.text
    assert public_detail.json()["description"] is None

    org_admin = (
        db.query(AdminUser)
        .filter(
            AdminUser.org_id == organization.id,
            AdminUser.role == AdminRole.ORG_ADMIN,
        )
        .first()
    )
    assert org_admin is not None
    assert org_admin.is_active is True
    assert (org_admin.email or "").lower() == email.lower()

    drain_email_outbox()
    captured = get_captured_emails()
    invite = next((message for message in captured if message["to"] == email.lower()), None)
    assert invite is not None
    assert "Comunicazioni" in (invite["html_body"] or "")
    assert "150 euro" in (invite["html_body"] or "")
    assert invite["attachments"]
    assert invite["attachments"][0]["filename"] == "guida-assonam-area-admin.pdf"
    assert invite["attachments"][0]["content_type"] == "application/pdf"
    assert invite["attachments"][0]["size"] > 1000

    reset = client.post(payment_route, json={"verified": False})
    assert reset.status_code == 200, reset.text
    assert reset.json()["activation_pending"] is True
    assert client.get(f"/api/organizations/{organization.slug}").status_code == 404
    assert client.post(f"/api/super-admin/affiliations/{application_id}/activate").status_code == 409
    db.expire_all()
    assert org_admin.is_active is False
    assert db.get(AffiliationApplication, application_id).payment_verified_at is None


def test_affiliation_draft_reports_video_ready_when_latest_job_failed_but_file_exists(
    client,
    db,
    tmp_path,
    monkeypatch,
):
    email = f"draft-video-ready-{uuid.uuid4().hex[:10]}@example.com"
    draft = _create_draft(client, email=email)
    token = draft["public_token"]
    application_id = int(draft["id"])

    video_dir = tmp_path / "welcome"
    video_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(settings, "AFFILIATION_VIDEO_OUTPUT_DIR", str(video_dir), raising=False)

    db.add(
        VideoJob(
            application_id=application_id,
            mode=AffiliationVideoMode.REVIEW.value,
            status=VideoJobStatus.FAILED.value,
            error_text="Old renderer failure",
        )
    )
    db.commit()

    expected_file = Path(settings.AFFILIATION_VIDEO_OUTPUT_DIR) / f"{application_id}.mp4"
    expected_file.write_bytes(b"fake-mp4")

    response = client.get(f"/api/affiliazione/draft/{token}")
    assert response.status_code == 200, response.text
    payload = response.json()

    assert payload["latest_video_job"]["status"] == "failed"
    assert payload["welcome_video_ready"] is True
    assert payload["welcome_video_url"] == f"/videos/welcome/{application_id}.mp4"
    assert payload["welcome_video_error"] is None


def test_affiliation_draft_reports_video_not_ready_when_file_missing(
    client,
    db,
    tmp_path,
    monkeypatch,
):
    email = f"draft-video-missing-{uuid.uuid4().hex[:10]}@example.com"
    draft = _create_draft(client, email=email)
    token = draft["public_token"]
    application_id = int(draft["id"])

    video_dir = tmp_path / "welcome-missing"
    video_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(settings, "AFFILIATION_VIDEO_OUTPUT_DIR", str(video_dir), raising=False)

    db.add(
        VideoJob(
            application_id=application_id,
            mode=AffiliationVideoMode.REVIEW.value,
            status=VideoJobStatus.DONE.value,
            output_rel_path=f"welcome/{application_id}.mp4",
        )
    )
    db.commit()

    response = client.get(f"/api/affiliazione/draft/{token}")
    assert response.status_code == 200, response.text
    payload = response.json()

    assert payload["welcome_video_ready"] is False
    assert payload["welcome_video_url"] == f"/videos/welcome/{application_id}.mp4"
    assert payload["welcome_video_error"] is None


def test_affiliation_create_reuses_recent_application_only_with_capability(client):
    email = f"draft-reuse-{uuid.uuid4().hex[:10]}@example.com"
    organization_name = f"Associazione Riuso {uuid.uuid4().hex[:8]}"

    first_response = client.post(
        "/api/affiliazione/draft",
        json={
            "applicant_email": email,
            "organization_name": organization_name,
        },
    )
    assert first_response.status_code == 200, first_response.text
    first_payload = first_response.json()

    second_response = client.post(
        "/api/affiliazione/draft",
        json={
            "applicant_email": email.upper(),
            "organization_name": f"  {organization_name}  ",
        },
        headers={"X-Affiliation-Draft-Token": first_payload["public_token"]},
    )
    assert second_response.status_code == 200, second_response.text
    second_payload = second_response.json()

    assert second_payload["id"] == first_payload["id"]
    assert second_payload["public_token"] == first_payload["public_token"]


@pytest.mark.parametrize(
    ("method", "initial_payment_status", "submitted_payment_status", "payment_label"),
    [
        ("cash", "unpaid", "payment_under_review", "Non confermato"),
        ("bank_transfer", "unpaid", "payment_under_review", "Non confermato"),
        ("stripe", "checkout_pending", "checkout_pending", "Non confermato"),
        ("stripe", "paid", "paid", "Confermato"),
    ],
)
def test_affiliation_submit_notifies_super_admin_once_on_retry(
    client,
    db,
    drain_email_outbox,
    monkeypatch,
    method,
    initial_payment_status,
    submitted_payment_status,
    payment_label,
):
    recipient = "segreteria@example.com"
    monkeypatch.setattr(settings, "SUPER_ADMIN_EMAIL", recipient)
    monkeypatch.setattr(settings, "EMAIL_MODE", "test")
    if method == "stripe":
        monkeypatch.setattr(settings, "STRIPE_SECRET_KEY", "sk_test_affiliation")
        monkeypatch.setattr(settings, "STRIPE_WEBHOOK_SECRET", "whsec_test_affiliation")
        monkeypatch.setattr(settings, "STRIPE_PRICE_ID", "price_test_affiliation")
        monkeypatch.setattr(settings, "STRIPE_PUBLISHABLE_KEY", "pk_test_affiliation")

    email = f"draft-submit-idempotent-{uuid.uuid4().hex[:10]}@example.com"
    draft = _create_draft(client, email=email)
    token = draft["public_token"]
    application_id = int(draft["id"])

    _patch_required_fields(
        client,
        token,
        email=email,
        payment_method=method,
    )
    _replace_required_people(client, token)
    _upload_required_docs(client, token)

    application = db.get(AffiliationApplication, application_id)
    application.payment_status = initial_payment_status
    db.commit()
    assert db.query(EmailOutbox).count() == 0

    first_submit = client.post(f"/api/affiliazione/draft/{token}/submit")
    assert first_submit.status_code == 200, first_submit.text
    assert first_submit.json()["payment_status"] == submitted_payment_status

    second_submit = client.post(f"/api/affiliazione/draft/{token}/submit")
    assert second_submit.status_code == 200, second_submit.text
    second_payload = second_submit.json()

    assert second_payload["application"]["id"] == application_id
    assert second_payload["status"] == "under_review"

    notification = db.query(EmailOutbox).one()
    assert notification.email_type == "affiliation_application_submitted"
    assert notification.payload_json["meta"] == {"application_id": application_id}
    drain_email_outbox()
    (message,) = get_captured_emails()
    assert message["to"] == recipient
    assert f"AFF-{application_id:06d}" in message["subject"]
    assert f"Pagamento: {payment_label}" in message["text_body"]
    assert f"/super-admin/affiliazioni?applicationId={application_id}" in message["html_body"]
    assert token not in message["text_body"]

    video_jobs = (
        db.query(VideoJob)
        .filter(VideoJob.application_id == application_id)
        .order_by(VideoJob.id.asc())
        .all()
    )
    assert len(video_jobs) == 1


def test_affiliation_resubmission_after_requested_changes_notifies_again(client, db):
    email = f"draft-resubmitted-{uuid.uuid4().hex[:10]}@example.com"
    draft = _create_draft(client, email=email)
    token = draft["public_token"]
    application_id = draft["id"]
    _patch_required_fields(client, token, email=email, payment_method="cash")
    _replace_required_people(client, token)
    _upload_required_docs(client, token)

    submit_url = f"/api/affiliazione/draft/{token}/submit"
    response = client.post(submit_url)
    assert response.status_code == 200, response.text

    _login_super_admin(client)
    changes = client.post(
        f"/api/super-admin/affiliations/{application_id}/request-changes",
        json={"notes": "Aggiungere un chiarimento alla pratica."},
    )
    assert changes.status_code == 200, changes.text
    response = client.post(submit_url)
    assert response.status_code == 200, response.text

    notifications = db.query(EmailOutbox).all()
    assert len(notifications) == 2
    assert {item.email_type for item in notifications} == {"affiliation_application_submitted"}
    assert len({item.dedupe_key for item in notifications}) == 2


@pytest.mark.parametrize("method", ["bank_transfer", "stripe"])
def test_approved_unpaid_affiliation_requires_explicit_activation(
    client, db, monkeypatch, drain_email_outbox, method
):
    iban = "IT66J0760103200001045227442"
    monkeypatch.setattr(settings, "AFFILIATION_BANK_IBAN", iban)
    monkeypatch.setattr(settings, "EMAIL_MODE", "test")
    if method == "stripe":
        monkeypatch.setattr(settings, "STRIPE_SECRET_KEY", "sk_test_affiliation")
        monkeypatch.setattr(settings, "STRIPE_WEBHOOK_SECRET", "whsec_test_affiliation")
        monkeypatch.setattr(settings, "STRIPE_PRICE_ID", "price_test_affiliation")
        monkeypatch.setattr(settings, "STRIPE_PUBLISHABLE_KEY", "pk_test_affiliation")
        monkeypatch.setattr(
            "app.routes.affiliation._create_stripe_checkout_session",
            lambda **kwargs: {"id": "cs_staged", "url": "https://checkout.stripe.com/test"},
        )
    email = f"deferred-affiliation-{uuid.uuid4().hex[:8]}@example.com"
    draft = _create_draft(client, email=email)
    token = draft["public_token"]
    application_id = draft["id"]
    assert draft["payment_config"]["bank_iban"] == iban
    _patch_required_fields(client, token, email=email, payment_method=method)
    _replace_required_people(client, token)
    _upload_required_docs(client, token)
    submit = client.post(f"/api/affiliazione/draft/{token}/submit")
    assert submit.status_code == 200, submit.text

    _login_super_admin(client)
    admin_route = f"/api/super-admin/affiliations/{application_id}"
    detail = client.get(admin_route).json()
    for document in detail["documents"]:
        reviewed = client.post(
            f"{admin_route}/documents/{document['id']}/review", json={"status": "approved"}
        )
        assert reviewed.status_code == 200, reviewed.text

    approval = client.post(f"{admin_route}/approve", json={"notes": "Documenti verificati"})
    assert approval.status_code == 200, approval.text
    approved = approval.json()
    assert approved["status"] == "approved"
    assert approved["activation_pending"] is True
    assert client.post(f"{admin_route}/approve", json={}).json()["activation_pending"] is True
    org_id = approved["approved_org_id"]
    admin_id = approved["org_admin_id"]
    org_url = f"/api/organizations/{approved['organization_slug']}"
    assert client.get(org_url).status_code == 404
    assert db.get(Organization, org_id).is_active is False
    assert db.get(AdminUser, admin_id).is_active is False

    assert client.post(f"{admin_route}/activate").status_code == 409
    assert client.post(f"{admin_route}/reject", json={"notes": "Riprova"}).status_code == 409
    assert client.patch(f"/api/super-admin/organizations/{org_id}", json={"is_active": True}).status_code == 409
    assert client.patch(f"/api/super-admin/org-admins/{admin_id}", json={"is_active": True}).status_code == 409
    assert client.post(
        "/api/super-admin/org-admins",
        json={"org_id": org_id, "email": "altro-referente@example.com"},
    ).status_code == 409
    drain_email_outbox()
    assert all(message["to"] != email for message in get_captured_emails())
    assert client.post("/api/org-admin/auth/magic-link", data={"email": email}).status_code == 200
    assert db.query(EmailOutbox).filter_by(email_type="org_admin_magic_link", to_email=email).count() == 0

    if method == "bank_transfer":
        verified = client.post(f"{admin_route}/payment/verify", json={"verified": True})
        assert verified.status_code == 200, verified.text
        expected_status = "verified"
    else:
        checkout = client.post(f"/api/affiliazione/draft/{token}/stripe/checkout")
        assert checkout.status_code == 200, checkout.text
        expected_amount = draft["payment_amount_cents"]
        for payment_status, amount in (("unpaid", expected_amount), ("paid", 1), ("paid", expected_amount)):
            timestamp = str(int(time.time()))
            body = json.dumps({
                "id": f"stripe-event-{payment_status}-{amount}",
                "type": "checkout.session.completed",
                "data": {"object": {
                    "id": "cs_staged",
                    "payment_status": payment_status,
                    "amount_total": amount,
                    "currency": "eur",
                }},
            }).encode()
            signature = hmac.new(
                settings.STRIPE_WEBHOOK_SECRET.encode(), timestamp.encode() + b"." + body, hashlib.sha256
            ).hexdigest()
            event = client.post(
                "/api/affiliazione/stripe/webhook",
                content=body,
                headers={"Stripe-Signature": f"t={timestamp},v1={signature}"},
            )
            assert event.status_code == 200, event.text
            if payment_status == "unpaid" or amount != expected_amount:
                assert client.post(f"{admin_route}/activate").status_code == 409
        expected_status = "paid"
    after_payment = client.get(admin_route).json()
    assert after_payment["activation_pending"] is True
    assert after_payment["payment_status"] == expected_status
    assert client.get(org_url).status_code == 404

    for _ in range(2):
        activated = client.post(f"{admin_route}/activate")
        assert activated.status_code == 200, activated.text
        assert activated.json()["activation_pending"] is False
    assert client.get(org_url).status_code == 200
    db.expire_all()
    assert db.get(AdminUser, admin_id).is_active is True
    assert db.query(EmailOutbox).filter_by(email_type="affiliation_approved_org_admin_invite").count() == 1
    drain_email_outbox()
    [activation_email] = [
        message for message in get_captured_emails()
        if message["to"] == email and "attivato" in message["subject"]
    ]
    assert "/auth/verify" in activation_email["text_body"]
