import type { EditorTab } from "./formWorkspaceTypes";
import {
  createSeededFormDraft,
  decodeBuilderFields,
  defaultUserConfirmationEmailDraft,
  derivePublicSlug,
  emptyFormDraft,
  normalizeEditorTab,
} from "./formWorkspaceUtils";
import {
  fetchOrgAdminBookingEventSeries,
  fetchOrgAdminForm,
  fetchOrgAdminFormSummaries,
} from "../../../../lib/api";
import { applySeo } from "../../../../lib/seo";
import { useEffect, useMemo } from "react";
import type { useFormWorkspaceState } from "./useFormWorkspaceState";

export function useFormNavigation(state: ReturnType<typeof useFormWorkspaceState>) {
  const {
    searchParams,
    embedded,
    setLocalTemplates,
    availableTemplates,
    adminLoading,
    admin,
    locked,
    setLoading,
    setForms,
    setIsCreatingForm,
    setSelectedFormId,
    setSelectedForm,
    setBookingEventSeries,
    setBookingEventSeriesError,
    setBookingEventSeriesLoading,
    loading,
    forms,
    selectedFormId,
    activeTab,
    setActiveTab,
    formDraft,
    selectedForm,
    isCreatingForm,
    mode,
    setBuilderDraftFields,
    setFormDraft,
    setDeleteFormOpen,
    setSubmissions,
    setSelectedSubmission,
    setUserEmailDraft,
    setUserEmailPreview,
    setRealPreviewOpen,
    setSearchParams,
    formEditorController,
    cancelPendingSubmissionRequests,
    showToast,
    setSubmissionPage,
    invalidateSubmissionLoad,
    setError,
  } = state;

  const requestedFormId = useMemo(() => {
    const rawValue = searchParams.get("formId");
    if (!rawValue) return null;
    const parsedValue = Number(rawValue);
    return Number.isFinite(parsedValue) && parsedValue > 0 ? parsedValue : null;
  }, [searchParams]);
  const requestedFormTab = useMemo(() => normalizeEditorTab(searchParams.get("formTab")), [searchParams]);

  useEffect(() => {
    if (embedded) return;
    applySeo({
      title: "Form Studio",
      description: "Builder visuale per pagine form pubbliche nell'area org admin.",
      noindex: true,
    });
  }, [embedded]);

  useEffect(() => {
    setLocalTemplates(availableTemplates);
  }, [availableTemplates]);

  useEffect(() => {
    if (adminLoading || !admin) return;
    if (locked) {
      setLoading(false);
      setForms([]);
      setIsCreatingForm(false);
      setSelectedFormId(null);
      setSelectedForm(null);
      return;
    }
    void loadForms();
  }, [adminLoading, admin, locked]);

  useEffect(() => {
    if (adminLoading || !admin || locked) {
      setBookingEventSeries([]);
      setBookingEventSeriesError("");
      setBookingEventSeriesLoading(false);
      return;
    }
    setBookingEventSeriesLoading(true);
    setBookingEventSeriesError("");
    fetchOrgAdminBookingEventSeries()
      .then((response) => {
        setBookingEventSeries(response.items || []);
      })
      .catch((err) => {
        setBookingEventSeries([]);
        setBookingEventSeriesError(err instanceof Error ? err.message : "Errore caricamento serate.");
      })
      .finally(() => setBookingEventSeriesLoading(false));
  }, [adminLoading, admin, locked]);

  useEffect(() => {
    if (adminLoading || loading || locked || !requestedFormId) return;
    if (!forms.some((item) => item.id === requestedFormId)) return;
    if (selectedFormId !== requestedFormId) {
      void openFormEditor(requestedFormId, { initialTab: requestedFormTab, syncQuery: false });
      return;
    }
    if (activeTab !== requestedFormTab) {
      setActiveTab(requestedFormTab);
    }
  }, [activeTab, adminLoading, forms, loading, locked, requestedFormId, requestedFormTab, selectedFormId]);

  const orgSlug = admin?.organization?.slug || "";
  const publicPath = useMemo(() => {
    const slug = formDraft.public_slug || derivePublicSlug(formDraft.title) || selectedForm?.public_slug;
    if (!slug) return "";
    return orgSlug ? `/forms/${orgSlug}/${slug}` : `/forms/${slug}`;
  }, [formDraft.public_slug, formDraft.title, orgSlug, selectedForm?.public_slug]);
  const publicUrl = useMemo(() => {
    if (!publicPath) return "";
    return `${window.location.origin}${publicPath}`;
  }, [publicPath]);
  const selectedFormUrl = useMemo(() => {
    const path = selectedForm?.public_path || publicPath;
    if (!path) return "";
    return `${window.location.origin}${path}`;
  }, [publicPath, selectedForm?.public_path]);
  const isEditorOpen = isCreatingForm || selectedFormId !== null;
  const visibleForms = useMemo(
    () => forms.filter((form) => (mode === "surveys" ? form.form_type === "survey" : form.form_type !== "survey")),
    [forms, mode],
  );
  function resetEditorState() {
    syncWorkspaceQuery({ formId: null, formTab: null });
    setIsCreatingForm(false);
    setSelectedFormId(null);
    setSelectedForm(null);
    setBuilderDraftFields([]);
    setFormDraft(emptyFormDraft());
    setDeleteFormOpen(false);
    setSubmissions([]);
    setSelectedSubmission(null);
    setUserEmailDraft(defaultUserConfirmationEmailDraft(""));
    setUserEmailPreview(null);
    setActiveTab("builder");
    setRealPreviewOpen(false);
  }

  function syncWorkspaceQuery({ formId, formTab }: { formId?: number | null; formTab?: EditorTab | null }) {
    const nextParams = new URLSearchParams(searchParams);
    if (typeof formId === "number" && formId > 0) nextParams.set("formId", String(formId));
    else nextParams.delete("formId");
    if (formTab) nextParams.set("formTab", formTab);
    else nextParams.delete("formTab");
    setSearchParams(nextParams, { replace: true });
  }

  function handleEditorTabChange(nextTab: EditorTab) {
    setActiveTab(nextTab);
    if (selectedFormId) {
      syncWorkspaceQuery({ formId: selectedFormId, formTab: nextTab });
    }
  }

  async function openFormEditor(formId: number, options?: { initialTab?: EditorTab; syncQuery?: boolean }) {
    formEditorController.current?.abort();
    const controller = new AbortController();
    formEditorController.current = controller;
    cancelPendingSubmissionRequests();
    let detail;
    try {
      detail = await fetchOrgAdminForm(formId, controller.signal);
    } catch (reason) {
      if (!controller.signal.aborted)
        showToast({
          tone: "error",
          title: "Form non disponibile",
          message: reason instanceof Error ? reason.message : "Errore caricamento form.",
        });
      return null;
    }
    if (controller.signal.aborted) return null;
    setSubmissionPage(0);
    invalidateSubmissionLoad();
    const initialTab = options?.initialTab ?? "builder";
    setIsCreatingForm(false);
    setSelectedFormId(detail.form.id);
    setSelectedForm(detail.form);
    setBuilderDraftFields(decodeBuilderFields(detail.form));
    setForms((current) => current.map((item) => (item.id === detail.form.id ? detail.form : item)));
    setDeleteFormOpen(false);
    setActiveTab(initialTab);
    if (options?.syncQuery !== false) {
      syncWorkspaceQuery({ formId: detail.form.id, formTab: initialTab });
    }
    return detail.form;
  }

  async function loadForms(nextSelectedId?: number | null) {
    if (locked) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError("");
    try {
      const response = await fetchOrgAdminFormSummaries();
      setForms(response.items);
      if (typeof nextSelectedId === "number") {
        await openFormEditor(nextSelectedId);
      } else if (nextSelectedId === null) {
        resetEditorState();
      } else if (!isEditorOpen && !requestedFormId) {
        resetEditorState();
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Errore caricamento form.");
    } finally {
      setLoading(false);
    }
  }

  function handleCreateNewForm() {
    syncWorkspaceQuery({ formId: null, formTab: null });
    setIsCreatingForm(true);
    setSelectedFormId(null);
    setSelectedForm(null);
    setSubmissions([]);
    setSelectedSubmission(null);
    setDeleteFormOpen(false);
    setActiveTab("design");
    setFormDraft(createSeededFormDraft(mode));
    setBuilderDraftFields([]);
  }

  return {
    orgSlug,
    publicUrl,
    selectedFormUrl,
    isEditorOpen,
    visibleForms,
    resetEditorState,
    handleEditorTabChange,
    openFormEditor,
    loadForms,
    handleCreateNewForm,
  };
}
