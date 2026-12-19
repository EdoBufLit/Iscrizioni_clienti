// API domain module: communications. Generated from the Phase 4 api.ts surface without semantic changes.
import type { OrgAdminLinkedFormSummary } from "./forms";
import { AuthError, fetch, parseApiErrorDetail } from "./http";
import type { OrgAdminMembersResponse } from "./members";
import type { OrgAdminOrganizationDetail } from "./orgAdminOrganization";
import { withSwrCache } from "../swrCache";

export type OrgAdminCommunicationSettings = {
  communications_enabled: boolean;
  whatsapp_enabled?: boolean;
  whatsapp_provider?: string | null;
  whatsapp_evolution_enabled: boolean;
  sender_email_local_part: string | null;
  email_from_name_override: string | null;
  reply_to_email: string | null;
  booking_whatsapp_reminder_enabled: boolean;
  booking_whatsapp_reminder_hours_before: number;
  booking_whatsapp_reminder_template: string | null;
  mail_from_domain: string | null;
  system_email_sender: NonNullable<OrgAdminOrganizationDetail["system_email_sender"]>;
  association_email_sender: NonNullable<OrgAdminOrganizationDetail["association_email_sender"]>;
};

export type OrgAdminCommunicationUsage = {
  period_start: string;
  period_end: string;
  period_label: string;
  included_limit: number;
  used: number;
  extra: number;
  extra_cost_cents: number;
  extra_cost_eur: number;
  unit_extra_cost_cents: number;
};

export type OrgAdminWhatsAppConnectionStatus =
  | "not_connected"
  | "qr_required"
  | "connected"
  | "error";

export type OrgAdminWhatsAppConnection = {
  status: OrgAdminWhatsAppConnectionStatus;
  provider?: string | null;
  provider_instance_id?: string | null;
  provider_configured?: boolean;
  phone_number: string | null;
  profile_name: string | null;
  has_qr: boolean;
  qr_code: string | null;
  last_error: string | null;
  last_healthcheck_at?: string | null;
  updated_at: string | null;
};

export type WhatsAppProviderName = "evolution" | "green_api";

export type SuperAdminWhatsAppProviderSettings = OrgAdminWhatsAppConnection & {
  provider: WhatsAppProviderName | string;
  provider_instance_id: string | null;
  provider_configured: boolean;
  provider_token_configured: boolean;
  webhook_secret_configured: boolean;
  provider_api_url: string | null;
};

export type OrgAdminWhatsAppChat = {
  id: number;
  display_name: string;
  external_chat_id: string;
  last_message_text: string | null;
  last_message_at: string | null;
  unread_count: number;
};

export type OrgAdminWhatsAppMessage = {
  id: number;
  external_message_id: string | null;
  direction: "inbound" | "outbound" | string;
  status: string;
  sender_phone: string | null;
  recipient_phone: string | null;
  text_body: string | null;
  sent_at: string | null;
  delivered_at: string | null;
  read_at: string | null;
  failed_at: string | null;
  created_at: string | null;
  updated_at: string | null;
};

export type OrgAdminWhatsAppOutboundInput = {
  number: string;
  text: string;
  display_name?: string | null;
};

export type OrgAdminWhatsAppDraftChatInput = {
  number: string;
  display_name?: string | null;
};

export type OrgAdminWhatsAppContact = {
  remote_jid: string;
  display_name: string;
  phone_number: string | null;
  profile_pic_url: string | null;
  updated_at: string | null;
};

export type OrgAdminCampaignAudienceType =
  | "active_members"
  | "expired_members"
  | "renewal_due_members";

export type OrgAdminCampaignRecipientMode =
  | "all_members"
  | "selected_members";

export type OrgAdminEmailCtaKind =
  | "none"
  | "form"
  | "document"
  | "renewal"
  | "custom";

export type OrgAdminEmailLayoutKey =
  | "essential"
  | "institutional"
  | "invitation"
  | "renewal"
  | "modern"
  | "elegant"
  | "event"
  | "reminder";

