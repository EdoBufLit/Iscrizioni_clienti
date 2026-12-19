// Extracted from OrgAdminForms.tsx during Phase 5; behavior unchanged.
import type { BookingMappingTarget, EditorTab, PageStyleOption, UserConfirmationEmailDraft } from "./formWorkspaceTypes";
import { decodeField, encodeField, type BuilderField } from "../../../../components/forms/builder/utils";
import type { AssociationForm, AssociationFormField, AssociationFormFieldType, AssociationFormType, AssociationFormVisibility, OrgAdminBookingEventSeries, OrgAdminEmailTemplate } from "../../../../lib/api";

export const inputClass =
  "mt-1 w-full rounded-[1.1rem] border border-neutral-200 bg-white px-3.5 py-2.5 text-sm text-neutral-800 placeholder:text-neutral-400 outline-none transition focus:border-neutral-900/40 focus:ring-2 focus:ring-neutral-900/10";

export const labelClass = "block text-sm font-medium text-neutral-700";

export const BOOKING_BLOCK_MAPPING_VALUE = "__booking_block";

export const editorTabs: Array<{ key: EditorTab; label: string; hint: string }> = [
  { key: "builder", label: "Struttura", hint: "Campi e layout" },
  { key: "design", label: "Stile", hint: "Testi, colori, immagini" },
  { key: "settings", label: "Impostazioni", hint: "Notifiche e accesso" },
  { key: "responses", label: "Risposte", hint: "Invii ricevuti" },
];

export const pageStyleOptions: Array<{
  value: PageStyleOption;
  label: string;
  hint: string;
}> = [
  { value: "editorial", label: "Editorial", hint: "Look premium da pagina evento o richiesta." },
  { value: "minimal", label: "Minimal", hint: "Pulito, leggero e immediato." },
  { value: "spotlight", label: "Spotlight", hint: "Più scenografico, con hero forte." },
];

export const fontPresetOptions: Array<{
  value: "classic" | "modern" | "serif";
  label: string;
  hint: string;
}> = [
  { value: "classic", label: "Classico", hint: "Titoli editoriali e testo morbido." },
  { value: "modern", label: "Moderno", hint: "Sans pulito, piu compatto e operativo." },
  { value: "serif", label: "Elegante", hint: "Serif piu marcato per eventi premium." },
];

export const fieldTypeOptions: Array<{
  value: AssociationFormFieldType;
  label: string;
  icon: string;
  hint: string;
}> = [
  { value: "short_text", label: "Testo breve", icon: "Aa", hint: "Per nome, titolo, codice o risposta corta." },
  { value: "long_text", label: "Testo lungo", icon: "¶", hint: "Per note, richieste o messaggi più lunghi." },
  { value: "email", label: "Email", icon: "@", hint: "Raccoglie email valida e abilita conferme utente." },
  { value: "phone", label: "Telefono", icon: "☎", hint: "Numero di contatto rapido." },
  { value: "number", label: "Numero", icon: "123", hint: "Quantità, posti o valori numerici." },
  { value: "date", label: "Data", icon: "◷", hint: "Per appuntamenti, scadenze o disponibilità." },
  { value: "time", label: "Orario", icon: "00", hint: "Ora e minuti, ad esempio 20:30." },
  { value: "select", label: "Select", icon: "▾", hint: "Una scelta da menu." },
  { value: "radio", label: "Radio", icon: "◉", hint: "Una scelta tra poche opzioni visibili." },
  { value: "checkbox", label: "Checkbox", icon: "☑", hint: "Più opzioni selezionabili." },
  { value: "consent", label: "Consenso", icon: "✓", hint: "Privacy, termini o autorizzazioni." },
];

export // formTypeOptions removed

