import { BOOKING_BLOCK_MAPPING_VALUE, buildUserConfirmationEmailDraft } from "./formWorkspaceUtils";
import { encodeField } from "../../../../components/forms/builder/utils";
import {
  createOrgAdminEmailTemplate,
  createOrgAdminForm,
  createOrgAdminFormField,
  updateOrgAdminEmailTemplate,
  updateOrgAdminForm,
} from "../../../../lib/api";
import { FormEvent } from "react";
import type { useFormWorkspaceState } from "./useFormWorkspaceState";
import type { useFormEditor } from "./useFormEditor";
import type { useFormNavigation } from "./useFormNavigation";

export function createFormSaveActions(
  state: ReturnType<typeof useFormWorkspaceState>,
  editor: Pick<
    ReturnType<typeof useFormEditor>,
    "syncFormDraft" | "hasBookingBlockField" | "bookingSelectableSeries"
  >,
  navigation: Pick<ReturnType<typeof useFormNavigation>, "loadForms">,
) {
  const {
    locked,
    showToast,
    lockedMessage,
    userEmailDraft,
    setSavingUserEmailTemplate,
    formDraft,
    selectedFormId,
    setLocalTemplates,
    setUserEmailDraft,
    setActiveTab,
    setSavingForm,
    mode,
    builderDraftFields,
    setIsCreatingForm,
    setSelectedFormId,
    setSelectedForm,
  } = state;
  const { syncFormDraft, hasBookingBlockField, bookingSelectableSeries } = editor;
  const { loadForms } = navigation;

  async function handleSaveUserConfirmationTemplate() {
    if (locked) {
      showToast({ tone: "error", title: "Form bloccati", message: lockedMessage });
      return;
    }
    const subject = userEmailDraft.subject.trim();
    const bodyText = userEmailDraft.bodyText.trim();
    if (!subject || !bodyText) {
      showToast({
        tone: "error",
        title: "Mail incompleta",
        message: "Oggetto e contenuto della conferma utente sono obbligatori.",
      });
      return;
    }

    setSavingUserEmailTemplate(true);
    try {
      const payload = {
        name: userEmailDraft.name.trim() || `${formDraft.title || "Form"} - conferma utente`,
        category: "forms",
        template_type: "generic_notice" as const,
        subject,
        body_text: bodyText,
        body_html: null,
        compiled_html: null,
        mjml_source: null,
        grapesjs_project_json: null,
        channel: "email",
        is_active: true,
        editor_status: "ready" as const,
        linked_form_id: selectedFormId || null,
      };
      const response =
        userEmailDraft.id && !userEmailDraft.isSystemSource
          ? await updateOrgAdminEmailTemplate(userEmailDraft.id, payload)
          : await createOrgAdminEmailTemplate(payload);
      setLocalTemplates((current) => {
        const others = current.filter((item) => item.id !== response.template.id);
        return [...others, response.template].sort((left, right) => left.name.localeCompare(right.name));
      });
      syncFormDraft("user_confirmation_template_id", response.template.id);
      setUserEmailDraft(buildUserConfirmationEmailDraft(response.template, formDraft.title));
      showToast({
        tone: "success",
        title: "Mail conferma salvata",
        message: "Il modello è selezionato per questo form. Salva il form per rendere definitiva l'associazione.",
      });
    } catch (err) {
      showToast({
        tone: "error",
        title: "Mail non salvata",
        message: err instanceof Error ? err.message : "Errore salvataggio modello email.",
      });
    } finally {
      setSavingUserEmailTemplate(false);
    }
  }

  async function handleSaveForm(event?: FormEvent) {
    event?.preventDefault();
    if (locked) {
      showToast({ tone: "error", title: "Form bloccati", message: lockedMessage });
      return;
    }
    const normalizedTitle = formDraft.title.trim();
    if (!normalizedTitle) {
      setActiveTab("design");
      showToast({
        tone: "error",
        title: "Titolo richiesto",
        message: "Inserisci almeno un titolo per creare la pagina modulo.",
      });
      return;
    }
    setSavingForm(true);
    try {
      const bookingEnabled = Boolean(formDraft.booking_enabled || formDraft.create_booking);
      if (
        bookingEnabled &&
        formDraft.member_booking_visibility === "until" &&
        !formDraft.member_booking_visible_until
      ) {
        setActiveTab("settings");
        showToast({
          tone: "error",
          title: "Data richiesta",
          message: "Scegli fino a quando mostrare la prenotazione nell’area socio.",
        });
        return;
      }
      const bookingFieldMapping = { ...(formDraft.booking_field_mapping || {}) };
      const usesBookingBlockMapping =
        bookingFieldMapping.booking_date === BOOKING_BLOCK_MAPPING_VALUE ||
        bookingFieldMapping.booking_time === BOOKING_BLOCK_MAPPING_VALUE;
      const bookingBlockEventsEnabled = Boolean(hasBookingBlockField && usesBookingBlockMapping);
      const bookingAvailabilityMode = formDraft.booking_availability_mode === "selected" ? "selected" : "all";
      const selectableSeriesIds = new Set(bookingSelectableSeries.map((item) => item.id));
      const selectedSeriesIds = (formDraft.booking_event_series_ids || [])
        .map((value) => Number(value))
        .filter((value) => selectableSeriesIds.has(value));
      if (bookingBlockEventsEnabled && bookingAvailabilityMode === "selected" && selectedSeriesIds.length === 0) {
        setActiveTab("settings");
        showToast({
          tone: "error",
          title: "Serate richieste",
          message: "Se scegli solo serate selezionate, seleziona almeno una serata prenotabile.",
        });
        return;
      }
      const payload = {
        ...formDraft,
        title: normalizedTitle,
        description: formDraft.description || null,
        accent_color: formDraft.accent_color || null,
        submit_button_text: formDraft.submit_button_text || null,
        cover_image_url: formDraft.cover_image_url || null,
        font_preset: formDraft.font_preset || "classic",
        public_slug: formDraft.public_slug || null,
        success_message: formDraft.success_message || null,
        notification_email: formDraft.notification_email || null,
        member_booking_visibility: formDraft.member_booking_visibility,
        member_booking_visible_until:
          formDraft.member_booking_visibility === "until" ? formDraft.member_booking_visible_until || null : null,
        booking_enabled: bookingEnabled,
        booking_success_message_override: formDraft.booking_success_message_override || null,
        booking_admin_confirmation_email_enabled: formDraft.booking_admin_confirmation_email_enabled,
        booking_admin_confirmation_email_subject: formDraft.booking_admin_confirmation_email_subject || null,
        booking_admin_confirmation_email_body: formDraft.booking_admin_confirmation_email_body || null,
        booking_auto_assign_enabled: formDraft.booking_auto_assign_enabled,
        booking_field_mapping: bookingFieldMapping,
        booking_event_date: null,
        booking_event_time: null,
        booking_event_details: null,
        booking_dynamic_events_enabled: bookingBlockEventsEnabled,
        booking_availability_mode: bookingBlockEventsEnabled ? bookingAvailabilityMode : "all",
        booking_event_series_ids:
          bookingBlockEventsEnabled && bookingAvailabilityMode === "selected" ? selectedSeriesIds : [],
        form_type: mode === "surveys" ? "survey" : formDraft.form_type,
        survey_post_event_enabled: formDraft.survey_post_event_enabled,
        survey_post_event_delay_hours: formDraft.survey_post_event_delay_hours,
        survey_post_event_message_template: formDraft.survey_post_event_message_template || null,
        admin_notification_template_id: formDraft.admin_notification_template_id || null,
        user_confirmation_template_id: formDraft.user_confirmation_template_id || null,
        whatsapp_auto_reply_enabled: formDraft.whatsapp_auto_reply_enabled,
        whatsapp_auto_reply_template: formDraft.whatsapp_auto_reply_template || null,
        whatsapp_confirmation_template: formDraft.whatsapp_confirmation_template || null,
        whatsapp_rejection_template: formDraft.whatsapp_rejection_template || null,
        create_booking: bookingEnabled,
      };
      const wasCreatingNewForm = !selectedFormId;
      const draftFieldsToPersist = wasCreatingNewForm ? [...builderDraftFields] : [];
      const response = selectedFormId
        ? await updateOrgAdminForm(selectedFormId, payload)
        : await createOrgAdminForm(payload);
      if (wasCreatingNewForm && draftFieldsToPersist.length > 0) {
        for (const [index, builderField] of draftFieldsToPersist.entries()) {
          await createOrgAdminFormField(response.form.id, encodeField(builderField, (index + 1) * 10));
        }
      }
      setIsCreatingForm(false);
      setSelectedFormId(response.form.id);
      setSelectedForm(response.form);
      showToast({
        tone: "success",
        title: selectedFormId ? "Form aggiornato" : "Form creato",
        message: "La pagina pubblica è pronta per essere rifinita e condivisa.",
      });
      await loadForms(response.form.id);
    } catch (err) {
      showToast({
        tone: "error",
        title: "Salvataggio non riuscito",
        message: err instanceof Error ? err.message : "Errore salvataggio form.",
      });
    } finally {
      setSavingForm(false);
    }
  }

  return { handleSaveUserConfirmationTemplate, handleSaveForm };
}