export type OrgAdminEmailFontPreset =
  | "modern_sans"
  | "editorial"
  | "classic";

export type OrgAdminEmailCtaStyle =
  | "solid"
  | "soft"
  | "outline"
  | "shadow";

export type OrgAdminEmailDesign = {
  accent_color: string;
  button_color: string;
  hide_logo: boolean;
  logo_url: string;
  hero_image_url: string;
  email_title: string;
  content_image_url?: string;
  cta_label: string;
  cta_note: string;
  cta_kind: OrgAdminEmailCtaKind;
  cta_url: string;
  layout_key: OrgAdminEmailLayoutKey;
  show_association_name: boolean;
  font_preset: OrgAdminEmailFontPreset;
  cta_style: OrgAdminEmailCtaStyle;
  secondary_image_url: string;
  highlight_title: string;
  highlight_body: string;
  event_details: string;
  signature_name: string;
  signature_role: string;
  final_note: string;
  style_preset?: string;
  button_style?: string;
  hero_kicker?: string;
  hero_title?: string;
  highlight_box?: string;
  signature?: string;
  section_order?: OrgAdminEmailSectionKey[];
};

export type OrgAdminEmailTemplateType =
  | "newsletter"
  | "event"
  | "renewal_reminder"
  | "booking_confirmation"
  | "booking_rejection"
  | "generic_notice";

export type OrgAdminEmailEditorStatus = "draft" | "ready";

export type OrgAdminEmailSectionKey =
  | "hero"
  | "body"
  | "cta"
  | "highlight"
  | "event"
  | "signature"
  | "final_note";

export type OrgAdminEmailCampaign = {
  id: number;
  association_id: number;
  name: string | null;
  source_template_id?: number | null;
  template_type: OrgAdminEmailTemplateType;
  communication_purpose: "promotional" | "service";
  subject: string;
  body_html?: string | null;
  body_text?: string | null;
  compiled_html?: string | null;
  mjml_source?: string | null;
  grapesjs_project_json?: Record<string, unknown> | null;
  audience_type: OrgAdminCampaignAudienceType;
  recipient_mode: OrgAdminCampaignRecipientMode;
  selected_member_ids: number[];
  selected_member_count: number;
  target_summary: string;
  planned_recipient_count: number;
  status: string;
  editor_status: OrgAdminEmailEditorStatus;
  created_at: string | null;
  scheduled_at: string | null;
  sent_at: string | null;
  design: OrgAdminEmailDesign;
  linked_form_id: number | null;
  linked_form: OrgAdminLinkedFormSummary | null;
  source_template?: OrgAdminEmailTemplate | null;
  recipient_count: number;
  recipient_status_counts: {
    queued: number;
    sent: number;
    failed: number;
  };
  created_by: {
    id: number;
    email: string;
  } | null;
};

export type OrgAdminEmailCampaignRecipient = {
  id: number;
  campaign_id: number;
  association_id: number;
  user_id: number | null;
  recipient_email: string;
  recipient_name: string | null;
  provider_message_id: string | null;
  delivery_status: string | null;
  error_message: string | null;
  created_at: string | null;
  sent_at: string | null;
};

export type OrgAdminEmailTemplate = {
  id: number;
  association_id: number | null;
  is_system: boolean;
  name: string;
  category: string | null;
  template_type: OrgAdminEmailTemplateType;
  subject: string;
  body_html?: string | null;
  body_text?: string | null;
  compiled_html?: string | null;
  mjml_source?: string | null;
  grapesjs_project_json?: Record<string, unknown> | null;
  channel: string;
  is_active: boolean;
  editor_status: OrgAdminEmailEditorStatus;
  created_by_user_id: number | null;
  created_at: string | null;
  updated_at: string | null;
  is_editable: boolean;
  is_duplicable: boolean;
  scope: "system" | "association";
  design: OrgAdminEmailDesign;
  linked_form_id: number | null;
  linked_form: OrgAdminLinkedFormSummary | null;
};

export type OrgAdminEmailTemplateVariable = {
  key: string;
  placeholder: string;
  label: string;
  description: string;
  example: string;
};

