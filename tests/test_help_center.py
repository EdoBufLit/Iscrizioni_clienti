from app.db import SessionLocal
from app.models import Member
from app.models_help import HelpArticle, HelpCategory
from app.routes.help_center import TARGETS
from app.services.help_seed_v1 import SECTIONS, seed
from app.services.super_admin_auth import SUPER_ADMIN_SESSION_COOKIE
from tests.test_modulistica import ORG_ADMIN_SESSION_COOKIE, setup


def test_help_roles_seed_and_features(client, setup):
    ids, cookies, token = setup
    org = "/api/org-admin/help"
    root = "/api/super-admin/help"
    assert client.get(root).status_code in (401, 403)
    assert client.get(org + "?article=campagna").status_code == 404
    assert client.get(org + "?article=contabile").status_code == 404
    assert client.get(org + "?article=disdetta").status_code == 404
    with SessionLocal() as db:
        organization = db.get(Member, ids[0]).organization
        organization.communications_enabled = True
        organization.accounting_enabled = True
        db.commit()
    assert client.get(org).json()["total"] == 50
    for slug in ("campagna", "disdetta", "contabile"):
        assert client.get(org + "?article=" + slug).json()["items"][0]["id"] == slug
    assert client.get(org + "?q=GENERO+ricevuta").json()["items"][0]["id"] == "ricevuta"
    assert client.get(org + "?article=visione").json()["related"]
    client.cookies.clear()
    client.cookies.set(SUPER_ADMIN_SESSION_COOKIE, token)
    assert client.get(org).status_code in (401, 403)
    page = client.get(root).json()
    assert page["total"] == 50 and len(page["items"]) == 10
    assert len(page["categories"]) == 13
    assert all(target in TARGETS for _, _, items in SECTIONS for _, target, *_ in items)
    assert len(client.get(root + "?offset=40").json()["items"]) == 10
    article = client.get(root + "?article=ricevuta").json()["items"][0]
    article.pop("id")
    article.update(title="Contenuto aggiornato", published=False, featured=False)
    assert client.put(root + "/articles/ricevuta", json=article).is_success
    assert client.put(root + "/articles/new", json=article | {"target": "https://example.org"}).status_code == 422
    category = dict(title="Eventi speciali", position=2, published=False)
    cat = client.put(root + "/categories/new", json=category).json()
    article.update(category_id=cat["id"], published=True)
    new = client.put(root + "/articles/new", json=article).json()
    with SessionLocal() as db:
        seed(db.connection(), HelpCategory.__table__, HelpArticle.__table__)
        db.commit()
        assert db.get(HelpArticle, "ricevuta").title == "Contenuto aggiornato"
        assert db.query(HelpArticle).count() == 51
    client.cookies.clear()
    client.cookies.set(ORG_ADMIN_SESSION_COOKIE, cookies[0])
    for slug in ("ricevuta", new["id"]):
        assert client.get(org + "?article=" + slug).status_code == 404
    assert client.put(root + "/articles/new", json=article).status_code in (401, 403)
