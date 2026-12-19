from datetime import date
from io import BytesIO
from uuid import uuid4
from zipfile import ZipFile

import pytest
from PIL import Image
from pypdf import PdfReader
from starlette.requests import Request

from app.config import settings
from app.db import SessionLocal
from app.models import (
    AccountingAllocation,
    AccountingReceipt,
    AdminRole,
    AdminUser,
    Member,
    MembershipPayment,
    Organization,
)
from app.models_modulistica import Document
from app.services.modulistica import jobs, storage
from app.services.modulistica.catalog_v1 import catalogue
from app.services.modulistica.render import logo_bytes, render
from app.services.modulistica.schemas import Spec
from app.services.modulistica.variables import synthetic
from app.services.org_admin_sessions import (
    ORG_ADMIN_SESSION_COOKIE,
    create_org_admin_persistent_session,
)
from app.services.super_admin_auth import (
    SUPER_ADMIN_SESSION_COOKIE,
    create_super_admin_session,
)
from app.time_utils import utcnow_naive

API = "/api/org-admin/modulistica"
SUPER = "/api/super-admin/modulistica"


@pytest.fixture
def setup(client, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    old = client.cookies
    client.cookies = {}
    with SessionLocal() as db:
        cookies = []
        ids = []
        for i in range(2):
            org = Organization(name="Circolo " + str(i), slug=uuid4().hex)
            db.add(org)
            db.flush()
            admin = AdminUser(org_id=org.id, email=uuid4().hex + "@example.org")
            db.add(admin)
            db.flush()
            cookies.append(
                create_org_admin_persistent_session(db, admin, mfa_verified=True)[1]
            )
            for j in range(3):
                m = Member(
                    org_id=org.id,
                    first_name="Giulia",
                    last_name=f"Esempio{j}",
                    joined_at=utcnow_naive(),
                    card_no=123 + j if j != 2 else None,
                    card_year=2026,
                    membership_type="annual",
                    status="active",
                )
                db.add(m)
                db.flush()
                ids.append(m.id)
        root = AdminUser(role=AdminRole.SUPER_ADMIN, email=uuid4().hex + "@example.org")
        db.add(root)
        db.flush()
        token = create_super_admin_session(
            db, root, Request({"type": "http", "headers": []}), mfa_verified=True
        )[1]
        db.commit()
    client.cookies.set(ORG_ADMIN_SESSION_COOKIE, cookies[0])
    yield ids, cookies, token
    client.cookies = old


def model(client, name="Attestazione di iscrizione"):
    return next(
        t
        for t in client.get(API + "/templates").json()
        if t["spec"]["name"] == name and t["global_model"]
    )


def payload(t, ids):
    return {
        "template_id": t["id"],
        "revision": t["revision"],
        "member_ids": ids,
        "values": {},
    }


def generate(client, body):
    response = client.post(API + "/jobs", json={**body, "request_key": uuid4().hex})
    assert response.status_code == 200, response.text
    return response.json()


def test_individual_history_drafts_and_scope(client, setup):
    ids, cookies, token = setup
    t = model(client)
    local = client.post(API + f"/templates/{t['id']}/copy").json()["id"]
    body = payload(dict(t, id=local), ids[:1])
    draft = client.post(API + "/drafts", json=body).json()["id"]
    assert client.get(API + f"/drafts/{draft}").json()["member_ids"] == ids[:1]
    preview = client.post(API + "/preview", json=body)
    assert "Giulia" in PdfReader(BytesIO(preview.content)).pages[0].extract_text()
    job = generate(client, dict(body, draft_id=draft))
    key = job["documents"][0]
    url = API + f"/documents/{key}"
    pdf = client.get(url + "/pdf")
    assert "no-store" in pdf.headers["cache-control"]
    assert client.get(API + f"/drafts/{draft}").status_code == 404
    with SessionLocal() as db:
        db.get(Member, ids[0]).first_name = "Cambiato"
        d = db.get(Document, key)
        assert "Giulia" in d.snapshot["values"]["socio.nome_completo"]
        assert "socio.email" not in d.snapshot["values"]
        rel = storage.relative(d.org_id, d.storage_key)
        db.commit()
    assert client.get("/uploads/" + rel).status_code == 404
    spec = t["spec"] | {"name": "Nuova versione"}
    link = API + f"/templates/{local}"
    change = {"revision": 1, "spec": spec}
    assert client.put(link, json=change).json()["revision"] == 2
    assert client.put(link, json=change).status_code == 409
    assert client.post(link + "/restore/1?expected=2").json()["revision"] == 3
    assert len(client.get(link + "/versions").json()) == 3
    assert client.get(url + "/pdf").content == pdf.content
    assert (
        client.get(
            API + f"/documents?member_id={ids[0]}&status=final&q=Cambiato"
        ).json()["items"][0]["revision"]
        == 1
    )
    assert client.post(url + "/copy").is_success
    assert client.get(API + "/documents?status=draft").json()["total"] == 1
    client.cookies.clear()
    client.cookies.set(SUPER_ADMIN_SESSION_COOKIE, token)
    assert client.get(url + "/pdf").status_code == 401
    client.cookies.set(ORG_ADMIN_SESSION_COOKIE, cookies[1])
    for route in (url + "/pdf", link + "/versions", API + f"/jobs/{job['id']}"):
        assert client.get(route).status_code == 404
    assert (
        client.post(API + "/bundle", json={"ids": [key], "format": "zip"}).status_code
        == 404
    )
    assert client.post(API + "/preview", json=payload(t, ids[:1])).status_code == 404
    client.cookies.set(ORG_ADMIN_SESSION_COOKIE, cookies[0])
    assert client.delete(url).status_code == 409
    assert client.put(url + "/archive", json={"enabled": True}).is_success
    assert client.delete(url).is_success
    assert client.get(url + "/pdf").status_code == 404


def test_catalog_authorization_and_validation(client, setup):
    _, _, token = setup
    t = model(client)
    assert (
        client.put(
            API + f"/templates/{t['id']}", json={"revision": 1, "spec": t["spec"]}
        ).status_code
        == 404
    )
    assert client.get(SUPER + "/templates").status_code == 401
    client.cookies.set(SUPER_ADMIN_SESSION_COOKIE, token)
    from app.models_modulistica import Template, Version
    from app.services.modulistica.templates import catalog
    receipt = model(client, "Ricevuta di pagamento")
    assert receipt["payment_receipt"]
    # The catalogue is shared by all test tenants. Roll back the temporary revision.
    with SessionLocal() as db:
        template = db.get(Template, receipt["id"])
        template.revision += 1
        db.add(Version(template_id=template.id, revision=template.revision,
                       spec=receipt["spec"] | {"name": "Ricevuta associativa"}))
        db.flush()
        current = next(t for t in catalog(db, None) if t["payment_receipt"])
        assert current["spec"].name == "Ricevuta associativa"
    spec = t["spec"] | {"name": "Modello globale di prova"}
    key = client.post(SUPER + "/templates", json=spec).json()["id"]
    link = f"/templates/{key}"
    assert client.get(API + link + "/versions").status_code == 404
    assert client.put(SUPER + link + "/availability", json={"enabled": True}).is_success
    assert client.put(API + link + "/favorite", json={"enabled": True}).is_success
    assert client.get(API + link + "/versions").json()[0]["favorite"]
    assert client.put(
        SUPER + link + "/availability", json={"enabled": False}
    ).is_success
    assert client.get(API + link + "/versions").status_code == 404
    for bad in (
        "{{socio.password_hash}}",
        "{{7*7}}",
        "<script>1</script>",
        '<img src="https://example.org">',
    ):
        response = client.post(API + "/templates", json=spec | {"header": bad})
        assert response.status_code == 422 and bad not in response.text
    assert client.post(API + "/templates", json=spec | {"org_id": 1}).status_code == 422


def test_bulk_partial_and_collective(client, setup):
    ids, _, _ = setup
    assert (
        client.get(
            API + "/members?q=Giulia&status=active&card=annual&year=2026&limit=2"
        ).json()["total"]
        == 3
    )
    t = model(client)
    assert client.post(API + "/preview", json=payload(t, [ids[2]])).status_code == 422
    body = payload(t, ids[:3]) | {"request_key": uuid4().hex}
    job = client.post(API + "/jobs", json=body).json()
    assert job["state"] == "queued" and jobs.run_batch()
    url = API + f"/jobs/{job['id']}"
    job = client.get(url).json()
    assert job["state"] == "partial" and job["succeeded"] == 2
    assert len(job["errors"]) == 1
    assert client.post(API + "/jobs", json=body).json() == job
    assert (
        client.post(API + "/jobs", json=body | {"member_ids": ids[:2]}).status_code
        == 409
    )
    with SessionLocal() as db:
        db.get(Member, ids[2]).card_no = 888
        db.commit()
    assert client.post(url + "/retry").is_success and jobs.run_batch()
    done = client.get(url).json()
    assert done["state"] == "done" and len(done["documents"]) == 3
    for fmt in ("zip", "pdf"):
        result = client.post(
            API + "/bundle", json={"ids": done["documents"], "format": fmt}
        )
        if fmt == "zip":
            with ZipFile(BytesIO(result.content)) as z:
                assert z.testzip() is None and len(z.namelist()) == 3
        else:
            assert len(PdfReader(BytesIO(result.content)).pages) == 3
    group = payload(model(client, "Foglio presenze assemblea"), ids[:3])
    group["values"] = {"campo.data_assemblea": "2026-12-21", "campo.sede": "Roma"}
    collective = generate(client, group)
    assert jobs.run_batch()
    key = client.get(API + f"/jobs/{collective['id']}").json()["documents"][0]
    text = (
        PdfReader(BytesIO(client.get(API + f"/documents/{key}/pdf").content))
        .pages[0]
        .extract_text()
    )
    assert "Esempio2" in text and "21/12/2026" in text


def test_accounting(client, setup):
    ids, _, _ = setup
    with SessionLocal() as db:
        org = db.get(Member, ids[0]).org_id
        receipt = AccountingReceipt(
            org_id=org,
            amount_cents=5000,
            method="cash",
            paid_on=date(2026, 1, 2),
            reference="INC-33",
            description="Quota",
            source="manual",
        )
        db.add(receipt)
        db.flush()
        a = AccountingAllocation(
            org_id=org,
            receipt_id=receipt.id,
            kind="annual",
            member_id=ids[0],
            amount_cents=2550,
            expected_cents=4000,
            target_key="annual:1",
            membership_year=2026,
            member_name="Giulia Esempio",
        )
        db.add(a)
        db.commit()
        key = a.id
    body = payload(model(client, "Ricevuta di pagamento"), ids[:1]) | {
        "allocation_id": key
    }
    data = client.post(API + "/preview", json=body)
    text = PdfReader(BytesIO(data.content)).pages[0].extract_text()
    assert "25,50 €" in text and "INC-33" in text
    assert client.post(API + "/preview", json=body | {"receipt_version": 2}).status_code == 404
    generated = generate(client, body | {"receipt_version": 1})
    assert client.get(API + f"/documents?allocation_id={key}").json()["items"][0]["id"] == generated["documents"][0]
    with SessionLocal() as db:
        from app.services.member_accounting import detail
        link = db.get(AccountingAllocation, key)
        assert detail(db, receipt=link.receipt)["allocations"][0]["documents"] == 1
        assert db.query(AccountingReceipt).filter_by(org_id=org).count() == 1
        # A second recipient shares this receipt. A later receipt settles the first member.
        later = AccountingReceipt(org_id=org, amount_cents=1450, method="cash",
                                  paid_on=date(2026, 2, 1), reference="SALDO", source="manual")
        db.add(later)
        db.flush()
        db.add_all([
            AccountingAllocation(org_id=org, receipt_id=receipt_id, kind="annual",
                                 member_id=ids[index], amount_cents=amount, expected_cents=4000,
                                 target_key=f"annual:{index+1}", membership_year=2026, member_name="Esempio")
            for receipt_id, index, amount in [(link.receipt_id, 1, 2450), (later.id, 0, 1450)]
        ])
        db.commit()
    options = client.get(API + f"/members/{ids[0]}/payments?allocation_id={key}").json()
    assert len(options) == 1 and options[0]["amount"] == 2550
    original = client.post(API + "/preview", json=body)
    original_text = PdfReader(BytesIO(original.content)).pages[0].extract_text()
    assert "25,50 €" in original_text and "INC-33" in original_text and "SALDO" not in original_text
    assert (
        client.post(API + "/preview", json=body | {"member_ids": [ids[1]]}).status_code
        == 404
    )
    with SessionLocal() as db:
        payment = MembershipPayment(
            org_id=org,
            socio_id=ids[0],
            membership_year=2026,
            amount=25.50,
            status="completed",
            source="sumup",
            confirmed_at=utcnow_naive(),
            payment_reason="Quota",
        )
        db.add(payment)
        db.flush()
        link = db.get(AccountingAllocation, key)
        link.payment_id = payment.id
        link.reversed_at = utcnow_naive()
        db.query(AccountingReceipt).filter_by(org_id=org, reference="SALDO").update({"voided": True})
        db.commit()
    assert client.post(API + "/preview", json=body).status_code == 404
    del body["allocation_id"]
    assert client.post(API + "/preview", json=body).status_code == 422


def test_bulk_draft_recovery_and_historical_category(client, setup):
    ids, _, _ = setup
    spec = model(client)["spec"] | {"category": "Categoria iniziale"}
    key = client.post(API + "/templates", json=spec).json()["id"]
    selection = payload({"id": key, "revision": 1}, ids[:2])
    draft = client.post(API + "/drafts", json=selection).json()["id"]
    selection.update(member_ids=ids[:3], title="Lotto aggiornato")
    result = generate(client, selection | {"draft_id": draft})
    assert jobs.run_batch()
    assert client.get(API + f"/jobs/{result['id']}").json()["state"] == "partial"
    archived = client.get(API + "/documents?status=archived").json()["items"]
    assert [(d["id"], d["status"]) for d in archived] == [(draft, "draft")]
    assert client.put(
        API + f"/documents/{draft}/archive", json={"enabled": False}
    ).is_success
    restored = client.get(API + f"/drafts/{draft}").json()
    assert restored["member_ids"] == ids[:3] and restored["title"] == selection["title"]
    assert client.put(
        API + f"/templates/{key}",
        json={"revision": 1, "spec": spec | {"category": "Categoria nuova"}},
    ).is_success
    page = client.get(
        API + "/documents", params={"status": "final", "category": "Categoria iniziale"}
    ).json()
    assert page["total"] == 2 and page["categories"] == ["Categoria iniziale"]


def test_transaction_cleanup_and_org_document(client, setup, tmp_path):
    with (
        SessionLocal() as db,
        pytest.raises(RuntimeError),
        jobs.commit_files(db) as created,
    ):
        storage.save(1, b"temporary", created)
        raise RuntimeError("rollback")
    assert not list(tmp_path.rglob("*.pdf"))
    t = model(client, "Carta intestata dell’associazione")
    body = payload(t, [])
    body["values"] = {
        "campo.destinatario": "Ufficio",
        "documento.oggetto": "Riunione",
        "campo.testo": "Testo personalizzato & conferma",
    }
    job = generate(client, body)
    assert job["state"] == "done" and len(job["documents"]) == 1
    assert (
        client.post(
            API + "/preview", json=body | {"member_ids": [setup[0][0]]}
        ).status_code
        == 422
    )


def test_formatting_break_and_optional_table():
    spec = Spec(
        name="Riepilogo",
        category="Ufficio",
        subject="org",
        blocks=[
            {"kind": "break"},
            {"kind": "title", "text": "Primo"},
            {"kind": "paragraph", "text": "Nascosto", "condition": "documento.oggetto"},
            {"kind": "break"},
            {"kind": "break"},
            {"kind": "table", "text": "Voce|Importo\nQuota|25 €"},
            {"kind": "break"},
        ],
    )
    data = synthetic(spec)
    data["values"]["documento.oggetto"] = ""
    reader = PdfReader(BytesIO(render(spec, data)))
    assert len(reader.pages) == 2 and "Nascosto" not in reader.pages[0].extract_text()
    assert "25 €" in reader.pages[1].extract_text()


def test_all_facsimiles_and_long_pages(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    for size in ((24, 18), (1600, 300)):
        Image.new("RGB", size, "navy").save(tmp_path / "logo.png")
        logo = logo_bytes("logo.png")
        assert logo
    assert logo_bytes("../logo.png") is None
    specs = list(catalogue())
    assert len(specs) == 24
    for raw in specs:
        spec = Spec(**raw)
        data = synthetic(spec)
        if spec.subject == "group":
            data["rows"] *= 150
        if spec.name.startswith("Carta"):
            data["values"]["campo.testo"] = "Attività e disponibilità. " * 450
        pdf = PdfReader(BytesIO(render(spec, data, logo)))
        assert all(
            page.extract_text().strip() and int(page.mediabox.width) == 595
            for page in pdf.pages
        )
        if data["rows"]:
            assert len(pdf.pages) > 5 and all(
                "Nome e cognome" in p.extract_text() for p in pdf.pages
            )
