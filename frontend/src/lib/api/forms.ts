// API domain module: forms. Generated from the Phase 4 api.ts surface without semantic changes.
import { normalizeBookingEventSeriesList } from "./bookings";
import type { AssociationBooking, BookingEventSeriesListResponse, PublicBookingAvailableDate, PublicBookingAvailableDatesResponse } from "./bookings";
import type { OrgAdminWhatsAppAutomation } from "./communications";
import { AuthError, fetch, parseApiErrorDetail } from "./http";

export type OrgAdminLinkedFormSummary = {
  id: number;
  title: string;
  public_slug: string;
  public_path: string;
  public_url: string | null;
};

export type AssociationFormVisibility = "public" | "members_only";

export type AssociationFormFieldType =
  | "short_text"
  | "long_text"
  | "email"
  | "phone"
  | "number"
  | "date"
  | "time"
  | "select"
  | "radio"
  | "checkbox"
  | "consent";

export type AssociationFormField = {
  id: number;
  form_id: number;
  field_key: string;
  field_type: AssociationFormFieldType;
  label: string;
  placeholder: string | null;
  help_text: string | null;
  is_required: boolean;
  sort_order: number;
  options: string[];
};

export type AssociationFormActionTemplate = {
  id: number;
  name: string;
  subject: string;
  is_system: boolean;
  is_active: boolean;
};

export type AssociationFormType = "generic" | "booking" | "request" | "survey";

export type AssociationForm = {
  id: number;
  association_id: number;
  title: string;
  description: string | null;
  accent_color: string | null;
  submit_button_text: string | null;
  show_logo: boolean;
  cover_image_url: string | null;
  page_style: string;
  font_preset: string;
  public_slug: string;
  is_active: boolean;
  visibility: AssociationFormVisibility;
  success_message: string | null;
  notification_email: string | null;
  allow_multiple_submissions: boolean;
  form_type: AssociationFormType;
  booking_enabled: boolean;
  member_booking_visibility?: "hidden" | "permanent" | "until";
  member_booking_visible_until?: string | null;
  booking_requires_manual_confirmation: boolean;
  booking_success_message_override: string | null;
  booking_notification_enabled: boolean;
  booking_admin_confirmation_email_enabled: boolean;
  booking_admin_confirmation_email_subject: string | null;
  booking_admin_confirmation_email_body: string | null;
  booking_auto_assign_enabled: boolean;
  booking_field_mapping: Record<string, string>;
  booking_event_date: string | null;
  booking_event_time: string | null;
  booking_event_details: string | null;
  booking_dynamic_events_enabled: boolean;
  booking_availability_mode: "all" | "selected" | string;
  booking_event_series_ids: number[];
  survey_post_event_enabled: boolean;
  survey_post_event_delay_hours: number;
  survey_post_event_message_template: string | null;
  notify_admin_on_submit: boolean;
  send_user_confirmation: boolean;
  whatsapp_auto_reply_enabled: boolean;
  whatsapp_auto_reply_template: string | null;
  whatsapp_confirmation_template: string | null;
  whatsapp_rejection_template: string | null;
  admin_notification_template_id: number | null;
  user_confirmation_template_id: number | null;
  create_internal_request: boolean;
  create_booking: boolean;
  created_by_user_id: number | null;
  created_at: string | null;
  updated_at: string | null;
  field_count: number;
  submission_count: number;
  submission_status_counts: {
    total: number;
    pending: number;
    confirmed: number;
    rejected: number;
  };
  booking_count: number;
  fields: AssociationFormField[];
  whatsapp_automations?: OrgAdminWhatsAppAutomation[];
  public_path?: string;
  design: {
    title: string;
    description: string | null;
    accent_color: string | null;
    submit_button_text: string | null;
    show_logo: boolean;
    cover_image_url: string | null;
    page_style: string;
    font_preset: string;
  };
  actions: {
    save_submission: boolean;
    notify_admin_on_submit: boolean;
    send_user_confirmation: boolean;
    whatsapp_auto_reply_enabled: boolean;
    whatsapp_auto_reply_template: string | null;
    whatsapp_confirmation_template: string | null;
    whatsapp_rejection_template: string | null;
    admin_notification_template: AssociationFormActionTemplate | null;
    user_confirmation_template: AssociationFormActionTemplate | null;
    create_internal_request: boolean;
    create_booking: boolean;
    booking_enabled: boolean;
    member_booking_visibility?: "hidden" | "permanent" | "until";
    member_booking_visible_until?: string | null;
    booking_requires_manual_confirmation: boolean;
    booking_notification_enabled: boolean;
    booking_admin_confirmation_email_enabled: boolean;
    booking_admin_confirmation_email_subject: string | null;
    booking_admin_confirmation_email_body: string | null;
    booking_field_mapping: Record<string, string>;
    booking_event_date: string | null;
    booking_event_time: string | null;
    booking_event_details: string | null;
    booking_dynamic_events_enabled: boolean;
    booking_availability_mode: "all" | "selected" | string;
    booking_event_series_ids: number[];
    survey_post_event_enabled: boolean;
    survey_post_event_delay_hours: number;
    survey_post_event_message_template: string | null;
    connected_whatsapp_automations?: OrgAdminWhatsAppAutomation[];
  };
};

