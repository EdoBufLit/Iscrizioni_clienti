"""Select the standard card artwork at issue time."""

import json

from app.services.card_identity import DIGITAL_CARD_NAMESPACE, card_namespace

ORO_DIAGONALE_2027 = "oro-diagonale-2027"
_SPECIAL_CARD_SLUGS = {"oasi-2", "golden-age-club"}


def organization_card_style(organization) -> dict[str, object]:
    raw = getattr(organization, "card_style_json", None)
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def standard_card_design_variant(organization, card_year: int | None) -> str | None:
    if organization is None or card_year != 2027:
        return None
    slug = (getattr(organization, "slug", None) or "").strip().lower()
    custom_logo = (getattr(organization, "card_logo_url", None) or "").strip()
    if slug in _SPECIAL_CARD_SLUGS or custom_logo or organization_card_style(organization):
        return None
    return ORO_DIAGONALE_2027


def resolve_card_design_variant(card, organization) -> str | None:
    """Keep the saved design as the default and honor custom branding."""
    variant = getattr(card, "card_design_variant", None)
    if variant != ORO_DIAGONALE_2027 or card_namespace(card) != DIGITAL_CARD_NAMESPACE:
        return None
    return standard_card_design_variant(organization, card.card_year)
