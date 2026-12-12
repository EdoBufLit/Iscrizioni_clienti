import pytest
from io import BytesIO
from PIL import Image

from app.config import settings


EDITION_URL = "/api/public/annual-edition"
ARTWORK_URL = f"{EDITION_URL}/artwork"
ARTWORK_FILENAMES = (
    "artwork.webp",
    "login.webp",
    "login-mobile.webp",
    "banner.webp",
    "pattern.webp",
)


@pytest.fixture
def annual_artwork_dir(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "APP_DATA_DIR", str(tmp_path))
    directory = tmp_path / "annual-artwork" / "2027"
    directory.mkdir(parents=True)
    image = Image.new("RGB", (2, 2), "#162c40")
    for filename in ARTWORK_FILENAMES:
        image.save(directory / filename)
    return directory


def test_annual_edition_is_embargoed_until_midnight_in_rome(
    client, oro_diagonale_clock, annual_artwork_dir
):
    oro_diagonale_clock("2026-12-31T22:59:59+00:00")

    status = client.get(EDITION_URL)
    assert status.status_code == 200
    assert status.json() == {"year": 2027, "active": False}
    assert status.headers["cache-control"] == "no-store"
    for response in (
        client.get(f"{ARTWORK_URL}/login.webp"),
        client.head(f"{ARTWORK_URL}/login.webp"),
    ):
        assert response.status_code == 404
        assert response.headers["cache-control"] == "no-store"

    oro_diagonale_clock("2026-12-31T23:00:00+00:00")

    status = client.get(EDITION_URL)
    assert status.status_code == 200
    assert status.json() == {"year": 2027, "active": True}
    assert status.headers["cache-control"] == "no-store"
    for filename in ARTWORK_FILENAMES:
        response = client.get(f"{ARTWORK_URL}/{filename}")
        assert response.status_code == 200
        assert response.headers["content-type"] == "image/webp"
        assert response.headers["cache-control"] == "no-store"
        assert response.content == (annual_artwork_dir / filename).read_bytes()


def test_annual_edition_requires_the_complete_artwork_set(
    client, oro_diagonale_clock, annual_artwork_dir
):
    oro_diagonale_clock("2027-01-02T00:00:00+01:00")
    (annual_artwork_dir / "pattern.webp").unlink()

    assert client.get(EDITION_URL).json() == {"year": 2027, "active": False}
    artwork = client.get(f"{ARTWORK_URL}/login.webp")
    assert artwork.status_code == 404
    assert artwork.headers["cache-control"] == "no-store"


def test_annual_edition_artwork_uses_exact_filenames(
    client, oro_diagonale_clock, annual_artwork_dir
):
    oro_diagonale_clock("2027-01-02T00:00:00+01:00")
    (annual_artwork_dir / "other.webp").write_bytes((annual_artwork_dir / "login.webp").read_bytes())

    assert client.get(EDITION_URL).json() == {"year": 2027, "active": True}
    for filename in ("other.webp", "LOGIN.webp", "logo.svg"):
        response = client.get(f"{ARTWORK_URL}/{filename}")
        assert response.status_code == 404
        assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize("name, size, mime", [
    ("connessioni-card-2027.webp", (1000, 640), "image/webp"),
    ("connessioni-wallet-poster.png", (358, 448), "image/png"),
])
def test_approved_artwork_becomes_available_at_launch(client, oro_diagonale_clock, name, size, mime):
    path = f"{ARTWORK_URL}/{name}"
    oro_diagonale_clock("2026-12-31T22:59:59+00:00")
    assert client.get(path).status_code == client.head(path).status_code == 404
    oro_diagonale_clock("2026-12-31T23:00:00+00:00")
    response = client.get(path)
    assert response.status_code == client.head(path).status_code == 200
    assert response.headers["content-type"] == mime
    with Image.open(BytesIO(response.content)) as image:
        assert image.size == size