const bookingMappingTargets: Array<{ key: BookingMappingTarget; label: string; hint: string }> = [
  { key: "customer_name", label: "Nome cliente", hint: "Nome mostrato nella prenotazione." },
  { key: "customer_email", label: "Email cliente", hint: "Serve per conferme e aggiornamenti." },
  { key: "customer_phone", label: "Telefono cliente", hint: "Contatto rapido." },
  { key: "booking_date", label: "Data prenotazione", hint: "Campo data da usare in agenda." },
  { key: "booking_time", label: "Orario prenotazione", hint: "Campo orario della prenotazione." },
  { key: "party_size", label: "Numero persone", hint: "Dimensione gruppo o coperti." },
  { key: "notes", label: "Note", hint: "Richieste speciali o dettagli utili." },
];

export const weekdayLabels = ["Lunedi", "Martedi", "Mercoledi", "Giovedi", "Venerdi", "Sabato", "Domenica"];

export function formatBookingSeriesWhen(series: OrgAdminBookingEventSeries): string {
  if (series.recurrence_type === "weekly" && series.weekday !== null && series.weekday !== undefined) {
    return weekdayLabels[Number(series.weekday)] || `Giorno ${Number(series.weekday) + 1}`;
  }
  if (series.specific_date || series.event_date) {
    const rawDate = series.specific_date || series.event_date || "";
    const parsedDate = new Date(`${rawDate}T00:00:00`);
    if (!Number.isNaN(parsedDate.getTime())) {
      return parsedDate.toLocaleDateString("it-IT", { day: "2-digit", month: "2-digit", year: "numeric" });
    }
    return rawDate;
  }
  return "Regola";
}

export function formatBookingSeriesSlots(series: OrgAdminBookingEventSeries): string {
  if (series.is_closed) return "Chiusura";
  const slots = (series.time_slots || [])
    .map((slot) => String(slot.time || slot.start_time || "").slice(0, 5))
    .filter(Boolean);
  return slots.length ? slots.join(", ") : "Nessuno slot";
}

export const submissionStatusMeta: Record<string, { label: string; className: string }> = {
  pending: { label: "In attesa", className: "bg-amber-50 text-amber-800 ring-1 ring-inset ring-amber-200" },
  confirmed: { label: "Confermata", className: "bg-success-soft text-success ring-1 ring-inset ring-success/30" },
  rejected: { label: "Rigettata", className: "bg-rose-50 text-rose-800 ring-1 ring-inset ring-rose-200" },
};

export function normalizeEditorTab(value: string | null | undefined): EditorTab {
  if (value === "builder" || value === "design" || value === "settings" || value === "responses") {
    return value;
  }
  return "builder";
}

export function submissionStatusLabel(status: string | null | undefined) {
  return submissionStatusMeta[(status || "").toLowerCase()] ?? {
    label: status || "Sconosciuto",
    className: "bg-slate-100 text-slate-700 ring-1 ring-inset ring-slate-200",
  };
}

export function submissionTone(status: string | null | undefined): "success" | "warning" | "danger" | "muted" {
  const normalized = (status || "pending").toLowerCase();
  if (normalized === "confirmed") return "success";
  if (normalized === "rejected") return "danger";
  if (normalized === "pending") return "warning";
  return "muted";
}

export function slugifyKey(value: string): string {
  return value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/_{2,}/g, "_")
    .replace(/^_+|_+$/g, "")
    .slice(0, 64);
}

export function derivePublicSlug(value: string): string {
  return value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/-{2,}/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 80);
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return "-";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "-";
  return date.toLocaleString("it-IT", { dateStyle: "medium", timeStyle: "short" });
}

export function stringifySubmissionValue(value: unknown): string {
  if (Array.isArray(value)) return value.map((item) => stringifySubmissionValue(item)).join(", ");
  if (typeof value === "boolean") return value ? "Si" : "No";
  if (value === null || value === undefined || value === "") return "-";
  if (typeof value === "object") {
    const record = value as Record<string, unknown>;
    const label = record.name || record.filename || record.file_name || record.original_name || record.download_url || record.url;
    if (label) return String(label);
    return JSON.stringify(record);
  }
  return String(value);
}

