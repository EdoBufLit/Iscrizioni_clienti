from app.time_utils import utcnow_naive
from datetime import datetime
from urllib.parse import urlparse
from uuid import uuid4
from xml.etree import ElementTree

import pytest
from app.db import SessionLocal
from app.models import Organization
from app.routes import public


def test_directory_deep_link_serves_spa_without_redirect_loop(client, monkeypatch):
    monkeypatch.setattr(public, "_load_spa_index_html", lambda: '<html><div id="root">directory shell</div></html>')
    response = client.get('/associazioni?q=Rossi', follow_redirects=False)
    assert response.status_code == 200 and 'directory shell' in response.text
    assert response.headers['cache-control'] == 'no-cache'
    assert 'location' not in response.headers


@pytest.mark.parametrize('active,deleted', [(True, False), (False, False), (True, True)])
def test_organization_deep_link_serves_spa_only_for_public_clubs(client, monkeypatch, active, deleted):
    monkeypatch.setattr(public, "_load_spa_index_html", lambda: '<html><div id="root">club shell</div></html>')
    slug = 'deep-link-'+uuid4().hex
    with SessionLocal() as db:
        db.add(Organization(name='Synthetic deep link', slug=slug, is_active=active,
                            deleted_at=utcnow_naive() if deleted else None))
        db.commit()
    response = client.get('/associazioni/'+slug, follow_redirects=False)
    if active and not deleted:
        assert response.status_code == 200 and 'club shell' in response.text
        assert 'location' not in response.headers
    else:
        assert response.status_code == 307 and response.headers['location'] == '/associazioni'


@pytest.mark.parametrize("affiliation_enabled", [False, True])
def test_sitemap_lists_affiliation_only_when_available(client, monkeypatch, affiliation_enabled):
    monkeypatch.setattr(public.settings, "AFFILIAZIONE_ENABLED", affiliation_enabled)

    response = client.get("/sitemap.xml")

    assert response.status_code == 200
    nodes = ElementTree.fromstring(response.content).findall(".//{*}loc")
    paths = {urlparse(node.text).path for node in nodes}
    assert "/associazioni" in paths
    assert ("/affiliazione" in paths) is affiliation_enabled
    assert "/servizi" not in paths
