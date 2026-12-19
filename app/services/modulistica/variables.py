"""Resolve explicit fields in batches, never evaluate or recursively expand strings."""

import re
from datetime import date
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import load_only

from app.models import AccountingAllocation as Allocation
from app.models import AccountingReceipt as Receipt
from app.models import AnnualMembershipTerm as Term
from app.models import MemberPayment
from app.models import MembershipPayment as Payment
from app.services.annual_memberships import as_rome_datetime

from .registry import STATUS, VARIABLES
from .schemas import TOKEN
from .selection import name

METHODS = {
    "cash": "Contanti",
    "bank_transfer": "Bonifico",
    "other": "Altro",
    "sumup": "SumUp",
}


def day(value):
    return value.strftime("%d/%m/%Y") if value else ""


def euro(value, currency="EUR"):
    amount = f"{value:,.2f}".translate(str.maketrans(".,", ",."))
    return amount + " " + ("€" if currency == "EUR" else currency)


def person(m):
    status = getattr(m.status, "value", m.status)
    return {
        "nome": m.first_name,
        "cognome": m.last_name,
        "nome_completo": name(m) if m.first_name and m.last_name else "",
        "codice_fiscale": m.fiscal_code,
        "data_nascita": day(m.birth_date),
        "luogo_nascita": m.birth_place,
        "numero_tessera": m.card_no,
        "data_iscrizione": day(as_rome_datetime(m.joined_at)) if m.joined_at else "",
        "stato_iscrizione": STATUS.get(status, status),
        "email": m.email,
    }


def allocations(db, org_id, ids):
    return (
        db.query(Allocation, Receipt)
        .join(Receipt, Allocation.receipt_id == Receipt.id)
        .filter(
            Receipt.org_id == org_id,
            Allocation.org_id == org_id,
            Allocation.member_id.in_(ids),
            Receipt.voided.is_(False),
            Allocation.reversed_at.is_(None),
        )
        .order_by(Receipt.paid_on.desc(), Allocation.id.desc())
    )


def allocation_reason(a, r):
    reason = {"initial": "Quota di iscrizione", "renewal": "Quota di rinnovo",
              "temporary": "Tessera temporanea"}.get(a.kind, "Quota associativa")
    return r.description or (f"{reason} {a.membership_year}" if a.membership_year else reason)


def payment_data(db, org_id, ids, allocation_id, version=None):
    result = {}
    query = allocations(db, org_id, ids)
    if allocation_id:
        query = query.filter(Allocation.id == allocation_id).with_for_update()
        if version:
            query = query.filter(Receipt.version == version)
    for a, r in query.yield_per(100):
        result.setdefault(
            a.member_id,
            {
                "importo": euro(Decimal(a.amount_cents) / 100, r.currency),
                "data": day(r.paid_on),
                "metodo": METHODS.get(r.method, r.method),
                "causale": allocation_reason(a, r),
                "numero_ricevuta": r.reference,
                "anno": a.membership_year,
                "allocation_id": a.id,
            },
        )
    if allocation_id and not result:
        raise HTTPException(404, "Incasso non disponibile o modificato. Riapri Incassi.")
    remaining = set(ids) - result.keys()
    if remaining:
        payments = (
            db.query(Payment, MemberPayment)
            .options(
                load_only(
                    Payment.id,
                    Payment.socio_id,
                    Payment.provider,
                    Payment.confirmed_at,
                    Payment.currency,
                    Payment.amount,
                    Payment.membership_year,
                    Payment.payment_reason,
                )
            )
            .outerjoin(
                MemberPayment,
                (MemberPayment.membership_payment_id == Payment.id)
                & (MemberPayment.org_id == org_id)
                & (MemberPayment.member_id == Payment.socio_id),
            )
            .filter(
                Payment.org_id == org_id,
                Payment.socio_id.in_(remaining),
                Payment.status.in_(["completed", "manual_completed"]),
                # Once allocated, the ledger is authoritative even after a
                # reversal. Never resurrect the original payment as a fallback.
                ~db.query(Allocation)
                .filter(
                    Allocation.org_id == org_id, Allocation.payment_id == Payment.id
                )
                .exists(),
                ~db.query(Receipt)
                .filter(
                    Receipt.org_id == org_id, Receipt.legacy_payment_id == Payment.id
                )
                .exists(),
            )
            .order_by(Payment.confirmed_at.desc().nullslast(), Payment.id.desc())
        )
        for p, manual in payments.yield_per(100):
            method = manual.method if manual else p.provider
            paid = manual.paid_at if manual else p.confirmed_at
            result.setdefault(
                p.socio_id,
                {
                    "importo": euro(p.amount, p.currency),
                    "data": day(as_rome_datetime(paid)) if paid else "",
                    "metodo": METHODS.get(method, method) if method != "none" else "",
                    "causale": p.payment_reason,
                    "anno": p.membership_year,
                    "payment_id": p.id,
                },
            )
    return result


def tokens(spec):
    return {
        token
        for t in [spec.header, spec.footer, *[b.text for b in spec.blocks]]
        for token in TOKEN.findall(t)
    } | {b.condition for b in spec.blocks if b.condition}


def prepare(db, org, spec, ids, allocation_id, version=None):
    used = tokens(spec)
    if any(k.startswith("pagamento.") for k in used):
        return payment_data(db, org.id, ids, allocation_id, version)
    if allocation_id:
        raise HTTPException(422, "Incasso non richiesto")
    if "quota.anno" in used:
        return {
            key: {"anno": y}
            for key, y in db.query(Term.member_id, func.max(Term.membership_year))
            .filter(Term.org_id == org.id, Term.member_id.in_(ids))
            .group_by(Term.member_id)
        }
    return {}


