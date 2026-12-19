from uuid import uuid4

from app.db import SessionLocal
from app.models import Member
from app.models_modulistica import Publication
from app.security import get_password_hash
from app.services.modulistica import jobs
from tests.test_modulistica import API, ORG_ADMIN_SESSION_COOKIE, generate, model, payload, setup

MINE = "/api/member/publications"


def login(client, key):
    email = uuid4().hex + "@example.org"
    with SessionLocal() as db:
        m = db.get(Member, key)
        email = m.email or email
        m.email = email
        m.password_hash = get_password_hash("TestPass123!")
        db.commit()
    client.cookies.clear()
    assert client.post("/api/auth/login", data={"email": email, "password": "TestPass123!"}).is_success


def test_individual_delivery(client, setup):
    ids, cookies, _ = setup
    doc = generate(client, payload(model(client), ids[:1]))["documents"][0]
    url = API + f"/documents/{doc}/publication"
    assert client.get(url).json() is None
    login(client, ids[0])
    assert client.get(MINE).json()["total"] == 0
    client.cookies.set(ORG_ADMIN_SESSION_COOKIE, cookies[0])
    pub = client.post(url, json={"action": "publish", "required": True}).json()
    key = pub["id"]
    for action in ("notify", "email"):
        assert client.post(url, json=dict(action=action, publication_id=key)).is_success
    assert client.get(MINE + "?pending=true").json()["total"] == 1
    assert client.get(MINE,params={"q":"ISCRIZIONE","category":"Attestazioni e certificati"}).json()["total"] == 1
    assert client.get(MINE,params={"category":"Ricevute"}).json()["total"] == 0
    route = MINE + f"/{key}/"
    assert client.post(route + "confirm").status_code == 409
    pdf = client.post(route + "download")
    assert pdf.content.startswith(b"%PDF") and "no-store" in pdf.headers["cache-control"]
    state = client.get(url).json()
    assert state["downloaded_at"] and not state["viewed_at"] and not state["confirmed_at"]
    assert client.post(route + "preview").content == pdf.content
    stamp = client.post(route + "confirm").json()["confirmed_at"]
    assert stamp and client.post(route + "confirm").json()["confirmed_at"] == stamp
    with SessionLocal() as db:
        row = db.get(Publication, key)
        assert row.confirmed_by and row.version_id and len(row.digest) == 64
    for other in (ids[1], ids[3]):
        login(client, other)
        assert not client.get(MINE).json()["total"]
        for action in ("preview", "download", "confirm"):
            assert client.post(route + action).status_code == 404
    client.cookies.set(ORG_ADMIN_SESSION_COOKIE, cookies[1])
    assert client.get(url).status_code == 404
    client.cookies.clear()
    client.cookies.set(ORG_ADMIN_SESSION_COOKIE, cookies[0])
    assert client.post(url, json=dict(action="revoke", publication_id=key)).json()["revoked_at"]
    login(client, ids[0])
    assert client.post(route + "download").status_code == 404
    assert client.get(MINE).json()["total"] == 0
    client.cookies.set(ORG_ADMIN_SESSION_COOKIE, cookies[0])
    again = client.post(url, json=dict(action="publish", required=True, publication_id=key)).json()
    assert again["id"] != key and not again["confirmed_at"]
    assert client.post(route + "preview").status_code == 404
    assert client.put(API + f"/documents/{doc}/archive", json={"enabled": True}).is_success
    assert client.get(MINE).json()["total"] == 0
    assert client.delete(API + f"/documents/{doc}").status_code == 409


def test_mass_delivery(client, setup):
    ids, cookies, _ = setup
    job = generate(client, payload(model(client), ids[:2]))
    assert jobs.run_batch()
    url = API + f"/jobs/{job['id']}"
    preview = client.get(url + "/recipients").json()
    assert preview["eligible"] == 2
    assert client.post(url + "/publish", json={"token": "stale"}).status_code == 409
    body = {"token": preview["token"], "required": True}
    assert client.post(url + "/publish", json=body).is_success
    assert client.post(url + "/publish", json=body).status_code == 409
    assert jobs.run_batch()
    result = client.get(url + "/recipients").json()
    assert result["batch"] == dict(done=True, succeeded=2, skipped=0)
    assert result["required"] == 2 and result["confirmed"] == 0
    login(client, ids[0])
    mine = client.get(MINE).json()
    assert mine["total"] == 1
    route = MINE + f"/{mine['items'][0]['id']}/"
    assert client.post(route + "preview").is_success
    assert client.post(route + "confirm").is_success
    client.cookies.set(ORG_ADMIN_SESSION_COOKIE, cookies[0])
    updated = client.get(url + "/recipients").json()
    assert updated["confirmed"] == 1 and updated["required"] == 2
    pending = [row for row in updated["items"] if not row["publication"]["confirmed_at"]]
    assert [row["member_id"] for row in pending] == ids[1:2]
    reminder = API + f"/documents/{pending[0]['document_id']}/publication"
    action = dict(action="notify", publication_id=pending[0]["publication"]["id"])
    assert client.post(reminder, json=action).is_success
    assert client.post(reminder, json=action).status_code == 409
    group = payload(model(client, "Foglio presenze assemblea"), ids[:1])
    group["values"] = {"campo.data_assemblea": "2026-12-21", "campo.sede": "Roma"}
    doc = generate(client, group)["documents"][0]
    assert client.post(API + f"/documents/{doc}/publication", json={"action": "publish"}).status_code == 404


def test_new_revision_requires_its_own_confirmation(client, setup):
    ids, cookies, _ = setup
    spec = model(client)["spec"] | {"name": "Attestato per il corso"}
    template = client.post(API + "/templates", json=spec).json()
    url = API + f"/templates/{template['id']}"
    assert client.put(url + "/availability", json={"enabled": True}).is_success
    login(client, ids[0])
    client.cookies.set(ORG_ADMIN_SESSION_COOKIE, cookies[0])
    deliveries = []
    for revision in (1, 2):
        if revision == 2:
            spec["footer"] = "Seconda edizione"
            assert client.put(url, json=dict(revision=1, spec=spec)).is_success
        job = generate(client, payload(template | {"revision": revision}, ids[:1]))
        endpoint = API + f"/documents/{job['documents'][0]}/publication"
        publication = client.post(endpoint, json=dict(action="publish", required=True)).json()
        deliveries.append(publication["id"])
        route = MINE + f"/{publication['id']}/"
        assert client.post(route + "confirm").status_code == 409
        if revision == 1:
            assert client.post(route + "preview").is_success
            assert client.post(route + "confirm").is_success
    assert [p["id"] for p in client.get(MINE + "?pending=true").json()["items"]] == deliveries[1:]
    with SessionLocal() as db:
        first, second = [db.get(Publication, key) for key in deliveries]
        assert first.version_id != second.version_id and first.digest != second.digest
