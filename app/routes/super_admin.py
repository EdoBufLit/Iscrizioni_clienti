"""Compose Super Admin endpoints in matching order and retain the original imports."""
from app.routes import super_admin_audit
from app.routes.super_admin_audit import (
    get_super_admin_audit_events,
    export_super_admin_audit_events,
)
from app.routes import super_admin_integrations
from app.routes.super_admin_integrations import (
    _ALLOWED_INTEGRATION_SCOPES,
    CreateIntegrationKeyBody,
    _get_org_or_404,
    _normalize_integration_name,
    _normalize_integration_scopes,
    _serialize_integration_key,
    _create_integration_key,
    list_org_integration_keys,
    create_org_integration_key,
    rotate_org_integration_key,
    disable_org_integration_key,
)
from app.routes import super_admin_members
from app.routes.super_admin_members import (
    _ALLOWED_MEMBER_PAYMENT_METHODS,
    _serialize_member_payment_method,
    super_admin_member_registry,
    super_admin_member_detail,
    correct_super_admin_member_membership_type,
)
from app.routes import super_admin_organizations, super_admin_documents, super_admin_cards

from app.routes.super_admin_shared import (
    _normalize_tag_culture,
    _require_recent_super_admin_step_up,
    _require_super_admin,
    _serialize_organization_row,
    logger,
)

from app.routes.super_admin_organizations import (
    PatchMembershipPaymentSettingsBody,
    PatchOrganization,
    PatchOrganizationNumbering,
    PatchWhatsAppProviderSettingsBody,
    SumUpApiKeyBody,
    _ORGANIZATION_SORT_FIELDS,
    _delete_association_handler,
    _get_or_create_whatsapp_connection_for_org,
    _list_organizations_payload,
    _normalize_org_search_term,
    _organization_search_filter,
    _organization_sort_order,
    _serialize_organization_detail,
    _serialize_super_admin_whatsapp_settings,
    delete_association,
    delete_organization,
    delete_organization_sumup_api_key,
    get_organization,
    get_organization_enrollment_qr,
    get_organization_membership_payment_settings,
    get_organization_numbering_configuration,
    get_organization_whatsapp_provider_settings,
    list_organizations,
    patch_organization_membership_payment_settings,
    patch_organization_numbering_configuration,
    patch_organization_whatsapp_provider_settings,
    refresh_organization_whatsapp_provider_qr,
    refresh_organization_whatsapp_provider_state,
    save_organization_sumup_api_key,
    update_organization,
)

from app.routes.super_admin_documents import (
    CreateAccountingCategoryBody,
    CreateAccountingFolderBody,
    UpdateAccountingCategoryBody,
    UpdateAccountingFolderBody,
    _ALLOWED_SHARED_DOCUMENT_KINDS,
    _ALLOWED_SHARED_DOCUMENT_TARGET_MODES,
    _SHARED_DOCUMENT_ALLOWED_EXTENSIONS,
    _build_unique_category_code,
    _build_unique_folder_slug,
    _ensure_accounting_enabled_org,
    _get_accounting_category_or_404,
    _get_accounting_document_or_404,
    _get_accounting_folder_or_404,
    _next_global_sort_order,
    _normalize_optional_text,
    _parse_association_ids,
    _resolve_document_targets,
    _save_shared_document_file,
    _serialize_accounting_category,
    _serialize_accounting_document,
    _serialize_accounting_folder,
    _serialize_accounting_share_link,
    _serialize_document_target,
    _serialize_shared_document,
    create_accounting_category,
    create_accounting_document,
    create_accounting_folder,
    create_shared_document,
    delete_accounting_category,
    delete_accounting_document,
    delete_accounting_folder,
    download_accounting_document,
    download_shared_document,
    get_accounting_document,
    get_shared_document_detail,
    list_accounting_categories,
    list_accounting_documents,
    list_accounting_folders,
    list_document_targets,
    list_shared_documents,
    preview_accounting_document,
    revoke_accounting_share_link,
    update_accounting_category,
    update_accounting_document,
    update_accounting_folder,
    upload_org_logo,
    upload_org_statute,
)

from app.routes.super_admin_cards import (
    AddCardBatch,
    CreateAutomaticCardLot,
    PatchCardLot,
    PatchCardReplenishmentAccountingBody,
    PatchCardYearSettings,
    SetCardRange,
    _NUMBERING_SCOPE_UNSET,
    _batch_manual_enabled,
    _begin_card_allocation_transaction,
    _count_assigned_cards_for_batch,
    _count_linked_members_for_batch,
    _get_organization_and_batch_or_404,
    _normalize_batch_notes,
    _resolve_batch_year,
    _serialize_batch_usage,
    add_card_batch,
    check_card_overlap,
    create_card_lot_from_registry,
    delete_org_card_lot,
    export_card_lot_registry,
    get_card_lot_registry,
    get_org_batches,
    get_organization_card_year_settings,
    increase_card_stock_legacy,
    list_recharge_credits,
    patch_org_card_lot,
    patch_organization_card_year_settings,
    patch_recharge_credit_accounting,
    preview_card_lot_from_registry,
    retry_recharge_credit_allocation,
    set_initial_card_range,
)

from fastapi import APIRouter

from app.routes.super_admin_auth_routes import (
    ChangeSuperAdminPasswordBody,
    LoginBody,
    MfaChallengeBody,
    MfaCodeBody,
    _load_challenge_admin,
    auth_router,
    change_super_admin_password,
    confirm_super_admin_totp,
    list_super_admin_sessions,
    regenerate_super_admin_recovery_codes,
    revoke_other_super_admin_sessions,
    revoke_super_admin_session,
    step_up_super_admin,
    super_admin_login,
    super_admin_logout,
    super_admin_me,
    verify_super_admin_mfa,
)

from app.routes import super_admin_administrators
from app.routes.super_admin_administrators import CreateOrgAdmin, PatchOrgAdmin, _enqueue_org_admin_welcome_invite, create_org_admin, delete_org_admin, list_org_admins, patch_org_admin, reset_org_admin_mfa, restore_org_admin
from app.routes import super_admin_maintenance
from app.routes.super_admin_maintenance import (
    RunMaintenanceBody,
    AnnualCardDeactivationPreviewBody,
    AnnualCardDeactivationExecuteBody,
    RunLowCardsAlertJobBody,
    run_maintenance,
    preview_annual_card_deactivation,
    run_annual_card_deactivation,
    run_low_cards_alerts,
)
from app.routes import super_admin_registration
from app.routes.super_admin_registration import (
    CreateOrganization,
    create_organization,
)
from app.routes import super_admin_email
from app.routes.super_admin_email import (
    TestEmailBody,
    test_email,
)


router = APIRouter(prefix="/api/super-admin")
associations_router = APIRouter(prefix="/api/admin")

router.include_router(super_admin_audit.router)
router.include_router(auth_router)
router.include_router(super_admin_integrations.router)
router.include_router(super_admin_maintenance.router)
router.include_router(super_admin_members.router)
router.include_router(super_admin_administrators.router)
router.include_router(super_admin_registration.router)
associations_router.include_router(super_admin_organizations.associations_router)
router.include_router(super_admin_organizations.router)
router.include_router(super_admin_documents.router)
associations_router.include_router(super_admin_cards.associations_router)
router.include_router(super_admin_cards.router)
router.include_router(super_admin_email.router)
