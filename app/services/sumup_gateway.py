"""SumUp API requests, credentials and checkout verification."""
from __future__ import annotations

import logging
from typing import Any

import requests
from fastapi import HTTPException

from app.config import settings
from app.models import MembershipPayment, Organization
from app.services.credential_crypto import decrypt_secret, encrypt_secret

logger = logging.getLogger("app.services.membership_payments")


def encrypt_sumup_api_key(raw_key: str) -> str:
    return encrypt_secret(
        raw_key,
        empty_detail="Chiave API SumUp obbligatoria.",
        config_detail="Configurazione cifratura credenziali SumUp non disponibile.",
    )


def decrypt_sumup_api_key(encrypted_key: str | None) -> str:
    return decrypt_secret(
        encrypted_key,
        missing_detail="Chiave API SumUp non configurata.",
        invalid_detail="Chiave API SumUp non decifrabile. Riconfigurare la chiave.",
        config_detail="Configurazione cifratura credenziali SumUp non disponibile.",
    )


def _sumup_headers(api_key: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def _sumup_url(path: str) -> str:
    base_url = settings.SUMUP_API_BASE_URL.rstrip("/")
    return f"{base_url}/{path.lstrip('/')}"


def _sumup_request(
    *,
    method: str,
    path: str,
    api_key: str,
    json_payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    try:
        response = requests.request(
            method=method.upper(),
            url=_sumup_url(path),
            headers=_sumup_headers(api_key),
            json=json_payload,
            timeout=settings.SUMUP_REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        logger.exception("sumup_request_error method=%s path=%s", method, path)
        raise HTTPException(
            status_code=502,
            detail="Errore comunicazione con SumUp.",
        ) from exc

    try:
        payload = response.json() if response.text else {}
    except ValueError:
        payload = {}

    if response.status_code >= 400:
        detail = payload.get("message") or payload.get("error_message") or payload.get("error")
        raise HTTPException(
            status_code=400 if response.status_code < 500 else 502,
            detail=detail or "Errore risposta SumUp.",
        )
    return payload


def fetch_sumup_merchant_profile(api_key: str) -> dict[str, Any]:
    return _sumup_request(method="GET", path="me", api_key=api_key)


def verify_sumup_api_key(api_key: str) -> dict[str, Any]:
    payload = fetch_sumup_merchant_profile(api_key)
    merchant_profile = payload.get("merchant_profile") or payload
    merchant_code = (
        merchant_profile.get("merchant_code")
        or payload.get("merchant_code")
        or payload.get("id")
    )
    if not merchant_code:
        raise HTTPException(
            status_code=400,
            detail="La chiave SumUp non restituisce un merchant_code valido.",
        )
    return payload


def verify_sumup_checkout(org: Organization, payment: MembershipPayment) -> dict[str, Any]:
    if not payment.sumup_checkout_id:
        raise HTTPException(status_code=400, detail="Checkout SumUp non associato al pagamento.")
    api_key = decrypt_sumup_api_key(org.sumup_api_key_encrypted)
    return _sumup_request(
        method="GET",
        path=f"checkouts/{payment.sumup_checkout_id}",
        api_key=api_key,
    )