export type AssociationFormSummary = Pick<AssociationForm,
  "id" | "title" | "public_slug" | "public_path" | "form_type" | "is_active" | "booking_enabled" | "member_booking_visibility" | "member_booking_visible_until" |
  "created_at" | "updated_at" | "field_count" | "submission_count" | "submission_status_counts" | "booking_count">;

export type FormSubmissionSummary = AssociationForm["submission_status_counts"] & { booking: number };

export type SurveyStatistic = { key: string; label: string; options: string[]; counts: Record<string, number>; total: number; max: number };

export type SurveyStatistics = {
  total: number; ratingAverage: number | null; npsAverage: number | null;
  scaleStats: SurveyStatistic[]; choiceStats: SurveyStatistic[];
  comments: Array<{ key: string; label: string; value: string; submittedAt: string | null }>;
  commentCount: number; responseRateLabel: string;
};

export type AssociationFormSubmission = {
  id: number;
  form_id: number;
  association_id: number;
  submitted_by_user_id: number | null;
  submitted_at: string | null;
  status: string;
  payload_json: Record<string, unknown>;
  reviewed_at: string | null;
  review_reason: string | null;
  reviewed_by: {
    id: number;
    email: string | null;
  } | null;
  available_actions: {
    set_pending: boolean;
    confirm: boolean;
    reject: boolean;
  };
  submitted_by: {
    id: number;
    name: string | null;
    email: string | null;
  } | null;
  booking: {
    id: number;
    status: string;
    customer_name: string;
    booking_date: string | null;
    booking_time: string | null;
    party_size: number | null;
  } | null;
};

export type PublicAssociationForm = AssociationForm & {
  association: {
    id: number;
    name: string | null;
    slug: string | null;
  };
};

export async function fetchOrgAdminForms(): Promise<{
  items: AssociationForm[];
  total: number;
  field_types: AssociationFormFieldType[];
  visibility_options: AssociationFormVisibility[];
}> {
  const res = await fetch("/api/org-admin/forms");
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento form"));
  return res.json();
}

export async function fetchOrgAdminFormSummaries(): Promise<{
  items: AssociationFormSummary[]; total: number;
  field_types: AssociationFormFieldType[]; visibility_options: AssociationFormVisibility[];
}> {
  const res = await fetch("/api/org-admin/forms/summary");
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento form"));
  return res.json();
}

export async function fetchOrgAdminFormStatistics(formId: number, signal?: AbortSignal): Promise<SurveyStatistics> {
  const res = await fetch(`/api/org-admin/forms/${formId}/statistics`, { signal });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore statistiche sondaggio"));
  return res.json();
}

