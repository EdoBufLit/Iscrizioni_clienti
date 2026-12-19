"""Compose Org Admin endpoints in matching order and retain the original imports."""
from app.routes import org_admin_audit
from app.routes.org_admin_audit import (
    get_org_admin_audit_events,
    export_org_admin_audit_events,
)
from app.routes import org_admin_notifications
from app.routes.org_admin_notifications import (
    _serialize_org_admin_notification,
    list_org_admin_notifications,
    get_org_admin_notifications_unread_count,
    mark_org_admin_notification_read,
    delete_org_admin_notification,
    mark_all_org_admin_notifications_read,
)
from app.routes import org_admin_accounting_archive
from app.routes.org_admin_accounting_archive import (
    _ORG_SHARED_DOCUMENT_KINDS,
    _serialize_org_shared_document,
    _serialize_org_admin_accounting_share_link,
    _serialize_org_admin_accounting_document,
    _get_org_admin_accounting_document_or_404,
    CreateAccountingShareLinkBody,
    list_org_shared_documents,
    download_org_shared_document,
    get_org_admin_accounting_archive,
    preview_org_admin_accounting_document,
    download_org_admin_accounting_document,
    create_org_admin_accounting_share_link,
    list_org_admin_accounting_share_links,
    revoke_org_admin_accounting_share_link,
)
from app.routes import org_admin_imports
from app.routes.org_admin_imports import (
    CommitMemberImportBody,
    download_member_import_template,
    list_member_import_batches,
    preview_member_import,
    get_member_import_batch,
    export_member_import_errors,
    commit_member_import_batch,
    rollback_member_import_batch,
)
from app.routes import org_admin_members
from app.routes.org_admin_members import (
    ACCESS_EMAIL_THROTTLE_MINUTES,
    _ALLOWED_MEMBER_PAYMENT_METHODS,
    _parse_optional_birth_date,
    _normalize_member_identity_document_fields,
    _resolve_org_logo_disk_path,
    _resolve_assonam_disk_path,
    _member_card_pdf_bytes,
    _normalize_member_payment_method,
    _serialize_member_payment_method,
    _get_last_access_email_token,
    _document_status_from_statuses,
    _send_member_magic_link,
    CreateMemberBody,
    UpdateMemberProfileBody,
    _get_org_admin_member_or_404,
    _build_org_member_detail_payload,
    list_org_members,
    create_org_member,
    get_member_detail,
    correct_member_membership_type,
    update_member_profile,
    send_member_card_email,
    download_member_card_pdf,
    download_member_document,
    download_document,
    MemberDecisionBody,
    ManualPaymentBody,
    send_member_access,
    send_member_onboarding,
    member_decision,
    create_manual_payment,
    delete_member,
)
from app.routes import org_admin_documents
from app.routes.org_admin_documents import (
    ReviewBody,
    RejectBody,
    _apply_doc_review,
    approve_document,
    reject_document,
    review_document,
    resend_document_correction,
)
from app.routes import org_admin_assets
from app.routes.org_admin_assets import (
    _serialize_card_style,
    _remove_light_logo_background_from_disk,
    _serialize_org_membership_settings,
    upload_statute,
    upload_wallet_assets,
    upload_card_assets,
)
from app.routes import (
    org_admin_communications,
    org_admin_referrals,
    org_admin_forms,
    org_admin_bookings,
)

from app.routes.org_admin_shared import (
    _EMAIL_STR_ADAPTER,
    _get_current_org_admin,
    _normalize_optional_text,
    _normalize_tag_culture,
    _serialize_communications_sender,
    _serialize_org_admin_communications_settings,
    _validate_optional_email,
    logger,
)

from app.routes.org_admin_communications import (
    COMMUNICATIONS_MODULE_LOCKED_MESSAGE,
    CreateCampaignFromTemplateBody,
    CreateEmailCampaignBody,
    CreateEmailTemplateBody,
    DuplicateEmailTemplateBody,
    PutOrgCommunicationSettings,
    RenderEmailTemplatePreviewBody,
    SendCommunicationBuilderTestBody,
    SendOrgCommunicationTestEmailBody,
    UpdateEmailTemplateBody,
    UpsertWhatsAppAutomationBody,
    _campaign_recipient_stats,
    _get_email_template_for_admin,
    _normalize_org_communications_update,
    _normalize_template_name,
    _normalize_template_subject,
    _require_active_communications_module,
    _resolve_email_builder_bodies,
    _resolve_optional_linked_form_for_admin,
    _resolve_optional_source_template_for_admin,
    _serialize_email_builder_asset,
    _serialize_email_campaign,
    _serialize_email_campaign_recipient,
    _serialize_email_template,
    _serialize_form_summary,
    archive_communication_template,
    create_communication_template,
    create_communications_campaign,
    create_communications_campaign_from_template,
    create_whatsapp_automation,
    delete_communication_asset,
    delete_communication_template,
    delete_communications_campaign,
    delete_whatsapp_automation,
    duplicate_communication_template,
    get_communication_template_detail,
    get_communication_template_variables,
    get_communications_audience_estimate,
    get_communications_campaign_detail,
    get_communications_campaign_recipients,
    get_communications_settings,
    get_communications_usage,
    list_communication_assets,
    list_communication_templates,
    list_communications_campaigns,
    list_whatsapp_automations,
    preview_communication_template,
    put_communications_settings,
    search_communications_members,
    send_communications_builder_test,
    send_communications_campaign,
    send_communications_test_email,
    update_communication_template,
    update_communications_campaign,
    update_whatsapp_automation,
    upload_communication_asset,
)