export type OrgAdminEmailBuilderAsset = {
  id: number;
  association_id: number;
  created_by_user_id: number | null;
  name: string;
  file_name: string;
  mime_type: string;
  size_bytes: number;
  storage_path: string;
  public_url: string;
  created_at: string | null;
  updated_at: string | null;
};

export type OrgAdminWhatsAppAutomation = {
  id: number;
  association_id: number;
  form_id: number | null;
  form: {
    id: number;
    title: string;
    public_slug: string;
    public_path: string;
  } | null;
  name: string;
  source_type: string;
  trigger_event: string;
  recipient_type: string;
  phone_source: string;
  phone_field_key: string | null;
  custom_phone: string | null;
  template_name: string;
  template_body: string;
  is_active: boolean;
  created_by_user_id: number | null;
  created_at: string | null;
  updated_at: string | null;
};

export async function fetchOrgAdminCommunicationSettings(): Promise<OrgAdminCommunicationSettings> {
  return withSwrCache("org-admin:communication-settings", 30_000, async () => {
    const res = await fetch("/api/org-admin/communications/settings");
    if (res.status === 401) throw new AuthError("Not authenticated");
    if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento impostazioni comunicazioni"));
    return res.json();
  });
}

export async function fetchOrgAdminCommunicationUsage(): Promise<OrgAdminCommunicationUsage> {
  const res = await fetch("/api/org-admin/communications/usage");
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento consumo email comunicazioni"));
  return res.json();
}

export async function putOrgAdminCommunicationSettings(data: {
  sender_email_local_part?: string | null;
  email_from_name_override?: string | null;
  reply_to_email?: string | null;
  booking_whatsapp_reminder_enabled?: boolean;
  booking_whatsapp_reminder_hours_before?: number;
  booking_whatsapp_reminder_template?: string | null;
}): Promise<{ ok: boolean; settings: OrgAdminCommunicationSettings }> {
  const res = await fetch("/api/org-admin/communications/settings", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore salvataggio impostazioni comunicazioni"));
  return res.json();
}

export async function sendOrgAdminCommunicationTestEmail(
  toEmail: string,
): Promise<{
  ok: boolean;
  provider_message_id: string;
  message: string;
  sender: OrgAdminCommunicationSettings["association_email_sender"];
}> {
  const res = await fetch("/api/org-admin/communications/test-email", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ to_email: toEmail }),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore invio email di test"));
  return res.json();
}

export async function fetchOrgAdminWhatsAppConnection(signal?: AbortSignal): Promise<OrgAdminWhatsAppConnection> {
  const res = await fetch("/api/org-admin/communications/whatsapp/connection", { signal });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento stato WhatsApp"));
  return res.json();
}