export async function createOrgAdminForm(data: {
  title: string;
  description?: string | null;
  accent_color?: string | null;
  submit_button_text?: string | null;
  show_logo?: boolean;
  cover_image_url?: string | null;
  page_style?: string | null;
  public_slug?: string | null;
  is_active?: boolean;
  visibility?: AssociationFormVisibility;
  success_message?: string | null;
  notification_email?: string | null;
  allow_multiple_submissions?: boolean;
  form_type?: AssociationFormType;
  booking_enabled?: boolean;
  member_booking_visibility?: "hidden" | "permanent" | "until";
  member_booking_visible_until?: string | null;
  booking_requires_manual_confirmation?: boolean;
  booking_success_message_override?: string | null;
  booking_notification_enabled?: boolean;
  booking_admin_confirmation_email_enabled?: boolean;
  booking_admin_confirmation_email_subject?: string | null;
  booking_admin_confirmation_email_body?: string | null;
  booking_auto_assign_enabled?: boolean;
  booking_field_mapping?: Record<string, string>;
  booking_event_date?: string | null;
  booking_event_time?: string | null;
  booking_event_details?: string | null;
  booking_dynamic_events_enabled?: boolean;
  booking_availability_mode?: "all" | "selected" | string;
  booking_event_series_ids?: number[];
  font_preset?: string | null;
  survey_post_event_enabled?: boolean;
  survey_post_event_delay_hours?: number;
  survey_post_event_message_template?: string | null;
  notify_admin_on_submit?: boolean;
  send_user_confirmation?: boolean;
  whatsapp_auto_reply_enabled?: boolean;
  whatsapp_auto_reply_template?: string | null;
  whatsapp_confirmation_template?: string | null;
  whatsapp_rejection_template?: string | null;
  admin_notification_template_id?: number | null;
  user_confirmation_template_id?: number | null;
  create_internal_request?: boolean;
  create_booking?: boolean;
}): Promise<{ form: AssociationForm }> {
  const res = await fetch("/api/org-admin/forms", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore creazione form"));
  return res.json();
}

export async function fetchOrgAdminForm(formId: number, signal?: AbortSignal): Promise<{ form: AssociationForm }> {
  const res = await fetch(`/api/org-admin/forms/${formId}`, { signal });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento dettaglio form"));
  return res.json();
}

export async function updateOrgAdminForm(
  formId: number,
  data: {
    title: string;
    description?: string | null;
    accent_color?: string | null;
    submit_button_text?: string | null;
    show_logo?: boolean;
    cover_image_url?: string | null;
    page_style?: string | null;
    public_slug?: string | null;
    is_active?: boolean;
  visibility?: AssociationFormVisibility;
  success_message?: string | null;
  notification_email?: string | null;
  allow_multiple_submissions?: boolean;
  form_type?: AssociationFormType;
  booking_enabled?: boolean;
  member_booking_visibility?: "hidden" | "permanent" | "until";
  member_booking_visible_until?: string | null;
  booking_requires_manual_confirmation?: boolean;
  booking_success_message_override?: string | null;
  booking_notification_enabled?: boolean;
  booking_admin_confirmation_email_enabled?: boolean;
  booking_admin_confirmation_email_subject?: string | null;
  booking_admin_confirmation_email_body?: string | null;
  booking_auto_assign_enabled?: boolean;
  booking_field_mapping?: Record<string, string>;
  booking_event_date?: string | null;
  booking_event_time?: string | null;
  booking_event_details?: string | null;
  booking_dynamic_events_enabled?: boolean;
  booking_availability_mode?: "all" | "selected" | string;
  booking_event_series_ids?: number[];
  font_preset?: string | null;
  survey_post_event_enabled?: boolean;
  survey_post_event_delay_hours?: number;
  survey_post_event_message_template?: string | null;
  notify_admin_on_submit?: boolean;
  send_user_confirmation?: boolean;
  whatsapp_auto_reply_enabled?: boolean;
  whatsapp_auto_reply_template?: string | null;
  whatsapp_confirmation_template?: string | null;
  whatsapp_rejection_template?: string | null;
  admin_notification_template_id?: number | null;
  user_confirmation_template_id?: number | null;
  create_internal_request?: boolean;
    create_booking?: boolean;
  },
): Promise<{ form: AssociationForm }> {
  const res = await fetch(`/api/org-admin/forms/${formId}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore aggiornamento form"));
  return res.json();
}

export async function deleteOrgAdminForm(formId: number): Promise<{ ok: boolean }> {
  const res = await fetch(`/api/org-admin/forms/${formId}`, {
    method: "DELETE",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore eliminazione form"));
  return res.json();
}

export async function duplicateOrgAdminForm(
  formId: number,
  data?: { title?: string | null; public_slug?: string | null },
): Promise<{ form: AssociationForm }> {
  const res = await fetch(`/api/org-admin/forms/${formId}/duplicate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data || {}),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore duplicazione form"));
  return res.json();
}

export async function setOrgAdminFormActive(
  formId: number,
  isActive: boolean,
): Promise<{ form: AssociationForm }> {
  const res = await fetch(`/api/org-admin/forms/${formId}/${isActive ? "activate" : "deactivate"}`, {
    method: "POST",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore aggiornamento stato form"));
  return res.json();
}

export async function createOrgAdminFormField(
  formId: number,
  data: {
    field_key?: string | null;
    field_type: AssociationFormFieldType;
    label: string;
    placeholder?: string | null;
    help_text?: string | null;
    is_required?: boolean;
    sort_order?: number;
    options?: string[] | string | null;
  },
): Promise<{ field: AssociationFormField }> {
  const res = await fetch(`/api/org-admin/forms/${formId}/fields`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore creazione campo"));
  return res.json();
}

export async function updateOrgAdminFormField(
  formId: number,
  fieldId: number,
  data: {
    field_key?: string | null;
    field_type: AssociationFormFieldType;
    label: string;
    placeholder?: string | null;
    help_text?: string | null;
    is_required?: boolean;
    sort_order?: number;
    options?: string[] | string | null;
  },
): Promise<{ field: AssociationFormField }> {
  const res = await fetch(`/api/org-admin/forms/${formId}/fields/${fieldId}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore aggiornamento campo"));
  return res.json();
}

export async function deleteOrgAdminFormField(
  formId: number,
  fieldId: number,
): Promise<{ ok: boolean }> {
  const res = await fetch(`/api/org-admin/forms/${formId}/fields/${fieldId}`, {
    method: "DELETE",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore eliminazione campo"));
  return res.json();
}

export async function fetchOrgAdminFormSubmissions(
  formId: number,
  input?: { limit?: number; offset?: number; status?: string; signal?: AbortSignal },
): Promise<{ form: AssociationForm; items: AssociationFormSubmission[]; total: number; summary: FormSubmissionSummary }> {
  const params = new URLSearchParams();
  if (input?.limit != null) params.set("limit", String(input.limit));
  if (input?.offset != null) params.set("offset", String(input.offset));
  if (input?.status) params.set("status", input.status);
  const res = await fetch(`/api/org-admin/forms/${formId}/submissions?${params}`, { signal: input?.signal });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento risposte"));
  return res.json();
}

export async function fetchOrgAdminFormSubmission(
  formId: number,
  submissionId: number,
): Promise<{ submission: AssociationFormSubmission }> {
  const res = await fetch(`/api/org-admin/forms/${formId}/submissions/${submissionId}`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento dettaglio risposta"));
  return res.json();
}

export async function updateOrgAdminFormSubmissionStatus(
  formId: number,
  submissionId: number,
  data: {
    status: "pending" | "confirmed" | "rejected";
    reason?: string | null;
    whatsapp_message?: string | null;
  },
): Promise<{
  submission: AssociationFormSubmission;
  booking: AssociationBooking | null;
  whatsapp_result: {
    sent?: boolean;
    sent_count?: number;
    processed?: number;
    trigger_event?: string | null;
    reason?: string | null;
    error?: string | null;
    status?: string | null;
  };
}> {
  const res = await fetch(`/api/org-admin/forms/${formId}/submissions/${submissionId}/status`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore aggiornamento richiesta"));
  return res.json();
}

export function buildOrgAdminFormSubmissionsExportUrl(formId: number): string {
  return `/api/org-admin/forms/${formId}/submissions/export.csv`;
}

export async function fetchPublicForm(
  orgSlugOrSlug: string,
  slug?: string,
): Promise<{ form: PublicAssociationForm }> {
  const path = slug
    ? `/api/forms/${encodeURIComponent(orgSlugOrSlug)}/${encodeURIComponent(slug)}`
    : `/api/forms/${encodeURIComponent(orgSlugOrSlug)}`;
  const res = await fetch(path);
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento form pubblico"));
  return res.json();
}

export async function fetchPublicFormBookingEvents(
  orgSlugOrSlug: string,
  slugOrDate: string,
  maybeDateOrOptions?: string | { time?: string | null },
  maybeOptions?: { time?: string | null },
): Promise<BookingEventSeriesListResponse> {
  const scoped = typeof maybeDateOrOptions === "string";
  const dateValue = scoped ? maybeDateOrOptions : slugOrDate;
  const timeValue = scoped ? maybeOptions?.time : maybeDateOrOptions?.time;
  const path = scoped
    ? `/api/forms/${encodeURIComponent(orgSlugOrSlug)}/${encodeURIComponent(slugOrDate)}/booking-events`
    : `/api/forms/${encodeURIComponent(orgSlugOrSlug)}/booking-events`;
  const params = new URLSearchParams({ date: dateValue });
  if (timeValue) params.set("time", timeValue);
  const res = await fetch(`${path}?${params.toString()}`);
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento serate prenotabili"));
  return normalizeBookingEventSeriesList(await res.json());
}

export async function fetchPublicFormBookingAvailableDates(
  orgSlugOrSlug: string,
  slugOrOptions?: string | { start?: string | null; days?: number | null },
  maybeOptions?: { start?: string | null; days?: number | null },
): Promise<PublicBookingAvailableDatesResponse> {
  const scoped = typeof slugOrOptions === "string";
  const options = scoped ? maybeOptions : slugOrOptions;
  const path = scoped
    ? `/api/forms/${encodeURIComponent(orgSlugOrSlug)}/${encodeURIComponent(slugOrOptions)}/booking-available-dates`
    : `/api/forms/${encodeURIComponent(orgSlugOrSlug)}/booking-available-dates`;
  const params = new URLSearchParams();
  if (options?.start) params.set("start", options.start);
  if (options?.days) params.set("days", String(options.days));
  const res = await fetch(`${path}${params.toString() ? `?${params.toString()}` : ""}`);
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento giorni disponibili"));
  const payload = await res.json();
  const items = Array.isArray(payload?.items)
    ? payload.items
        .map((item: any) => ({
          date: String(item?.date || ""),
          available_slots: Array.isArray(item?.available_slots)
            ? item.available_slots.map((slot: unknown) => String(slot || "").slice(0, 5)).filter(Boolean)
            : [],
          using_default: Boolean(item?.using_default),
          has_active_rules: Boolean(item?.has_active_rules),
          date_open: item?.date_open !== false,
          date_closed: Boolean(item?.date_closed),
        }))
        .filter((item: PublicBookingAvailableDate) => item.date)
    : [];
  return {
    items,
    start_date: String(payload?.start_date || ""),
    days: Number(payload?.days || items.length || 0),
  };
}

export async function submitPublicForm(
  orgSlugOrSlug: string,
  slugOrPayload: string | Record<string, unknown>,
  maybePayload?: Record<string, unknown>,
): Promise<{
  ok: boolean;
  message: string;
  submission: AssociationFormSubmission;
  booking: AssociationBooking | null;
}> {
  const scoped = typeof slugOrPayload === "string";
  const path = scoped
    ? `/api/forms/${encodeURIComponent(orgSlugOrSlug)}/${encodeURIComponent(slugOrPayload)}/submit`
    : `/api/forms/${encodeURIComponent(orgSlugOrSlug)}/submit`;
  const payload = (scoped ? maybePayload : slugOrPayload) as Record<string, unknown>;
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore invio form"));
  return res.json();
}