export function emptyFormDraft() {
  return {
    title: "",
    description: "",
    accent_color: "#2446c7",
    submit_button_text: "Invia richiesta",
    show_logo: true,
    cover_image_url: "",
    page_style: "editorial" as PageStyleOption,
    font_preset: "classic" as "classic" | "modern" | "serif" | string,
    public_slug: "",
    is_active: false,
    visibility: "public" as AssociationFormVisibility,
    success_message: "Richiesta inviata correttamente.",
    notification_email: "",
    allow_multiple_submissions: true,
    form_type: "generic" as AssociationFormType,
    member_booking_visibility: "hidden" as "hidden" | "permanent" | "until",
    member_booking_visible_until: "",
    booking_enabled: false,
    booking_requires_manual_confirmation: true,
    booking_success_message_override: "",
    booking_notification_enabled: true,
    booking_admin_confirmation_email_enabled: true,
    booking_admin_confirmation_email_subject: "",
    booking_admin_confirmation_email_body: "",
    booking_auto_assign_enabled: false,
    booking_field_mapping: {} as Record<string, string>,
    booking_event_date: "",
    booking_event_time: "",
    booking_event_details: "",
    booking_dynamic_events_enabled: false,
    booking_availability_mode: "all" as "all" | "selected" | string,
    booking_event_series_ids: [] as number[],
    survey_post_event_enabled: false,
    survey_post_event_delay_hours: 2,
    survey_post_event_message_template: "",
    notify_admin_on_submit: true,
    send_user_confirmation: true,
    whatsapp_auto_reply_enabled: false,
    whatsapp_auto_reply_template: "",
    whatsapp_confirmation_template: "",
    whatsapp_rejection_template: "",
    admin_notification_template_id: null as number | null,
    user_confirmation_template_id: null as number | null,
    create_internal_request: false,
    create_booking: false,
  };
}

export function createSeededFormDraft(mode: "forms" | "surveys" = "forms") {
  const defaultTitle = mode === "surveys" ? "Nuovo sondaggio" : "Nuovo form";
  return {
    ...emptyFormDraft(),
    title: defaultTitle,
    submit_button_text: mode === "surveys" ? "Invia sondaggio" : "Invia richiesta",
    success_message: mode === "surveys" ? "Grazie, risposta registrata." : "Richiesta inviata correttamente.",
    form_type: mode === "surveys" ? ("survey" as AssociationFormType) : ("generic" as AssociationFormType),
    public_slug: derivePublicSlug(defaultTitle),
  };
}

