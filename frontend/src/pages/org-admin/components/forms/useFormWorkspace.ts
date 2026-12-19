import type { OrgAdminFormsWorkspaceProps } from "./formWorkspaceTypes";
import { useEffect } from "react";
import { useFormWorkspaceState } from "./useFormWorkspaceState";
import { useFormNavigation } from "./useFormNavigation";
import { useFormEditor } from "./useFormEditor";
import { createFormSaveActions } from "./createFormSaveActions";
import { useFormCardActions } from "./useFormCardActions";
import { createSubmissionActions } from "./createSubmissionActions";

export function useFormWorkspace(options: OrgAdminFormsWorkspaceProps) {
  const state = useFormWorkspaceState(options);
  const navigation = useFormNavigation(state);
  const editor = useFormEditor(state);
  const save = createFormSaveActions(state, editor, navigation);
  const cards = useFormCardActions(state, navigation);
  const decisions = createSubmissionActions(state);
  const { embedded, locked, loading, adminLoading, searchParams, setSearchParams, mode } = state;
  const { handleCreateNewForm } = navigation;
  useEffect(() => {
    if (!embedded || locked || loading || adminLoading) return;
    if (searchParams.get("mode") !== "create") return;
    handleCreateNewForm();
    const nextParams = new URLSearchParams(searchParams);
    nextParams.delete("mode");
    setSearchParams(nextParams, { replace: true });
  }, [adminLoading, embedded, loading, locked, mode, searchParams, setSearchParams]);

  return {
    page: {
      embedded: state.embedded,
      isEditorOpen: navigation.isEditorOpen,
      error: state.error,
      locked: state.locked,
      lockedMessage: state.lockedMessage,
    },
    catalog: {
      isEditorOpen: navigation.isEditorOpen,
      loading: state.loading,
      adminLoading: state.adminLoading,
      visibleForms: navigation.visibleForms,
      embedded: state.embedded,
      mode: state.mode,
      handleCreateNewForm: navigation.handleCreateNewForm,
      locked: state.locked,
      copiedFormId: state.copiedFormId,
      openCardMenuId: state.openCardMenuId,
      busyCardFormId: state.busyCardFormId,
      cardMenuTriggers: state.cardMenuTriggers,
      setOpenCardMenuId: state.setOpenCardMenuId,
      handleCardDuplicateForm: cards.handleCardDuplicateForm,
      handleCardToggleActive: cards.handleCardToggleActive,
      handleCardRequestDelete: cards.handleCardRequestDelete,
      handleCopyCardLink: cards.handleCopyCardLink,
      openFormEditor: navigation.openFormEditor,
    },
    editorPanel: {
      isEditorOpen: navigation.isEditorOpen,
      resetEditorState: navigation.resetEditorState,
      selectedFormId: state.selectedFormId,
      formDraft: state.formDraft,
      selectedForm: state.selectedForm,
      selectedFormUrl: navigation.selectedFormUrl,
      setRealPreviewOpen: state.setRealPreviewOpen,
      handleSaveForm: save.handleSaveForm,
      savingForm: state.savingForm,
      locked: state.locked,
      showToast: state.showToast,
      isMobile: state.isMobile,
      activeTab: state.activeTab,
      handleEditorTabChange: navigation.handleEditorTabChange,
      handleDeleteForm: cards.handleDeleteForm,
      syncFormDraft: editor.syncFormDraft,
      previewForm: editor.previewForm,
      previewValues: editor.previewValues,
    },
    builder: {
      builderDraftFields: state.builderDraftFields,
      setBuilderDraftFields: state.setBuilderDraftFields,
      handleBuilderSaveField: editor.handleBuilderSaveField,
      handleBuilderDeleteField: editor.handleBuilderDeleteField,
      handleBuilderReorder: editor.handleBuilderReorder,
      locked: state.locked,
      selectedFormId: state.selectedFormId,
      mode: state.mode,
      formDraft: state.formDraft,
    },
    settings: {
      selectedFormUrl: navigation.selectedFormUrl,
      publicUrl: navigation.publicUrl,
      copyPublicLink: editor.copyPublicLink,
      locked: state.locked,
      formDraft: state.formDraft,
      syncFormDraft: editor.syncFormDraft,
      hasBookingBlockField: editor.hasBookingBlockField,
      ensureBookingBlockInDraft: editor.ensureBookingBlockInDraft,
      selectedBookingSeriesCount: editor.selectedBookingSeriesCount,
      bookingSelectableSeries: editor.bookingSelectableSeries,
      bookingEventSeriesLoading: state.bookingEventSeriesLoading,
      bookingEventSeriesError: state.bookingEventSeriesError,
      selectedBookingSeriesIds: editor.selectedBookingSeriesIds,
      toggleBookingSeriesSelection: editor.toggleBookingSeriesSelection,
      bookingMappingFieldOptions: editor.bookingMappingFieldOptions,
      syncBookingFieldMapping: editor.syncBookingFieldMapping,
      mode: state.mode,
      activeTemplates: editor.activeTemplates,
      userEmailDraft: state.userEmailDraft,
      setUserEmailDraft: state.setUserEmailDraft,
      savingUserEmailTemplate: state.savingUserEmailTemplate,
      handleSaveUserConfirmationTemplate: save.handleSaveUserConfirmationTemplate,
      userEmailPreview: state.userEmailPreview,
      userEmailPreviewLoading: state.userEmailPreviewLoading,
      isMobile: state.isMobile,
    },
    responses: {
      selectedFormId: state.selectedFormId,
      submissions: state.submissions,
      surveyStats: state.surveyStats,
      submissionsLoading: state.submissionsLoading,
      selectedSubmission: state.selectedSubmission,
      openSubmissionDetail: state.openSubmissionDetail,
      selectedSubmissionEntries: editor.selectedSubmissionEntries,
      submissionSummary: state.submissionSummary,
      selectedSubmissionStatus: editor.selectedSubmissionStatus,
      selectedSubmissionAttachmentEntries: editor.selectedSubmissionAttachmentEntries,
      submissionActionState: state.submissionActionState,
      setSubmissionActionError: state.setSubmissionActionError,
      setConfirmActionOpen: state.setConfirmActionOpen,
      setRejectActionOpen: state.setRejectActionOpen,
      submissionTotal: state.submissionTotal,
      submissionPage: state.submissionPage,
      setSubmissionPage: state.setSubmissionPage,
      mode: state.mode,
    },
    dialogs: {
      realPreviewOpen: state.realPreviewOpen,
      setRealPreviewOpen: state.setRealPreviewOpen,
      setPreviewMode: state.setPreviewMode,
      previewMode: state.previewMode,
      previewForm: editor.previewForm,
      previewValues: editor.previewValues,
      confirmActionOpen: state.confirmActionOpen,
      submissionActionState: state.submissionActionState,
      submissionActionError: state.submissionActionError,
      setConfirmActionOpen: state.setConfirmActionOpen,
      setSubmissionActionError: state.setSubmissionActionError,
      handleSubmissionDecision: decisions.handleSubmissionDecision,
      rejectActionOpen: state.rejectActionOpen,
      setRejectActionOpen: state.setRejectActionOpen,
      deleteFormOpen: state.deleteFormOpen,
      deleteTargetForm: state.deleteTargetForm,
      selectedForm: state.selectedForm,
      deleteActionState: state.deleteActionState,
      setDeleteFormOpen: state.setDeleteFormOpen,
      setDeleteTargetForm: state.setDeleteTargetForm,
      setDeleteActionState: state.setDeleteActionState,
      restoreCardFocus: cards.restoreCardFocus,
      confirmDeleteForm: cards.confirmDeleteForm,
    },
  };
}

export type FormWorkspace = ReturnType<typeof useFormWorkspace>;
