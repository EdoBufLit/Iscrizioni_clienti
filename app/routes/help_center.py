"""The editor accepts plain text and internal destinations from this allowlist."""
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_

from app.db import get_db
from app.models_help import HelpArticle as Article, HelpCategory as Category
from app.routes.modulistica_catalog import global_admin, private
from app.services.modulistica.scope import org_admin, organization, require

router = APIRouter(dependencies=[Depends(private)], tags=["Centro assistenza"])
ORG = "/api/org-admin/help"
SUPER = "/api/super-admin/help"
session = Depends(get_db)
central = Depends(global_admin)
TARGETS = {
    "": "Home", "soci": "Soci", "tessere": "Tessere", "associazione": "Associazione",
    "quote": "Quote e rinnovi", "incassi": "Incassi e riconciliazione", "presenze": "Presenze",
    "documenti": "Documenti", "contabilita": "Movimenti", "registro-attivita": "Registro attività",
    "comunicazioni-assonam": "Comunicazioni ASSONAM", "sicurezza": "Sicurezza", "inviti": "Inviti",
    "modulistica?tab=archivio": "Archivio", "modulistica?tab=genera": "Genera documento",
    "modulistica?tab=modelli": "Modelli di Modulistica",
    "comunicazioni?tab=campagne": "Campagne", "comunicazioni?tab=modelli": "Modelli email",
    "comunicazioni?tab=moduli": "Form pubblici", "comunicazioni?tab=whatsapp": "WhatsApp",
    "comunicazioni?tab=sondaggi": "Sondaggi", "comunicazioni?tab=email": "Email",
    "prenotazioni?section=agenda": "Agenda", "prenotazioni?section=events": "Serate",
    "prenotazioni?section=rooms": "Sale e tavoli", "prenotazioni?section=map": "Mappa sala",
}


class CategoryInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=120)
    position: int = Field(ge=0, le=9999)
    published: bool = False


class ArticleInput(CategoryInput):
    title: str = Field(min_length=1, max_length=160)
    body: str = Field(min_length=1, max_length=6000)
    target: str = Field(max_length=96)
    category_id: str = Field(max_length=48)
    featured: bool = False


def data(row):
    return {column.name: getattr(row, column.name) for column in row.__table__.columns}


def catalogue(db, q, category, article, offset, org=None):
    links = {path: label for path, label in TARGETS.items() if org is None or (
        (org.accounting_enabled or path != "contabilita") and
        (org.communications_enabled or not path.startswith(("comunicazioni?", "prenotazioni?"))))}
    base = db.query(Article).join(Category)
    categories = db.query(Category)
    if org:
        base = base.filter(Article.published.is_(True), Category.published.is_(True),
                           Article.target.in_(links.keys()))
        categories = categories.filter(Category.id.in_(base.with_entities(Article.category_id)))
    order = (Article.featured.desc(), Category.position, Article.position, Article.id)
    rows = base
    related = []
    if article:
        selected = require(base.filter(Article.id == article).first())
        rows = rows.filter(Article.id == article)
        related = [dict(id=a.id, title=a.title) for a in
                   base.filter(Article.category_id == selected.category_id, Article.id != article)
                   .order_by(*order).limit(3)]
    else:
        if category:
            rows = rows.filter(Article.category_id == category)
        for word in q.strip().lower().split()[:10]:
            rows = rows.filter(or_(*(func.lower(field).contains(word, autoescape=True)
                                     for field in (Article.title, Article.body, Category.title))))
    return dict(targets=links, categories=[data(c) for c in categories.order_by(Category.position, Category.id)],
                items=[data(row) for row in rows.order_by(*order).offset(offset).limit(10)],
                total=rows.count(), related=related)


@router.get(ORG)
def read(q: str = Query("", max_length=120), category: str = "", article: str = "",
         offset: int = Query(0, ge=0), admin=Depends(org_admin), db=session):
    return catalogue(db, q, category, article, offset, organization(db, admin.org_id))


@router.get(SUPER)
def manage(q: str = Query("", max_length=120), category: str = "", article: str = "",
           offset: int = Query(0, ge=0), admin=central, db=session):
    return catalogue(db, q, category, article, offset)


def save(db, model, key, body):
    if key == "new":
        row = model(id=uuid4().hex)
        db.add(row)
    else:
        row = require(db.get(model, key))
    for field, value in body.model_dump().items():
        setattr(row, field, value)
    result = data(row)
    db.commit()
    return result


@router.put(SUPER + "/categories/{key}")
def category_update(key: str, body: CategoryInput, admin=central, db=session):
    return save(db, Category, key, body)


@router.put(SUPER + "/articles/{key}")
def article_update(key: str, body: ArticleInput, admin=central, db=session):
    if body.target not in TARGETS:
        raise HTTPException(422, "Seleziona una sezione del gestionale.")
    require(db.get(Category, body.category_id))
    return save(db, Article, key, body)