export function draftFromAssociationForm(form: AssociationForm) {
  return {
    ...emptyFormDraft(),
    title: form.title || "",
    description: form.description || "",
    accent_color: form.accent_color || "#2446c7",
    submit_button_text: form.submit_button_text || "Invia richiesta",
    show_logo: Boolean(form.show_logo),
    cover_image_url: form.cover_image_url || "",
    page_style: (form.page_style as PageStyleOption) || "editorial",
    font_preset: form.font_preset || form.design?.font_preset || "classic",
    public_slug: form.public_slug || "",
    is_active: Boolean(form.is_active),
    visibility: form.visibility,
    success_message: form.success_message || "",
    notification_email: form.notification_email || "",
    allow_multiple_submissions: Boolean(form.allow_multiple_submissions),
    form_type: form.form_type || "generic",
    member_booking_visibility: form.member_booking_visibility || "hidden",
    member_booking_visible_until: form.member_booking_visible_until || "",
    booking_enabled: Boolean(form.booking_enabled || form.create_booking),
    booking_requires_manual_confirmation: Boolean(form.booking_requires_manual_confirmation),
    booking_success_message_override: form.booking_success_message_override || "",
    booking_notification_enabled: Boolean(form.booking_notification_enabled),
    booking_admin_confirmation_email_enabled: form.booking_admin_confirmation_email_enabled !== false,
    booking_admin_confirmation_email_subject: form.booking_admin_confirmation_email_subject || "",
    booking_admin_confirmation_email_body: form.booking_admin_confirmation_email_body || "",
    booking_auto_assign_enabled: Boolean(form.booking_auto_assign_enabled),
    booking_field_mapping: form.booking_field_mapping || {},
    booking_event_date: form.booking_event_date || "",
    booking_event_time: form.booking_event_time || "",
    booking_event_details: form.booking_event_details || "",
    booking_dynamic_events_enabled: Boolean(form.booking_dynamic_events_enabled),
    booking_availability_mode: form.booking_availability_mode || form.actions?.booking_availability_mode || "all",
    booking_event_series_ids: Array.isArray(form.booking_event_series_ids)
      ? form.booking_event_series_ids
      : Array.isArray(form.actions?.booking_event_series_ids)
        ? form.actions.booking_event_series_ids
        : [],
    survey_post_event_enabled: Boolean(form.survey_post_event_enabled),
    survey_post_event_delay_hours: form.survey_post_event_delay_hours || 2,
    survey_post_event_message_template: form.survey_post_event_message_template || "",
    notify_admin_on_submit: Boolean(form.notify_admin_on_submit),
    send_user_confirmation: Boolean(form.send_user_confirmation),
    whatsapp_auto_reply_enabled: Boolean(form.whatsapp_auto_reply_enabled),
    whatsapp_auto_reply_template: form.whatsapp_auto_reply_template || "",
    whatsapp_confirmation_template: form.whatsapp_confirmation_template || "",
    whatsapp_rejection_template: form.whatsapp_rejection_template || "",
    admin_notification_template_id: form.admin_notification_template_id,
    user_confirmation_template_id: form.user_confirmation_template_id,
    create_internal_request: Boolean(form.create_internal_request),
    create_booking: Boolean(form.create_booking),
  };
}

export function serializeFormDraft(value: ReturnType<typeof emptyFormDraft>) {
  return JSON.stringify(value);
}

export function serializeBuilderFields(fields: BuilderField[]) {
  return JSON.stringify(
    fields.map((field, index) => ({
      id: field.id > 0 ? field.id : null,
      index,
      type: field.type,
      key: field.key,
      label: field.label,
      placeholder: field.placeholder,
      helpText: field.helpText,
      required: field.required,
      optionsText: field.optionsText,
      width: field.width,
      hideLabel: field.hideLabel,
      surveyKind: field.surveyKind || null,
    })),
  );
}

export function stripHtmlToText(value: string | null | undefined): string {
  return String(value || "")
    .replace(/<br\s*\/?>/gi, "\n")
    .replace(/<\/p>/gi, "\n\n")
    .replace(/<[^>]+>/g, "")
    .replace(/&nbsp;/g, " ")
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .trim();
}

export function defaultUserConfirmationEmailDraft(formTitle: string): UserConfirmationEmailDraft {
  const title = formTitle.trim() || "{{titolo_form}}";
  return {
    id: null,
    sourceTemplateId: null,
    isSystemSource: false,
    name: `${title} - conferma utente`,
    subject: `Conferma invio: ${title}`,
    bodyText:
      "Ciao {{nome_socio}},\n\n" +
      "abbiamo ricevuto la tua richiesta per {{titolo_form}}.\n\n" +
      "Ti ricontatteremo se serviranno altri dettagli.\n\n" +
      "{{nome_associazione}}",
  };
}

