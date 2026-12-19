"""Shared catalogue handlers with separate, fixed session dependencies."""

from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models_modulistica import Favorite
from app.routes.super_admin_shared import _require_super_admin
from app.services.modulistica import registry, templates, variables
from app.services.modulistica.render import render
from app.services.modulistica.schemas import (
    Edit,
    KeyData,
    RegistryData,
    RevisionData,
    Spec,
    TemplateData,
    Toggle,
)
from app.services.modulistica.scope import org_admin, record, template, version
from app.services.modulistica.storage import HEADERS

PDF_RESPONSE = {
    200: {
        "content": {
            "application/pdf": {"schema": {"type": "string", "format": "binary"}}
        }
    }
}

session = Depends(get_db)
local_actor = Depends(org_admin)


def global_admin(request: Request, db: Session = session):
    admin = _require_super_admin(request, db)
    if admin.org_id is not None:
        raise HTTPException(403, "Sessione non valida")
    return admin


def private(response: Response):
    response.headers.update(HEADERS)


def catalogue_router(prefix, authorize):
    router = APIRouter(
        prefix=prefix + "/modulistica",
        tags=["Modulistica"],
        dependencies=[Depends(private)],
    )
    actor = Depends(authorize)

    @router.get("/registry", response_model=RegistryData)
    def registry_data(admin=actor):
        return {
            "variables": [asdict(v) for v in registry.VARIABLES.values()],
            "columns": registry.COLUMNS,
            "statuses": registry.STATUS,
            "limit": settings.DOCUMENT_MAX_MEMBERS,
        }

    @router.get("/templates", response_model=list[TemplateData])
    def index(admin=actor, db=session):
        return templates.catalog(db, admin.org_id)

    @router.post("/templates", response_model=RevisionData)
    def create(body: Spec, admin=actor, db=session):
        return templates.write(db, admin, body)

    @router.put("/templates/{key}", response_model=RevisionData)
    def update(key: int, body: Edit, admin=actor, db=session):
        return templates.write(
            db,
            admin,
            body.spec,
            template(db, admin.org_id, key, edit=True),
            body.revision,
            "edit",
        )

    @router.post("/templates/{key}/copy", response_model=RevisionData)
    def copy(key: int, admin=actor, db=session):
        source = template(db, admin.org_id, key)
        spec = Spec.model_validate(version(db, source).spec)
        spec.name = ("Copia di " + spec.name)[:160]
        return templates.write(db, admin, spec, action="copy")

    @router.put("/templates/{key}/availability", response_model=KeyData)
    def publish(key: int, body: Toggle, admin=actor, db=session):
        model = template(db, admin.org_id, key, edit=True)
        model.available = body.enabled
        record(db, admin, "template.availability", key, enabled=body.enabled)
        db.commit()
        return {"id": key}

    @router.get("/templates/{key}/versions", response_model=list[TemplateData])
    def versions(key: int, admin=actor, db=session):
        template(db, admin.org_id, key)
        return templates.catalog(db, admin.org_id, key)

    @router.post("/templates/{key}/restore/{revision}", response_model=RevisionData)
    def restore(key: int, revision: int, expected: int, admin=actor, db=session):
        model = template(db, admin.org_id, key, edit=True)
        spec = Spec.model_validate(version(db, model, revision).spec)
        return templates.write(db, admin, spec, model, expected, "restore")

    @router.post("/sample", response_class=Response, responses=PDF_RESPONSE)
    def sample(body: Spec, admin=actor):
        return Response(
            render(body, variables.synthetic(body), _sample_logo()),
            media_type="application/pdf",
            headers=HEADERS,
        )

    return router


def _sample_logo():
    from io import BytesIO

    from PIL import Image, ImageDraw

    image = Image.new("RGBA", (100, 100))
    draw = ImageDraw.Draw(image)
    draw.ellipse((1, 1, 99, 99), fill="#14625b")
    draw.polygon(
        [(22, 74), (50, 15), (78, 74), (65, 74), (50, 43), (35, 74)], fill="white"
    )
    buf = BytesIO()
    image.save(buf, "PNG")
    return buf.getvalue()


router = catalogue_router("/api/org-admin", org_admin)
super_router = catalogue_router("/api/super-admin", global_admin)


@router.put("/templates/{key}/favorite", response_model=KeyData)
def favorite(key: int, body: Toggle, admin=local_actor, db: Session = session):
    template(db, admin.org_id, key)
    row = Favorite(org_id=admin.org_id, template_id=key)
    if body.enabled:
        db.merge(row)
    else:
        db.query(Favorite).filter_by(org_id=admin.org_id, template_id=key).delete()
    db.commit()
    return {"id": key}