export async function connectOrgAdminWhatsApp(): Promise<{
  ok: boolean;
  connection: OrgAdminWhatsAppConnection;
}> {
  const res = await fetch("/api/org-admin/communications/whatsapp/connect", {
    method: "POST",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore avvio connessione WhatsApp"));
  return res.json();
}

export async function fetchOrgAdminWhatsAppQr(signal?: AbortSignal): Promise<OrgAdminWhatsAppConnection> {
  const res = await fetch("/api/org-admin/communications/whatsapp/qr", { signal });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento QR WhatsApp"));
  return res.json();
}

export async function disconnectOrgAdminWhatsApp(): Promise<{
  ok: boolean;
  connection: OrgAdminWhatsAppConnection;
}> {
  const res = await fetch("/api/org-admin/communications/whatsapp/disconnect", {
    method: "POST",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore disconnessione WhatsApp"));
  return res.json();
}

export async function fetchOrgAdminWhatsAppChats(input?: { limit?: number; offset?: number; q?: string; signal?: AbortSignal }): Promise<{
  items: OrgAdminWhatsAppChat[];
  total: number;
}> {
  const params = new URLSearchParams();
  if (input?.limit != null) params.set("limit", String(input.limit));
  if (input?.offset != null) params.set("offset", String(input.offset));
  if (input?.q) params.set("q", input.q);
  const res = await fetch(`/api/org-admin/communications/whatsapp/chats?${params}`, { signal: input?.signal });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento chat WhatsApp"));
  return res.json();
}

export async function fetchOrgAdminWhatsAppContacts(): Promise<{
  items: OrgAdminWhatsAppContact[];
  total: number;
}> {
  const res = await fetch("/api/org-admin/communications/whatsapp/contacts");
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento contatti WhatsApp"));
  return res.json();
}

export async function fetchOrgAdminWhatsAppMessages(
  chatId: number,
  input?: { limit?: number; offset?: number; signal?: AbortSignal },
): Promise<{
  chat: OrgAdminWhatsAppChat;
  items: OrgAdminWhatsAppMessage[];
  total: number;
}> {
  const params = new URLSearchParams();
  if (input?.limit != null) params.set("limit", String(input.limit));
  if (input?.offset != null) params.set("offset", String(input.offset));
  const res = await fetch(`/api/org-admin/communications/whatsapp/chats/${chatId}/messages?${params}`, { signal: input?.signal });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento messaggi WhatsApp"));
  return res.json();
}

export async function sendOrgAdminWhatsAppMessage(
  chatId: number,
  text: string,
): Promise<{
  ok: boolean;
  message: OrgAdminWhatsAppMessage;
}> {
  const res = await fetch(`/api/org-admin/communications/whatsapp/chats/${chatId}/messages`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore invio messaggio WhatsApp"));
  return res.json();
}

export async function openOrgAdminWhatsAppDraftChat(
  input: OrgAdminWhatsAppDraftChatInput,
): Promise<{
  ok: boolean;
  chat: OrgAdminWhatsAppChat;
}> {
  const res = await fetch("/api/org-admin/communications/whatsapp/draft-chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore apertura chat WhatsApp"));
  return res.json();
}

export async function startOrgAdminWhatsAppChat(
  input: OrgAdminWhatsAppOutboundInput,
): Promise<{
  ok: boolean;
  chat: OrgAdminWhatsAppChat;
  message: OrgAdminWhatsAppMessage;
}> {
  const res = await fetch("/api/org-admin/communications/whatsapp/outbound", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore avvio nuova chat WhatsApp"));
  return res.json();
}

export async function fetchOrgAdminCommunicationAudienceEstimate(
  audienceType: OrgAdminCampaignAudienceType,
  templateType?: OrgAdminEmailTemplateType,
): Promise<{
  audience_type: string;
  count: number;
  template_type: OrgAdminEmailTemplateType;
  communication_purpose: "promotional" | "service";
  available_audiences: string[];
}> {
  const params = new URLSearchParams({ audience_type: audienceType });
  if (templateType) params.set("template_type", templateType);
  const res = await fetch(
    `/api/org-admin/communications/audience-estimate?${params.toString()}`,
  );
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore calcolo audience"));
  return res.json();
}

export async function searchOrgAdminCommunicationMembers(input?: {
  q?: string;
  limit?: number;
}): Promise<OrgAdminMembersResponse> {
  const params = new URLSearchParams();
  if (input?.q?.trim()) params.set("q", input.q.trim());
  if (input?.limit) params.set("limit", String(input.limit));
  const res = await fetch(
    `/api/org-admin/communications/member-search${params.toString() ? `?${params.toString()}` : ""}`,
  );
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore ricerca soci"));
  return res.json();
}

export async function fetchOrgAdminEmailCampaigns(params?: {
  limit?: number;
  offset?: number;
}): Promise<{
  items: OrgAdminEmailCampaign[];
  total: number;
}> {
  const sp = new URLSearchParams();
  if (params?.limit != null) sp.set("limit", String(params.limit));
  if (params?.offset != null) sp.set("offset", String(params.offset));
  const qs = sp.toString();
  const res = await fetch(`/api/org-admin/communications/campaigns${qs ? `?${qs}` : ""}`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento campagne"));
  return res.json();
}

export async function createOrgAdminEmailCampaign(data: {
  name?: string | null;
  subject: string;
  body_html?: string | null;
  body_text?: string | null;
  compiled_html?: string | null;
  mjml_source?: string | null;
  grapesjs_project_json?: Record<string, unknown> | null;
  audience_type: OrgAdminCampaignAudienceType;
  recipient_mode?: OrgAdminCampaignRecipientMode;
  member_ids?: number[];
  scheduled_at?: string | null;
  design?: Partial<OrgAdminEmailDesign> | null;
  linked_form_id?: number | null;
  source_template_id?: number | null;
  template_type?: OrgAdminEmailTemplateType | null;
  editor_status?: OrgAdminEmailEditorStatus | null;
}): Promise<{ ok: boolean; campaign: OrgAdminEmailCampaign }> {
  const res = await fetch("/api/org-admin/communications/campaigns", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore creazione campagna"));
  return res.json();
}

export async function updateOrgAdminEmailCampaign(
  campaignId: number,
  data: {
    name?: string | null;
    subject: string;
    body_html?: string | null;
    body_text?: string | null;
    compiled_html?: string | null;
    mjml_source?: string | null;
    grapesjs_project_json?: Record<string, unknown> | null;
    audience_type: OrgAdminCampaignAudienceType;
    recipient_mode?: OrgAdminCampaignRecipientMode;
    member_ids?: number[];
    scheduled_at?: string | null;
    design?: Partial<OrgAdminEmailDesign> | null;
    linked_form_id?: number | null;
    source_template_id?: number | null;
    template_type?: OrgAdminEmailTemplateType | null;
    editor_status?: OrgAdminEmailEditorStatus | null;
  },
): Promise<{ ok: boolean; campaign: OrgAdminEmailCampaign }> {
  const res = await fetch(`/api/org-admin/communications/campaigns/${campaignId}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore aggiornamento campagna"));
  return res.json();
}

export async function fetchOrgAdminEmailCampaign(
  campaignId: number,
): Promise<{ campaign: OrgAdminEmailCampaign }> {
  const res = await fetch(`/api/org-admin/communications/campaigns/${campaignId}`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento dettaglio campagna"));
  return res.json();
}

export async function deleteOrgAdminEmailCampaign(
  campaignId: number,
): Promise<{ ok: boolean }> {
  const res = await fetch(`/api/org-admin/communications/campaigns/${campaignId}`, {
    method: "DELETE",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore eliminazione campagna"));
  return res.json();
}

export async function sendOrgAdminEmailCampaign(
  campaignId: number,
): Promise<{ ok: boolean; campaign: OrgAdminEmailCampaign; recipient_count: number; message: string }> {
  const res = await fetch(`/api/org-admin/communications/campaigns/${campaignId}/send`, {
    method: "POST",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore invio campagna"));
  return res.json();
}

export async function fetchOrgAdminEmailCampaignRecipients(
  campaignId: number,
): Promise<{ items: OrgAdminEmailCampaignRecipient[]; total: number }> {
  const res = await fetch(`/api/org-admin/communications/campaigns/${campaignId}/recipients`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento destinatari"));
  return res.json();
}

export async function fetchOrgAdminEmailTemplates(input?: {
  scope?: "all" | "system" | "association";
  includeInactive?: boolean;
}): Promise<{ items: OrgAdminEmailTemplate[]; total: number; scope: string }> {
  const params = new URLSearchParams();
  if (input?.scope) params.set("scope", input.scope);
  if (input?.includeInactive) params.set("include_inactive", "true");
  const res = await fetch(`/api/org-admin/communications/templates${params.toString() ? `?${params.toString()}` : ""}`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento template"));
  return res.json();
}

export async function fetchOrgAdminEmailTemplateVariables(): Promise<{
  items: OrgAdminEmailTemplateVariable[];
  fake_context: Record<string, string>;
}> {
  const res = await fetch("/api/org-admin/communications/templates/variables");
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento variabili template"));
  return res.json();
}

export async function fetchOrgAdminEmailTemplate(
  templateId: number,
): Promise<{ template: OrgAdminEmailTemplate }> {
  const res = await fetch(`/api/org-admin/communications/templates/${templateId}`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento template"));
  return res.json();
}

export async function createOrgAdminEmailTemplate(data: {
  name: string;
  category?: string | null;
  template_type?: OrgAdminEmailTemplateType | null;
  subject: string;
  body_html?: string | null;
  body_text?: string | null;
  compiled_html?: string | null;
  mjml_source?: string | null;
  grapesjs_project_json?: Record<string, unknown> | null;
  channel?: string;
  editor_status?: OrgAdminEmailEditorStatus | null;
  design?: Partial<OrgAdminEmailDesign> | null;
  linked_form_id?: number | null;
}): Promise<{ ok: boolean; template: OrgAdminEmailTemplate }> {
  const res = await fetch("/api/org-admin/communications/templates", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore creazione template"));
  return res.json();
}

export async function updateOrgAdminEmailTemplate(
  templateId: number,
  data: {
    name: string;
    category?: string | null;
    template_type?: OrgAdminEmailTemplateType | null;
    subject: string;
    body_html?: string | null;
    body_text?: string | null;
    compiled_html?: string | null;
    mjml_source?: string | null;
    grapesjs_project_json?: Record<string, unknown> | null;
    channel?: string;
    is_active?: boolean;
    editor_status?: OrgAdminEmailEditorStatus | null;
    design?: Partial<OrgAdminEmailDesign> | null;
    linked_form_id?: number | null;
  },
): Promise<{ ok: boolean; template: OrgAdminEmailTemplate }> {
  const res = await fetch(`/api/org-admin/communications/templates/${templateId}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore aggiornamento template"));
  return res.json();
}

export async function duplicateOrgAdminEmailTemplate(
  templateId: number,
  name?: string | null,
): Promise<{ ok: boolean; template: OrgAdminEmailTemplate }> {
  const res = await fetch(`/api/org-admin/communications/templates/${templateId}/duplicate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore duplicazione template"));
  return res.json();
}

export async function deleteOrgAdminEmailTemplate(
  templateId: number,
): Promise<{ ok: boolean }> {
  const res = await fetch(`/api/org-admin/communications/templates/${templateId}`, {
    method: "DELETE",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore eliminazione template"));
  return res.json();
}

export async function archiveOrgAdminEmailTemplate(
  templateId: number,
): Promise<{ ok: boolean; template: OrgAdminEmailTemplate }> {
  const res = await fetch(`/api/org-admin/communications/templates/${templateId}/archive`, {
    method: "POST",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore archiviazione template"));
  return res.json();
}

export async function previewOrgAdminEmailTemplate(data: {
  template_id?: number;
  subject?: string | null;
  body_html?: string | null;
  body_text?: string | null;
  compiled_html?: string | null;
  mjml_source?: string | null;
  grapesjs_project_json?: Record<string, unknown> | null;
  design?: Partial<OrgAdminEmailDesign> | null;
  linked_form_id?: number | null;
}): Promise<{
  preview: {
    subject: string;
    body_html: string | null;
    body_text: string | null;
    compiled_html?: string | null;
  };
  fake_context: Record<string, string>;
}> {
  const res = await fetch("/api/org-admin/communications/templates/preview", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore preview template"));
  return res.json();
}

export async function createOrgAdminEmailCampaignFromTemplate(data: {
  template_id: number;
  name?: string | null;
  subject?: string | null;
  linked_form_id?: number | null;
  audience_type: OrgAdminCampaignAudienceType;
  recipient_mode?: OrgAdminCampaignRecipientMode;
  member_ids?: number[];
  scheduled_at?: string | null;
  design?: Partial<OrgAdminEmailDesign> | null;
}): Promise<{ ok: boolean; campaign: OrgAdminEmailCampaign }> {
  const res = await fetch("/api/org-admin/communications/campaigns/from-template", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore creazione campagna da template"));
  return res.json();
}

export async function sendOrgAdminCommunicationBuilderTestEmail(data: {
  to_email: string;
  subject: string;
  body_html?: string | null;
  body_text?: string | null;
  compiled_html?: string | null;
  design?: Partial<OrgAdminEmailDesign> | null;
  linked_form_id?: number | null;
  message_name?: string | null;
}): Promise<{
  ok: boolean;
  provider_message_id: string;
  message: string;
  preview: {
    subject: string;
    body_html: string | null;
    body_text: string | null;
  };
  sender: OrgAdminCommunicationSettings["association_email_sender"];
}> {
  const res = await fetch("/api/org-admin/communications/campaigns/test-send", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore invio test builder"));
  return res.json();
}

export async function fetchOrgAdminCommunicationAssets(): Promise<{
  items: OrgAdminEmailBuilderAsset[];
  total: number;
}> {
  const res = await fetch("/api/org-admin/communications/assets");
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento asset"));
  return res.json();
}

export async function uploadOrgAdminCommunicationAsset(file: File, name?: string): Promise<{
  ok: boolean;
  asset: OrgAdminEmailBuilderAsset;
}> {
  const body = new FormData();
  body.append("file", file);
  if (name?.trim()) body.append("name", name.trim());
  const res = await fetch("/api/org-admin/communications/assets", {
    method: "POST",
    body,
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore upload asset"));
  return res.json();
}

export async function deleteOrgAdminCommunicationAsset(assetId: number): Promise<{
  ok: boolean;
  deleted_asset_id: number;
}> {
  const res = await fetch(`/api/org-admin/communications/assets/${assetId}`, {
    method: "DELETE",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore eliminazione asset"));
  return res.json();
}

export async function fetchOrgAdminWhatsAppAutomations(
  params?: { formId?: number | null },
): Promise<{
  items: OrgAdminWhatsAppAutomation[];
  total: number;
  phone_source_options: string[];
  recipient_options: string[];
  source_options: string[];
  trigger_options: string[];
}> {
  const search = new URLSearchParams();
  if (params?.formId) search.set("form_id", String(params.formId));
  const res = await fetch(`/api/org-admin/communications/whatsapp/automations${search.toString() ? `?${search.toString()}` : ""}`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento automazioni WhatsApp"));
  return res.json();
}

export async function createOrgAdminWhatsAppAutomation(data: {
  name: string;
  form_id?: number | null;
  source_type?: string;
  trigger_event: string;
  recipient_type: string;
  phone_source: string;
  phone_field_key?: string | null;
  custom_phone?: string | null;
  template_name: string;
  template_body: string;
  is_active: boolean;
}): Promise<{ ok: boolean; automation: OrgAdminWhatsAppAutomation }> {
  const res = await fetch("/api/org-admin/communications/whatsapp/automations", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore creazione automazione WhatsApp"));
  return res.json();
}

export async function updateOrgAdminWhatsAppAutomation(
  automationId: number,
  data: {
    name: string;
    form_id?: number | null;
    source_type?: string;
    trigger_event: string;
    recipient_type: string;
    phone_source: string;
    phone_field_key?: string | null;
    custom_phone?: string | null;
    template_name: string;
    template_body: string;
    is_active: boolean;
  },
): Promise<{ ok: boolean; automation: OrgAdminWhatsAppAutomation }> {
  const res = await fetch(`/api/org-admin/communications/whatsapp/automations/${automationId}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore aggiornamento automazione WhatsApp"));
  return res.json();
}

export async function deleteOrgAdminWhatsAppAutomation(
  automationId: number,
): Promise<{ ok: boolean; deleted_automation_id: number }> {
  const res = await fetch(`/api/org-admin/communications/whatsapp/automations/${automationId}`, {
    method: "DELETE",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore eliminazione automazione WhatsApp"));
  return res.json();
}

export async function resetOrgAdminWhatsApp(): Promise<{
  ok: boolean;
  connection: OrgAdminWhatsAppConnection;
  errors?: string[];
}> {
  const res = await fetch("/api/org-admin/communications/whatsapp/reset", {
    method: "POST",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore reset connessione WhatsApp"));
  return res.json();
}
