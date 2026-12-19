"""Characterization snapshot for Phase 5 route extraction.

The table freezes URL, method, endpoint and FastAPI dependencies in effective
registration order, including nested included routers. Any extraction that
changes matching order or dependencies fails here.
"""
from __future__ import annotations

import hashlib
import json

import fastapi.routing

from app.routes import affiliation, join, org_admin, renewals, super_admin

EXPECTED = {
    "affiliation.associations_router": (1, '2944ff7ca9f78115d446dfb49fba5fc36244bd5bd63683627e4ae07f0c53a373'),
    "affiliation.super_admin_router": (11, '936af6e9ee860bedf8613d76d1c01e1123eb7cbae9a92f0f82a240badb91439f'),
    "affiliation.router": (10, '5fc99eeeabe1a7968cafd8d80bf30fb52eb2da023ae45ad2e4a3acb5e00f2e34'),
    "renewals.router": (10, 'ff7751d5adf9e61bb945137e98d8f3e11a4edf7a524f66279d3e6f5b9e892bfd'),
    "org_admin.router": (149, "8c7e496e7fe6273eded9afc09dd6453e6bdbc14e53f86e4188a18bc9ee196351"),
    "org_admin.auth_router": (14, "c87cb2d119f15cdd2fce204d229654b13c5dd2afd97b6676e3b52546b24c225e"),
    "super_admin.router": (83, "0559c809a7b07fc06eb9fd8fa3cf76ed2508696f8776fe69c15a67542687765f"),
    "super_admin.associations_router": (7, "32cb62404df2590d424bd0e2f4f2777945046a7e61bd78e310dbb2e574f945f5"),
    "super_admin.auth_router": (11, "2355482943a283fcb9be14bd83c4284f8c63700737147ce12a989037090c3c2a"),
    "join.router": (9, "e21531a659a21c4853c0e85d97e9f31ee930611568cd73b3a80375df5e57b558"),
}


def _flatten(items):
    rows = []
    for item in items:
        if isinstance(item, fastapi.routing._IncludedRouter):
            rows.extend(_flatten(item.effective_candidates()))
        else:
            rows.append(item)
    return rows


def _dependency_names(dependencies):
    names = []
    for dep in dependencies or []:
        call = getattr(dep, "dependency", None)
        names.append(getattr(call, "__name__", repr(call)))
    return names


def _resolved_dependencies(dependant):
    """Include nested and signature-level Depends, and whether FastAPI caches them."""
    return [
        [item.name, item.call.__qualname__, item.use_cache, _resolved_dependencies(item)]
        for item in dependant.dependencies
    ]


def _route_rows(router):
    rows = []
    for route in _flatten(router.routes):
        if not (hasattr(route, "methods") and getattr(route, "methods", None)):
            continue
        rows.append(
            {
                "path": route.path,
                "methods": sorted(method for method in route.methods if method != "HEAD"),
                "endpoint": getattr(route.endpoint, "__name__", None),
                "resolved_dependencies": _resolved_dependencies(route.dependant),
                "dependencies": _dependency_names(getattr(route, "dependencies", None)),
                "name": getattr(route, "name", None),
            }
        )
    return rows


def _snapshot(router):
    rows = _route_rows(router)
    payload = json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return len(rows), hashlib.sha256(payload.encode("utf-8")).hexdigest()


def test_route_registration_contract_is_unchanged():
    routers = {
        "org_admin.router": org_admin.router,
        "org_admin.auth_router": org_admin.auth_router,
        "super_admin.router": super_admin.router,
        "super_admin.associations_router": super_admin.associations_router,
        "super_admin.auth_router": super_admin.auth_router,
        "affiliation.router": affiliation.router,
        "affiliation.super_admin_router": affiliation.super_admin_router,
        "affiliation.associations_router": affiliation.associations_router,
        "join.router": join.router,
        "renewals.router": renewals.router,
    }
    actual = {name: _snapshot(router) for name, router in routers.items()}
    assert actual == EXPECTED


def test_static_routes_still_precede_dynamic_capture_routes():
    paths = [row["path"] for row in _route_rows(org_admin.router)]
    assert paths.index("/api/org-admin/forms/summary") < paths.index("/api/org-admin/forms/{form_id}")
    assert paths.index("/api/org-admin/members/imports") < paths.index("/api/org-admin/members/{member_id}")
    assert paths.index("/api/org-admin/bookings/agenda/day") < paths.index("/api/org-admin/bookings/{booking_id}")
    join_paths = [row["path"] for row in _route_rows(join.router)]
    assert join_paths.index("/join/continue") < join_paths.index("/join/{org_slug}")
    assert join_paths.index("/api/join/{org_slug}/renewal") < join_paths.index("/api/join/{org_slug}")


def test_accounting_ledger_and_archive_are_mounted_once():
    from app.main import app

    routes = [
        (route.path, method)
        for route in _flatten(app.routes)
        for method in getattr(route, "methods", ()) or ()
    ]
    for path, method in [("receipts", "GET"), ("receipts", "POST"), ("archive", "GET")]:
        assert routes.count((f"/api/org-admin/accounting/{path}", method)) == 1


def test_super_admin_administrator_routes_keep_parent_compatibility_exports():
    from app.routes import super_admin_administrators

    for name in (
        "CreateOrgAdmin",
        "PatchOrgAdmin",
        "create_org_admin",
        "list_org_admins",
        "reset_org_admin_mfa",
        "delete_org_admin",
        "restore_org_admin",
        "patch_org_admin",
    ):
        assert getattr(super_admin, name) is getattr(super_admin_administrators, name)