export function buildUserConfirmationEmailDraft(
  template: OrgAdminEmailTemplate | null | undefined,
  formTitle: string,
): UserConfirmationEmailDraft {
  if (!template) {
    return defaultUserConfirmationEmailDraft(formTitle);
  }
  const fallback = defaultUserConfirmationEmailDraft(formTitle);
  return {
    id: template.is_system ? null : template.id,
    sourceTemplateId: template.id,
    isSystemSource: Boolean(template.is_system),
    name: template.is_system ? `${formTitle || "Form"} - conferma utente` : template.name,
    subject: template.subject || fallback.subject,
    bodyText: template.body_text || stripHtmlToText(template.compiled_html || template.body_html) || fallback.bodyText,
  };
}

export function emptyFieldDraft(form?: AssociationForm | null, fieldType: AssociationFormFieldType = "short_text") {
  const option = fieldTypeOptions.find((item) => item.value === fieldType);
  const label = option ? option.label : "Nuovo campo";
  return {
    field_key: slugifyKey(label),
    field_type: fieldType,
    label,
    placeholder: "",
    help_text: "",
    is_required: false,
    sort_order: ((form?.fields?.length ?? 0) + 1) * 10,
    options_text: fieldType === "select" || fieldType === "radio" || fieldType === "checkbox" ? "Opzione 1, Opzione 2" : "",
  };
}

export function buildPreviewValues(fields: AssociationFormField[]): Record<string, unknown> {
  const values: Record<string, unknown> = {};
  for (const field of fields) {
    if (field.field_type === "checkbox") values[field.field_key] = [field.options[0]].filter(Boolean);
    else if (field.field_type === "consent") values[field.field_key] = true;
    else if (field.field_type === "select" || field.field_type === "radio") values[field.field_key] = field.options[0] || "";
    else if (field.field_type === "email") values[field.field_key] = "mario@example.com";
    else if (field.field_type === "phone") values[field.field_key] = "+39 333 1234567";
    else if (field.field_type === "date") values[field.field_key] = "2026-03-20";
    else if (field.field_type === "time") values[field.field_key] = "20:30";
    else if (field.field_type === "number") values[field.field_key] = "2";
    else values[field.field_key] = "Anteprima contenuto";
  }
  return values;
}

export function builderFieldToPreviewField(
  field: BuilderField,
  formId: number,
  sortOrder: number,
): AssociationFormField {
  const payload = encodeField(field, sortOrder);
  return {
    id: field.id,
    form_id: formId,
    field_key: payload.field_key || field.key,
    field_type: payload.field_type,
    label: payload.label,
    placeholder: payload.placeholder,
    help_text: payload.help_text,
    is_required: payload.is_required,
    sort_order: payload.sort_order,
    options: (payload.options || "")
      .split(",")
      .map((item) => item.trim())
      .filter(Boolean),
  };
}

export function buildPreviewFields(fields: BuilderField[], formId: number): AssociationFormField[] {
  return fields.map((field, index) => builderFieldToPreviewField(field, formId, (index + 1) * 10));
}

export function decodeBuilderFields(form: AssociationForm | null | undefined): BuilderField[] {
  return [...(form?.fields || [])]
    .sort((left, right) => left.sort_order - right.sort_order)
    .map(decodeField);
}

export function upsertAssociationFormField(
  fields: AssociationFormField[],
  field: AssociationFormField,
): AssociationFormField[] {
  const next = fields.filter((item) => item.id !== field.id && item.field_key !== field.field_key);
  next.push(field);
  return next.sort((left, right) => left.sort_order - right.sort_order);
}

export function removeAssociationFormField(
  fields: AssociationFormField[],
  fieldId: number,
): AssociationFormField[] {
  return fields.filter((item) => item.id !== fieldId);
}

export function buildFieldPayload(draft: ReturnType<typeof emptyFieldDraft>) {
  return {
    field_key: draft.field_key || null,
    field_type: draft.field_type,
    label: draft.label,
    placeholder: draft.placeholder || null,
    help_text: draft.help_text || null,
    is_required: draft.is_required,
    sort_order: Number(draft.sort_order || 0),
    options: draft.options_text || null,
  };
}