from app.routes.org_admin_referrals import (
    OrgAdminReferralInviteBody,
    REFERRAL_REWARD_OPTIONS,
    _derive_referral_invite_status,
    _draw_referral_reward,
    _is_referral_wheel_enabled,
    _resolve_frontend_base,
    _serialize_org_admin_referral,
    create_referral_invite,
    list_org_referral_invites,
    org_referrals_summary,
    spin_referral_reward,
)

from app.routes.org_admin_forms import (
    CreateAssociationFormBody,
    DuplicateAssociationFormBody,
    UpdateAssociationFormBody,
    UpdateFormSubmissionStatusBody,
    UpsertAssociationFormFieldBody,
    activate_association_form,
    association_form_statistics,
    create_association_form,
    create_association_form_field,
    deactivate_association_form,
    delete_association_form,
    delete_association_form_field,
    duplicate_association_form,
    export_association_form_submissions_csv,
    get_association_form_detail,
    get_association_form_submission_detail,
    list_association_form_submissions,
    list_association_form_summaries,
    list_association_forms,
    update_association_form,
    update_association_form_field,
    update_association_form_submission_status,
)

from app.routes.org_admin_bookings import (
    AssignBookingTableBody,
    CreateManualBookingBody,
    CreateRoomBody,
    CreateRoomTableBody,
    SaveRoomMapBody,
    UpdateBookingPhoneBody,
    UpdateBookingStatusBody,
    UpdateRoomBody,
    UpdateRoomTableBody,
    UpsertBookingEventSeriesBody,
    _apply_booking_event_series_updates,
    _ensure_single_default_booking_event_series,
    _normalize_event_slot_time,
    _replace_booking_event_series_slots,
    _serialize_booking_event_series,
    assign_org_admin_booking,
    create_org_admin_booking_event_series,
    create_org_admin_manual_booking,
    create_org_admin_room,
    create_org_admin_room_table,
    delete_org_admin_booking_event_series,
    delete_org_admin_room,
    delete_org_admin_room_table,
    get_org_admin_booking_detail,
    get_org_admin_room,
    get_org_admin_room_map,
    get_org_admin_room_table,
    list_org_admin_booking_event_series,
    list_org_admin_bookings,
    list_org_admin_room_tables,
    list_org_admin_rooms,
    mark_org_admin_booking_customer_note_read,
    org_admin_bookings_agenda_day,
    org_admin_bookings_agenda_week,
    org_admin_bookings_period_summary,
    patch_org_admin_booking,
    patch_org_admin_booking_phone,
    reject_org_admin_booking_without_message,
    save_org_admin_room_map,
    unassign_org_admin_booking,
    update_org_admin_booking_event_series,
    update_org_admin_room,
    update_org_admin_room_table,
)

from fastapi import APIRouter
from app.models import Organization  # Compatibility for legacy imports.

from app.routes.org_admin_auth import (
    OrgAdminMfaCodeBody,
    OrgAdminMfaSetupEmailCodeBody,
    OrgAdminMfaVerifyBody,
    _ORG_ADMIN_LOGIN_MFA_PURPOSE,
    _begin_org_admin_login_after_first_factor,
    _consume_all_pending_org_admin_login_tokens,
    _generate_org_admin_login_code,
    _hash_email_for_log,
    _mask_org_admin_email,
    _normalize_login_email,
    _normalize_org_admin_login_code,
    _org_admin_login_code_token,
    _require_org_admin_authentication,
    _resolve_org_admin_magic_link_candidate,
    _verify_org_admin_mfa_or_recovery,
    auth_router,
    confirm_org_admin_mfa_setup,
    get_org_admin_security,
    logout,
    me,
    regenerate_org_admin_recovery_codes,
    request_magic_link,
    request_org_admin_mfa_setup_email_code,
    revoke_org_admin_session,
    revoke_other_org_admin_sessions,
    setup_org_admin_mfa,
    verify_magic_code,
    verify_magic_link,
    verify_org_admin_mfa,
    verify_org_admin_mfa_setup_email_code,
)
from app.routes import org_admin_cards
from app.routes.org_admin_cards import (
    CreateCardReplenishmentBody,
    _compute_org_card_stock,
    _batch_enabled_flag,
    _serialize_org_admin_card_lot,
    _serialize_org_admin_card_lot_option,
    card_stock,
    card_movements,
    list_card_replenishments,
    create_card_replenishment,
)
from app.routes import org_admin_organization
from app.routes.org_admin_organization import (
    _serialize_org_admin_organization,
    PatchOrgOrganization,
    PatchOrgMembershipSettings,
    PatchOrgCardStyle,
    get_organization_detail,
    get_org_enrollment_qr,
    get_org_membership_settings,
    patch_org_membership_settings,
    patch_organization,
)
from app.routes import org_admin_metrics
from app.routes.org_admin_metrics import (
    org_metrics,
)
from app.routes import org_admin_exports
from app.routes.org_admin_exports import (
    export_members_csv,
    export_members_xlsx,
)



router = APIRouter(prefix="/api/org-admin")

router.include_router(org_admin_audit.router)
router.include_router(auth_router)
router.include_router(org_admin_notifications.router)
router.include_router(org_admin_organization.router)
router.include_router(org_admin_accounting_archive.router)
router.include_router(org_admin_organization.update_router)
router.include_router(org_admin_communications.router)
router.include_router(org_admin_assets.router)
router.include_router(org_admin_metrics.router)
router.include_router(org_admin_referrals.router)
router.include_router(org_admin_imports.router)
router.include_router(org_admin_members.router)
router.include_router(org_admin_documents.router)
router.include_router(org_admin_exports.router)
router.include_router(org_admin_cards.router)
router.include_router(org_admin_forms.router)
router.include_router(org_admin_bookings.router)