def validate_inputs(spec, inputs, limit, *, draft=False):
    n = len(inputs.member_ids)
    needs_member = spec.subject in ("member", "group")
    if (n and not needs_member) or (not draft and needs_member and not n) or n > limit:
        raise HTTPException(422, f"Controlla la selezione dei soci (massimo {limit})")
    if inputs.allocation_id and (n != 1 or spec.subject != "member"):
        raise HTTPException(422, "Scegli un solo socio per l’incasso")
    if n > 1 and spec.subject == "member" and inputs.values.get("documento.numero"):
        raise HTTPException(
            422, "Non riutilizzare lo stesso numero per documenti distinti"
        )
    allowed = {"campo." + f.key: f.type for f in spec.fields}
    allowed.update(
        {k: v.type for k, v in VARIABLES.items() if v.category == "documento"}
    )
    if inputs.values.keys() - allowed.keys():
        raise HTTPException(422, "Campo non previsto")
    for key, value in inputs.values.items():
        if not value:
            continue
        if allowed[key] == "date":
            try:
                date.fromisoformat(value)
            except (ValueError, OverflowError):
                raise HTTPException(422, "Data non valida")
        if allowed[key] == "money" and not re.fullmatch(
            r"\d{1,10}([.,]\d{1,2})?", value
        ):
            raise HTTPException(422, "Importo non valido")


def resolve(org, spec, inputs, people, payments):
    values = {
        "associazione.denominazione": org.name,
        "associazione.email": org.email,
        "associazione.telefono": org.phone,
        "associazione.sito": org.website,
        "associazione.indirizzo": ", ".join(
            filter(
                None,
                [
                    org.address_line1,
                    org.address_line2,
                    org.postal_code,
                    org.city,
                    org.province,
                ],
            )
        ),
        "documento.data": as_rome_datetime().date().isoformat(),
        **inputs.values,
    }
    labels = {k: v.description for k, v in VARIABLES.items()}
    optional = set(spec.optional)
    for field in spec.fields:
        key = "campo." + field.key
        labels[key] = field.label
        if not field.required:
            optional.add(key)
        else:
            optional.discard(key)
        if values.get(key) and field.type == "date":
            values[key] = day(date.fromisoformat(values[key]))
        if values.get(key) and field.type == "money":
            values[key] = euro(Decimal(values[key].replace(",", ".")))
    if values.get("documento.data"):
        values["documento.data"] = day(date.fromisoformat(values["documento.data"]))
    if spec.subject == "member":
        m = people[0]
        values.update({"socio." + k: v for k, v in person(m).items()})
        payment = payments.get(m.id, {})
        values.update({"pagamento." + k: v for k, v in payment.items()})
        values["quota.anno"] = payment.get("anno")

    def clean(value):
        return (
            re.sub(r"[\x00-\x08\x0b-\x1f]", "", str(value)).strip()
            if value is not None
            else ""
        )

    values = {k: clean(v) for k, v in values.items()}
    rows = []
    used = set(TOKEN.findall(spec.header + " " + spec.footer))
    for block in spec.blocks:
        if block.condition:
            used.add(block.condition)
            if not values.get(block.condition):
                continue
        used.update(TOKEN.findall(block.text))
        if block.kind == "members":
            for i, m in enumerate(people, 1):
                row = {**person(m), "progressivo": i, "firma": ""}
                rows.append([clean(row[k]) for k in block.columns])
    required = set(TOKEN.findall(spec.header + " " + spec.footer))
    for b in spec.blocks:
        if not b.condition or values.get(b.condition):
            required.update(TOKEN.findall(b.text))
    missing = {k: labels[k] for k in sorted(required - optional) if not values.get(k)}
    return {
        "values": {k: values.get(k, "") for k in sorted(used)},
        "rows": rows,
        "missing": missing,
    }


def synthetic(spec):
    sample = {
        "associazione.denominazione": "Associazione Aurora APS",
        "associazione.email": "segreteria@example.org",
        "socio.nome_completo": "Giulia Esempio",
        "socio.nome": "Giulia",
        "socio.cognome": "Esempio",
        "socio.numero_tessera": "0184",
        "quota.anno": "2026",
        "pagamento.importo": "25,00 €",
        "documento.luogo": "Roma",
        "campo.sede": "Bologna",
        "pagamento.metodo": "Bonifico",
        "pagamento.causale": "Quota associativa",
        "socio.email": "giulia@example.org",
        "socio.luogo_nascita": "Milano",
    }
    for f in spec.fields:
        if f.type == "date":
            sample["campo." + f.key] = "19/12/2026"
        if f.type == "money":
            sample["campo." + f.key] = "25,00 €"
    for k in tokens(spec):
        sample.setdefault(
            k,
            "19/12/2026"
            if k in VARIABLES and VARIABLES[k].type == "date"
            else k.split(".")[1].replace("_", " ").capitalize(),
        )
    rows = [
        [
            {
                "progressivo": str(i),
                "nome_completo": n,
                "numero_tessera": str(180 + i),
                "firma": "",
            }.get(k, "Esempio")
            for k in b.columns
        ]
        for b in spec.blocks
        if b.kind == "members"
        for i, n in enumerate(["Giulia Esempio", "Luca Prova"], 1)
    ]
    return {"values": sample, "rows": rows, "missing": {}}
