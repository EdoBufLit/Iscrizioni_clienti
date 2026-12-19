"""The only vocabulary accepted by the renderer. Never reflect ORM attributes."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Variable:
    name: str
    description: str
    category: str
    type: str
    origin: str
    authorization: str = "org_admin"


VARIABLES = {}


def register(category, origin, entries):
    for field, description, kind in entries:
        key = f"{category}.{field}"
        VARIABLES[key] = Variable(key, description, category, kind, origin)


register(
    "associazione",
    "Organization",
    [
        ("denominazione", "Denominazione", "text"),
        ("indirizzo", "Indirizzo", "text"),
        ("email", "Email associazione", "text"),
        ("telefono", "Telefono associazione", "text"),
        ("sito", "Sito web", "text"),
        ("logo", "Logo", "image"),
    ],
)
register(
    "socio",
    "Member",
    [
        ("nome", "Nome", "text"),
        ("cognome", "Cognome", "text"),
        ("nome_completo", "Nome e cognome", "text"),
        ("codice_fiscale", "Codice fiscale", "text"),
        ("data_nascita", "Data di nascita", "date"),
        ("luogo_nascita", "Luogo di nascita", "text"),
        ("numero_tessera", "Tessera", "text"),
        ("data_iscrizione", "Data di iscrizione", "date"),
        ("stato_iscrizione", "Stato iscrizione", "text"),
        ("email", "Email socio", "text"),
    ],
)
register(
    "pagamento",
    "AccountingAllocation / MembershipPayment",
    [
        ("importo", "Importo imputato", "money"),
        ("data", "Data pagamento", "date"),
        ("metodo", "Metodo", "text"),
        ("causale", "Causale", "text"),
        ("numero_ricevuta", "Riferimento incasso", "text"),
    ],
)
register(
    "quota",
    "AccountingAllocation / MembershipPayment / AnnualMembershipTerm",
    [("anno", "Anno associativo", "text")],
)
register(
    "documento",
    "Generazione",
    [
        ("data", "Data documento", "date"),
        ("luogo", "Luogo", "text"),
        ("numero", "Numero documento", "text"),
        ("oggetto", "Oggetto", "text"),
    ],
)
COLUMNS = {
    "progressivo": "N.",
    **{v.name[6:]: v.description for v in VARIABLES.values() if v.category == "socio"},
    "firma": "Firma",
}
STATUS = {
    "active": "Attivo",
    "expired": "Scaduto",
    "rejected": "Rifiutato",
    "pending_verification": "In verifica",
    "pending_docs": "In attesa documenti",
    "pending_cards": "In attesa tessera",
}
