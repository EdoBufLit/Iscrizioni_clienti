"""Assign and resolve the standard card artwork."""

import json
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from app.models import NumberingScope, NumberingScopeType
from app.services.card_identity import DIGITAL_CARD_NAMESPACE, card_namespace
from app.services.numbering_scopes import ASSONAM_CENTRAL_SCOPE_NAME

ORO_DIAGONALE_2027 = "oro-diagonale-2027"
CONNESSIONI_2027 = "connessioni-2027"
CARD_EDITION_2027_LAUNCH_AT = datetime(2027, 1, 1, tzinfo=ZoneInfo("Europe/Rome"))
DEDICATED_ASSOCIATION = "dedicated-association"
DEDICATED_CARD_PALETTE = {
    "primary_color": "#182635",
    "secondary_color": "#27475A",
    "accent_color": "#8DE2D0",
    "text_color": "#FFFFFF",
    "muted_text_color": "#C6D9E5",
    "surface_pattern": "soft",
    "logo_mode": "visible",
}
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


def _central_standard_variant(organization, card_year: int | None) -> str | None:
    if organization is None or card_year != 2027:
        return None
    slug = (getattr(organization, "slug", None) or "").strip().lower()
    custom_logo = (getattr(organization, "card_logo_url", None) or "").strip()
    if slug in _SPECIAL_CARD_SLUGS or custom_logo or organization_card_style(organization):
        return None
    return CONNESSIONI_2027


def is_2027_card_edition_active(at: datetime | None = None) -> bool:
    current_time = datetime.now(timezone.utc) if at is None else at
    if current_time.tzinfo is None:
        current_time = current_time.replace(tzinfo=timezone.utc)
    return current_time >= CARD_EDITION_2027_LAUNCH_AT


def _released_central_standard_variant(organization, card_year: int | None) -> str | None:
    return _central_standard_variant(organization, card_year) if is_2027_card_edition_active() else None


def supports_oro_diagonale_artwork(organization) -> bool:
    # Wallet passes already saved may still reference the old versioned artwork.
    return _released_central_standard_variant(organization, 2027) == CONNESSIONI_2027


def supports_connessioni_artwork(organization) -> bool:
    return standard_card_design_variant(organization, 2027) == CONNESSIONI_2027


def _is_dedicated_scope(scope) -> bool:
    return (
        scope is not None
        and scope.name != ASSONAM_CENTRAL_SCOPE_NAME
        and scope.scope_type == NumberingScopeType.DEDICATED.value
    )


def _assigned_numbering_scope(card):
    scope = getattr(card, "numbering_scope", None)
    if scope is not None and scope.id == getattr(card, "numbering_scope_id", None):
        return scope
    return None


def standard_card_design_variant(organization, card_year: int | None) -> str | None:
    if _is_dedicated_scope(getattr(organization, "numbering_scope", None)):
        return DEDICATED_ASSOCIATION
    return _released_central_standard_variant(organization, card_year)


def allocated_card_design_variant(db, organization, allocation) -> str | None:
    """Save the artwork chosen by the lot, including advance allocations."""
    if allocation.numbering_scope_id is not None:
        scope = db.get(NumberingScope, allocation.numbering_scope_id)
        if _is_dedicated_scope(scope):
            return DEDICATED_ASSOCIATION
    return _central_standard_variant(organization, allocation.year)


def card_artwork_style(
    card_style: dict[str, object] | None, design_variant: str | None
) -> dict[str, object] | None:
    if design_variant == DEDICATED_ASSOCIATION:
        return {**DEDICATED_CARD_PALETTE, **(card_style or {})}
    return card_style


def resolve_card_design_variant(card, organization) -> str | None:
    """Keep the saved design as the default and honor custom branding."""
    if card_namespace(card) != DIGITAL_CARD_NAMESPACE:
        return None
    variant = getattr(card, "card_design_variant", None)
    if variant == DEDICATED_ASSOCIATION or _is_dedicated_scope(_assigned_numbering_scope(card)):
        return DEDICATED_ASSOCIATION
    if variant in {None, CONNESSIONI_2027, ORO_DIAGONALE_2027}:
        return _released_central_standard_variant(organization, getattr(card, "card_year", None))
    return None
