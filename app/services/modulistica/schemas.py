"""Structured document format. Plain strings only, no HTML or executable templates."""

import re
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .registry import COLUMNS, VARIABLES, Variable

TOKEN = re.compile(r"\{\{([a-z_]+\.[a-z][a-z0-9_]*)\}\}")
Text = Annotated[str, Field(max_length=5000, pattern=r"^[^\x00-\x08\x0b-\x1f<>]*$")]
Label = Annotated[
    str, Field(min_length=1, max_length=160, pattern=r"^[^<>\x00-\x1f]+$")
]
Key = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]{0,39}$")]
Id = Annotated[int, Field(gt=0, le=2147483647, strict=True)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CustomField(Strict):
    key: Key
    label: Label
    type: Literal["text", "date", "money"] = "text"
    required: bool = True


class Block(Strict):
    kind: Literal[
        "title",
        "paragraph",
        "list",
        "numbered",
        "table",
        "members",
        "line",
        "break",
        "logo",
        "signature",
    ]
    text: Text = ""
    align: Literal["left", "center", "right", "justify"] = "left"
    bold: bool = False
    italic: bool = False
    underline: bool = False
    condition: str = Field(default="", max_length=80)
    columns: list[str] = Field(default_factory=list, max_length=6)

    @model_validator(mode="after")
    def shape(self):
        if self.kind == "members":
            if (
                not self.columns
                or set(self.columns) - COLUMNS.keys()
                or len(set(self.columns)) != len(self.columns)
            ):
                raise ValueError("Colonne non valide")
        elif self.columns:
            raise ValueError("Colonne riservate agli elenchi")
        if self.kind in ("members", "break", "line", "logo") and self.text:
            raise ValueError("Blocco senza testo")
        if self.kind == "table":
            rows = [row.split("|") for row in self.text.splitlines()]
            if (
                not rows
                or len(rows) > 80
                or len(rows[0]) > 6
                or any(len(row) != len(rows[0]) for row in rows)
            ):
                raise ValueError("Tabella non rettangolare o troppo ampia")
        return self


class Spec(Strict):
    name: Label
    category: Annotated[Label, Field(max_length=80)]
    description: Annotated[Text, Field(max_length=500)] = ""
    subject: Literal["member", "org", "group", "other"]
    header: Annotated[Text, Field(max_length=160)] = "{{associazione.denominazione}}"
    footer: Annotated[Text, Field(max_length=160)] = "{{associazione.email}}"
    logo: bool = True
    numbering: bool = True
    margin: int = Field(default=20, ge=12, le=35)
    fields: list[CustomField] = Field(default_factory=list, max_length=24)
    optional: list[str] = Field(
        default_factory=lambda: ["documento.luogo", "associazione.email"], max_length=40
    )
    blocks: list[Block] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def validate_spec(self):
        custom = {"campo." + f.key for f in self.fields}
        allowed = custom | {
            key
            for key, v in VARIABLES.items()
            if v.type != "image"
            and (
                self.subject == "member" or v.category in ("associazione", "documento")
            )
        }
        if (
            len(custom) != len(self.fields)
            or set(self.optional) - allowed
            or not self.name.strip()
            or not self.category.strip()
        ):
            raise ValueError("Campi o proprietà non validi")
        if sum(b.kind == "members" for b in self.blocks) != int(
            self.subject == "group"
        ):
            raise ValueError("È richiesto un solo elenco per un documento collettivo")
        if not any(
            b.kind in ("members", "logo") or b.text.strip() for b in self.blocks
        ):
            raise ValueError("Documento vuoto")
        sources = [self.header, self.footer] + [b.text for b in self.blocks]
        if (
            sum(map(len, sources)) > 40000
            or sum(t.count("\n") for t in sources) > 700
            or sum(len(TOKEN.findall(t)) for t in sources) > 160
        ):
            raise ValueError("Documento troppo complesso")
        for text in sources:
            if (
                re.search(r"[{}]", TOKEN.sub("", text))
                or set(TOKEN.findall(text)) - allowed
            ):
                raise ValueError("Variabile non disponibile")
        if any(b.condition and b.condition not in allowed for b in self.blocks):
            raise ValueError("Condizione non disponibile")
        return self


class Edit(Strict):
    spec: Spec
    revision: Id


class Toggle(Strict):
    enabled: bool


class Inputs(Strict):
    member_ids: list[Id] = Field(default_factory=list, max_length=2000)
    values: dict[Annotated[str, Field(max_length=50)], Text] = Field(
        default_factory=dict, max_length=28
    )
    allocation_id: Id | None = None
    receipt_version: Id | None = None
    title: Label | None = None

    @model_validator(mode="after")
    def bounds(self):
        if (
            len(self.member_ids) != len(set(self.member_ids))
            or sum(map(len, self.values.values())) > 24000
        ):
            raise ValueError("Selezione o dati non validi")
        if len(self.values.get("documento.numero", "")) > 64:
            raise ValueError("Numero troppo lungo")
        return self


class Selection(Inputs):
    template_id: Id
    revision: Id


class Generate(Selection):
    request_key: str = Field(pattern=r"^[a-zA-Z0-9_-]{12,80}$")
    draft_id: Id | None = None


class Bundle(Strict):
    ids: list[Id] = Field(min_length=1, max_length=2000)
    format: Literal["zip", "pdf"]


class TemplateData(Strict):
    id: int
    revision: int
    spec: Spec
    global_model: bool
    payment_receipt: bool
    available: bool
    favorite: bool
    uses: int
    created_at: str


class KeyData(Strict):
    id: int


class RevisionData(KeyData):
    revision: int


class RegistryData(Strict):
    variables: list[Variable]
    columns: dict[str, str]
    statuses: dict[str, str]
    limit: int


class MemberData(KeyData):
    name: str


class Choice(MemberData):
    card: int | None


class Choices(Strict):
    total: int
    items: list[Choice]


class ReceiptData(KeyData):
    receipt_id: int
    version: int
    method: str
    description: str | None
    reference: str | None
    date: date
    year: int | None
    amount: int
    currency: str


class GenerationError(Strict):
    index: int
    ids: list[int]
    message: str


class JobData(Strict):
    id: int
    state: Literal["queued", "running", "partial", "failed", "done"]
    total: int
    succeeded: int
    errors: list[GenerationError]
    attempts: int
    documents: list[int]


class ArchiveItem(Strict):
    job_id: int | None
    individual: bool
    id: int
    template_id: int
    revision: int
    name: str
    category: str
    title: str
    number: str | None
    created_at: str
    author: str | None
    status: Literal["draft", "final"]
    archived: bool
    size: int | None
    subjects: list[MemberData]


class ArchivePage(Strict):
    items: list[ArchiveItem]
    total: int
    generated: int
    categories: list[str]
