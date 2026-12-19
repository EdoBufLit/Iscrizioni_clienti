import {
  type OrgBatch,
  type SuperAdminMembershipPaymentSettings,
  type SuperAdminWhatsAppProviderSettings,
  type WhatsAppProviderName,
} from "../../../lib/api";

export type ModalFormData = {
  name: string;
  slug: string;
  club_display_name: string;
  whatsapp_e164: string;
  card_email_subject: string;
  card_logo_url: string;
  city: string;
  province: string;
  description_short: string;
  is_active: boolean;
  auto_approve_signup: boolean;
  require_membership_document: boolean;
  adults_only_banner_enabled: boolean;
  custom_membership_types_enabled: boolean;
  accounting_enabled: boolean;
  numbering_mode: "shared_assonam" | "dedicated";
  from_no: string;
  to_no: string;
};

export type BatchEditFormData = {
  status: "active" | "inactive";
  year: string;
  notes: string;
  range_start: string;
  range_end: string;
};

export type MembershipPaymentFormData = {
  payment_provider: "none" | "sumup";
  payment_required_before_card: boolean;
  membership_payment_label: string;
  membership_fee_amount: string;
  membership_fee_currency: string;
  payment_button_label: string;
  sumup_enabled: boolean;
  sumup_api_key: string;
  sumup_api_key_configured: boolean;
  sumup_api_key_last4: string | null;
  sumup_api_key_configured_at: string | null;
  remove_sumup_api_key: boolean;
  show_sumup_api_key: boolean;
};

export type WhatsAppProviderFormData = {
  provider: WhatsAppProviderName;
  provider_instance_id: string;
  provider_api_url: string;
  provider_token: string;
  webhook_secret: string;
  provider_token_configured: boolean;
  webhook_secret_configured: boolean;
  clear_provider_token: boolean;
  clear_webhook_secret: boolean;
  show_provider_token: boolean;
  show_webhook_secret: boolean;
};

export const createInitialFormData = (): ModalFormData => ({
  name: "",
  slug: "",
  club_display_name: "",
  whatsapp_e164: "",
  card_email_subject: "",
  card_logo_url: "",
  city: "",
  province: "",
  description_short: "",
  is_active: true,
  auto_approve_signup: false,
  require_membership_document: false,
  adults_only_banner_enabled: false,
  custom_membership_types_enabled: false,
  accounting_enabled: false,
  numbering_mode: "shared_assonam",
  from_no: "",
  to_no: "",
});

export const createBatchEditFormData = (batch: OrgBatch): BatchEditFormData => ({
  status: batch.is_enabled ? "active" : "inactive",
  year: String(batch.year),
  notes: batch.notes ?? "",
  range_start: String(batch.start_no),
  range_end: String(batch.end_no),
});

export const createInitialMembershipPaymentFormData = (): MembershipPaymentFormData => ({
  payment_provider: "none",
  payment_required_before_card: false,
  membership_payment_label: "",
  membership_fee_amount: "",
  membership_fee_currency: "EUR",
  payment_button_label: "Paga con carta",
  sumup_enabled: false,
  sumup_api_key: "",
  sumup_api_key_configured: false,
  sumup_api_key_last4: null,
  sumup_api_key_configured_at: null,
  remove_sumup_api_key: false,
  show_sumup_api_key: false,
});

export const createInitialWhatsAppProviderFormData = (): WhatsAppProviderFormData => ({
  provider: "green_api",
  provider_instance_id: "",
  provider_api_url: "",
  provider_token: "",
  webhook_secret: "",
  provider_token_configured: false,
  webhook_secret_configured: false,
  clear_provider_token: false,
  clear_webhook_secret: false,
  show_provider_token: false,
  show_webhook_secret: false,
});

export const mapMembershipPaymentSettingsToForm = (
  settings: SuperAdminMembershipPaymentSettings,
): MembershipPaymentFormData => ({
  payment_provider: settings.payment_provider,
  payment_required_before_card: settings.payment_required_before_card,
  membership_payment_label: settings.membership_payment_label ?? "",
  membership_fee_amount: settings.membership_fee_amount != null ? String(settings.membership_fee_amount) : "",
  membership_fee_currency: settings.membership_fee_currency ?? "EUR",
  payment_button_label: settings.payment_button_label ?? "Paga con carta",
  sumup_enabled: settings.sumup_enabled,
  sumup_api_key: "",
  sumup_api_key_configured: settings.sumup_api_key_configured,
  sumup_api_key_last4: settings.sumup_api_key_last4,
  sumup_api_key_configured_at: settings.sumup_api_key_configured_at,
  remove_sumup_api_key: false,
  show_sumup_api_key: false,
});

export const mapWhatsAppProviderSettingsToForm = (
  settings: SuperAdminWhatsAppProviderSettings,
): WhatsAppProviderFormData => ({
  provider: settings.provider === "evolution" ? "evolution" : "green_api",
  provider_instance_id: settings.provider_instance_id ?? "",
  provider_api_url: settings.provider_api_url ?? "",
  provider_token: "",
  webhook_secret: "",
  provider_token_configured: settings.provider_token_configured,
  webhook_secret_configured: settings.webhook_secret_configured,
  clear_provider_token: false,
  clear_webhook_secret: false,
  show_provider_token: false,
  show_webhook_secret: false,
});
