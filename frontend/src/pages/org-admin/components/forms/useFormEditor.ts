import { useFormBuilderActions } from "./useFormBuilderActions";
import { useFormBookingMapping } from "./useFormBookingMapping";
import {
  buildPreviewFields,
  buildPreviewValues,
  buildUserConfirmationEmailDraft,
  createSeededFormDraft,
  decodeBuilderFields,
  derivePublicSlug,
  draftFromAssociationForm,
  emptyFormDraft,
  serializeBuilderFields,
  serializeFormDraft,
  submissionStatusLabel,
} from "./formWorkspaceUtils";
import { isBookingBlockField } from "../../../../components/forms/builder/utils";
import { useUnsavedChangesGuard } from "../../../../components/ui/UnsavedChangesProvider";
import { previewOrgAdminEmailTemplate } from "../../../../lib/api";
import { useEffect, useMemo } from "react";
import type { useFormWorkspaceState } from "./useFormWorkspaceState";

export function useFormEditor(state: ReturnType<typeof useFormWorkspaceState>) {
  const {
    selectedForm,
    isCreatingForm,
    setFormDraft,
    setBuilderDraftFields,
    setDeleteFormOpen,
    builderDraftFields,
    selectedFormId,
    formDraft,
    bookingEventSeries,
    localTemplates,
    setUserEmailDraft,
    setUserEmailPreview,
    setUserEmailPreviewLoading,
    userEmailDraft,
    selectedSubmission,
    loading,
    savingForm,
    locked,
    activeTab,
    mode,
    showToast,
    setSelectedForm,
    setForms,
    admin,
  } = state;

  useEffect(() => {
    if (!selectedForm) {
      if (!isCreatingForm) {
        setFormDraft(emptyFormDraft());
      }
      setBuilderDraftFields([]);
      return;
    }
    setFormDraft(draftFromAssociationForm(selectedForm));
    setDeleteFormOpen(false);
  }, [isCreatingForm, selectedForm]);

  const previewFields = useMemo(
    () => buildPreviewFields(builderDraftFields, selectedForm?.id ?? selectedFormId ?? 0),
    [builderDraftFields, selectedForm?.id, selectedFormId],
  );
  const sortedFields = useMemo(
    () => [...previewFields].sort((left, right) => left.sort_order - right.sort_order),
    [previewFields],
  );
  const {
    bookingMappingFieldOptions,
    hasBookingBlockField,
    bookingBlockMappingActive,
    bookingSelectableSeries,
    selectedBookingSeriesIds,
    selectedBookingSeriesCount,
    syncBookingFieldMapping,
    toggleBookingSeriesSelection,
    ensureBookingBlockInDraft,
  } = useFormBookingMapping(sortedFields, formDraft, setFormDraft, bookingEventSeries, setBuilderDraftFields);
  const activeTemplates = useMemo(() => localTemplates.filter((item) => item.is_active), [localTemplates]);
  const selectedUserConfirmationTemplate = useMemo(
    () => activeTemplates.find((item) => item.id === formDraft.user_confirmation_template_id) || null,
    [activeTemplates, formDraft.user_confirmation_template_id],
  );
  useEffect(() => {
    setUserEmailDraft(buildUserConfirmationEmailDraft(selectedUserConfirmationTemplate, formDraft.title));
  }, [formDraft.user_confirmation_template_id, selectedUserConfirmationTemplate, selectedForm?.id]);

  useEffect(() => {
    if (!formDraft.send_user_confirmation) {
      setUserEmailPreview(null);
      setUserEmailPreviewLoading(false);
      return;
    }
    const previewDraft = userEmailDraft;
    const timer = window.setTimeout(() => {
      setUserEmailPreviewLoading(true);
      previewOrgAdminEmailTemplate({
        template_id: previewDraft.sourceTemplateId || undefined,
        subject: previewDraft.subject,
        body_text: previewDraft.bodyText,
        body_html: null,
        compiled_html: null,
        linked_form_id: selectedFormId || undefined,
      })
        .then((response) => {
          setUserEmailPreview({
            subject: response.preview.subject,
            bodyHtml: response.preview.body_html,
            bodyText: response.preview.body_text,
          });
        })
        .catch(() => {
          setUserEmailPreview({
            subject: previewDraft.subject,
            bodyHtml: null,
            bodyText: previewDraft.bodyText,
          });
        })
        .finally(() => setUserEmailPreviewLoading(false));
    }, 300);
    return () => window.clearTimeout(timer);
  }, [formDraft.send_user_confirmation, selectedFormId, userEmailDraft]);
  const previewValues = useMemo(() => {
    const values = buildPreviewValues(previewFields);
    if (formDraft.booking_dynamic_events_enabled || previewFields.some((field) => isBookingBlockField(field))) {
      values.__booking_date = "2026-03-20";
      values.__booking_event_time = "20:30";
      values.__booking_event_series_id = "";
    }
    return values;
  }, [formDraft.booking_dynamic_events_enabled, previewFields]);
  const selectedSubmissionEntries = useMemo(() => {
    const fieldMap = new Map((selectedForm?.fields || []).map((field) => [field.field_key, field.label]));
    return Object.entries(selectedSubmission?.payload_json || {}).map(([key, value]) => ({
      key,
      label: fieldMap.get(key) || key,
      value,
    }));
  }, [selectedForm?.fields, selectedSubmission?.payload_json]);
  const selectedSubmissionAttachmentEntries = useMemo(
    () =>
      selectedSubmissionEntries.filter((entry) => {
        const value = entry.value;
        if (typeof value === "string") return /\.(pdf|png|jpe?g|docx?|xlsx?)($|\?)/i.test(value);
        if (Array.isArray(value)) return value.some((item) => typeof item === "object" && item !== null);
        if (typeof value === "object" && value !== null)
          return "name" in value || "filename" in value || "download_url" in value || "url" in value;
        return false;
      }),
    [selectedSubmissionEntries],
  );
  const selectedSubmissionStatus = submissionStatusLabel(selectedSubmission?.status);
  const hasUnsavedFormWorkspaceChanges = useMemo(() => {
    if (loading || savingForm || locked || activeTab === "responses") return false;
    if (isCreatingForm) {
      return (
        serializeFormDraft(formDraft) !== serializeFormDraft(createSeededFormDraft(mode)) ||
        builderDraftFields.length > 0
      );
    }
    if (!selectedForm) return false;
    return (
      serializeFormDraft(formDraft) !== serializeFormDraft(draftFromAssociationForm(selectedForm)) ||
      serializeBuilderFields(builderDraftFields) !== serializeBuilderFields(decodeBuilderFields(selectedForm))
    );
  }, [activeTab, builderDraftFields, formDraft, isCreatingForm, loading, locked, mode, savingForm, selectedForm]);

  useUnsavedChangesGuard({
    when: hasUnsavedFormWorkspaceChanges,
    title: mode === "surveys" ? "Sondaggio non salvato" : "Form non salvato",
    message:
      mode === "surveys"
        ? "Hai modifiche al sondaggio non ancora salvate. Se esci ora, le perderai."
        : "Hai modifiche al form non ancora salvate. Se esci ora, le perderai.",
    blockOnSearchChange: false,
  });

  function syncFormDraft<K extends keyof ReturnType<typeof emptyFormDraft>>(
    key: K,
    value: ReturnType<typeof emptyFormDraft>[K],
  ) {
    setFormDraft((current) => {
      const next = { ...current, [key]: value };
      if (key === "title" && !current.public_slug) {
        next.public_slug = derivePublicSlug(String(value || ""));
      }
      if (key === "booking_enabled") {
        next.create_booking = Boolean(value);
        if (value && next.form_type === "generic") {
          next.form_type = "booking";
        }
      }
      if (key === "form_type" && value === "booking") {
        next.booking_enabled = true;
        next.create_booking = true;
      }
      return next;
    });
  }

  async function copyPublicLink(link: string) {
    if (!link) return;
    try {
      await navigator.clipboard.writeText(link);
      showToast({
        tone: "success",
        title: "Link copiato",
        message: "URL pubblico copiato negli appunti.",
      });
    } catch {
      showToast({
        tone: "error",
        title: "Copia non riuscita",
        message: "Impossibile copiare il link in questo browser.",
      });
    }
  }

  const { handleBuilderSaveField, handleBuilderDeleteField, handleBuilderReorder } = useFormBuilderActions({
    locked,
    selectedFormId,
    selectedForm,
    setSelectedForm,
    setForms,
    setBuilderDraftFields,
  });

  const previewForm = useMemo(
    () => ({
      title: formDraft.title || "Titolo del form pubblico",
      description:
        formDraft.description ||
        "Una breve descrizione aiuta a far capire subito perché qualcuno dovrebbe compilare il form.",
      accent_color: formDraft.accent_color || "#2446c7",
      submit_button_text: formDraft.submit_button_text || "Invia richiesta",
      show_logo: formDraft.show_logo,
      cover_image_url: formDraft.cover_image_url || null,
      page_style: formDraft.page_style,
      font_preset: formDraft.font_preset || "classic",
      visibility: formDraft.visibility,
      is_active: formDraft.is_active,
      booking_dynamic_events_enabled: Boolean(hasBookingBlockField && bookingBlockMappingActive),
      booking_availability_mode: formDraft.booking_availability_mode || "all",
      booking_event_series_ids: formDraft.booking_event_series_ids || [],
      booking_enabled: formDraft.booking_enabled,
      create_booking: formDraft.create_booking,
      form_type: formDraft.form_type,
      fields: previewFields,
      association: {
        name: admin?.organization?.name || "Associazione",
      },
    }),
    [admin?.organization?.name, bookingBlockMappingActive, formDraft, hasBookingBlockField, previewFields],
  );

  return {
    bookingMappingFieldOptions,
    hasBookingBlockField,
    bookingSelectableSeries,
    selectedBookingSeriesIds,
    selectedBookingSeriesCount,
    syncBookingFieldMapping,
    toggleBookingSeriesSelection,
    ensureBookingBlockInDraft,
    activeTemplates,
    previewValues,
    selectedSubmissionEntries,
    selectedSubmissionAttachmentEntries,
    selectedSubmissionStatus,
    syncFormDraft,
    copyPublicLink,
    handleBuilderSaveField,
    handleBuilderDeleteField,
    handleBuilderReorder,
    previewForm,
  };
}
