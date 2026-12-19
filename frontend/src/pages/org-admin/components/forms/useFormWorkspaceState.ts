import { useFormSubmissions } from "./useFormSubmissions";
import type {
  EditorTab,
  OrgAdminFormsWorkspaceProps,
  UserConfirmationEmailDraft,
  UserConfirmationPreview,
} from "./formWorkspaceTypes";
import { defaultUserConfirmationEmailDraft, emptyFormDraft } from "./formWorkspaceUtils";
import { type BuilderField } from "../../../../components/forms/builder/utils";
import { useToast } from "../../../../components/ui/ToastProvider";
import { useMediaQuery } from "../../../../hooks/useMediaQuery";
import {
  type AssociationForm,
  type AssociationFormSummary,
  type OrgAdminBookingEventSeries,
  type OrgAdminEmailTemplate,
} from "../../../../lib/api";
import { useOrgAdmin } from "../../OrgAdminLayout";
import { useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
const EMPTY_TEMPLATES: OrgAdminEmailTemplate[] = [];

function useFormPreviewState() {
  const [realPreviewOpen, setRealPreviewOpen] = useState(false);
  const [previewMode, setPreviewMode] = useState<"desktop" | "mobile">("desktop");
  return { realPreviewOpen, setRealPreviewOpen, previewMode, setPreviewMode };
}

function useFormCardState() {
  const [deleteFormOpen, setDeleteFormOpen] = useState(false);
  const [deleteTargetForm, setDeleteTargetForm] = useState<{ id: number; title: string } | null>(null);
  const [deleteActionState, setDeleteActionState] = useState<"idle" | "loading" | "success" | "error">("idle");
  const [openCardMenuId, setOpenCardMenuId] = useState<number | null>(null);
  const [copiedFormId, setCopiedFormId] = useState<number | null>(null);
  const [busyCardFormId, setBusyCardFormId] = useState<number | null>(null);
  const cardActionLock = useRef(false);
  const deleteFormLock = useRef(false);
  const copyLinkLock = useRef(false);
  const copiedResetTimer = useRef<number | undefined>();
  const cardMenuTriggers = useRef(new Map<number, HTMLButtonElement>());
  return {
    deleteFormOpen,
    setDeleteFormOpen,
    deleteTargetForm,
    setDeleteTargetForm,
    deleteActionState,
    setDeleteActionState,
    openCardMenuId,
    setOpenCardMenuId,
    copiedFormId,
    setCopiedFormId,
    busyCardFormId,
    setBusyCardFormId,
    cardActionLock,
    deleteFormLock,
    copyLinkLock,
    copiedResetTimer,
    cardMenuTriggers,
  };
}

function useConfirmationEmailState() {
  const [userEmailDraft, setUserEmailDraft] = useState<UserConfirmationEmailDraft>(() =>
    defaultUserConfirmationEmailDraft(""),
  );
  const [userEmailPreview, setUserEmailPreview] = useState<UserConfirmationPreview | null>(null);
  const [userEmailPreviewLoading, setUserEmailPreviewLoading] = useState(false);
  const [savingUserEmailTemplate, setSavingUserEmailTemplate] = useState(false);
  return {
    userEmailDraft,
    setUserEmailDraft,
    userEmailPreview,
    setUserEmailPreview,
    userEmailPreviewLoading,
    setUserEmailPreviewLoading,
    savingUserEmailTemplate,
    setSavingUserEmailTemplate,
  };
}

function useDecisionState() {
  const [submissionActionState, setSubmissionActionState] = useState<"idle" | "loading" | "success" | "error">(
    "idle",
  );
  const [submissionActionError, setSubmissionActionError] = useState<string | null>(null);
  const [confirmActionOpen, setConfirmActionOpen] = useState<false | "confirmed" | "pending">(false);
  const [rejectActionOpen, setRejectActionOpen] = useState(false);
  return {
    submissionActionState,
    setSubmissionActionState,
    submissionActionError,
    setSubmissionActionError,
    confirmActionOpen,
    setConfirmActionOpen,
    rejectActionOpen,
    setRejectActionOpen,
  };
}

export function useFormWorkspaceState({
  embedded = false,
  locked = false,
  lockedMessage = "I Form richiedono il modulo Comunicazioni attivo.",
  availableTemplates = EMPTY_TEMPLATES,
  mode = "forms",
}: OrgAdminFormsWorkspaceProps) {
  const { admin, loading: adminLoading } = useOrgAdmin();
  const { showToast } = useToast();
  const [searchParams, setSearchParams] = useSearchParams();

  const isMobile = useMediaQuery("(max-width: 1023px)");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [forms, setForms] = useState<AssociationFormSummary[]>([]);
  const [localTemplates, setLocalTemplates] = useState<OrgAdminEmailTemplate[]>(availableTemplates);
  const [selectedFormId, setSelectedFormId] = useState<number | null>(null);
  const [isCreatingForm, setIsCreatingForm] = useState(false);
  const [selectedForm, setSelectedForm] = useState<AssociationForm | null>(null);
  const [builderDraftFields, setBuilderDraftFields] = useState<BuilderField[]>([]);
  const [formDraft, setFormDraft] = useState(emptyFormDraft());
  const [savingForm, setSavingForm] = useState(false);
  const [bookingEventSeries, setBookingEventSeries] = useState<OrgAdminBookingEventSeries[]>([]);
  const [bookingEventSeriesLoading, setBookingEventSeriesLoading] = useState(false);
  const [bookingEventSeriesError, setBookingEventSeriesError] = useState("");

  const formPreviewState = useFormPreviewState();
  const formCardState = useFormCardState();
  const [activeTab, setActiveTab] = useState<EditorTab>("builder");
  const confirmationEmailState = useConfirmationEmailState();
  const [submissionPage, setSubmissionPage] = useState(0);
  const formEditorController = useRef<AbortController | null>(null);
  const decisionState = useDecisionState();
  const {
    submissions,
    setSubmissions,
    submissionsLoading,
    submissionTotal,
    submissionSummary,
    surveyStats,
    selectedSubmission,
    setSelectedSubmission,
    loadSubmissions,
    cancelPendingRequests: cancelPendingSubmissionRequests,
    invalidateSubmissionLoad,
    syncSubmissionState,
    openSubmissionDetail,
  } = useFormSubmissions({
    activeTab,
    mode,
    selectedFormId,
    submissionPage,
    setSelectedForm,
    setBuilderDraftFields,
    setForms,
  });

  return {
    embedded,
    locked,
    lockedMessage,
    mode,
    availableTemplates,
    admin,
    adminLoading,
    showToast,
    searchParams,
    setSearchParams,
    isMobile,
    loading,
    error,
    ...formCardState,
    setLoading,
    setError,
    forms,
    setForms,
    localTemplates,
    setLocalTemplates,
    selectedFormId,
    setSelectedFormId,
    isCreatingForm,
    setIsCreatingForm,
    selectedForm,
    setSelectedForm,
    builderDraftFields,
    setBuilderDraftFields,
    formDraft,
    setFormDraft,
    savingForm,
    setSavingForm,
    bookingEventSeries,
    setBookingEventSeries,
    bookingEventSeriesLoading,
    setBookingEventSeriesLoading,
    bookingEventSeriesError,
    setBookingEventSeriesError,
    ...formPreviewState,
    activeTab,
    setActiveTab,
    ...confirmationEmailState,
    submissionPage,
    setSubmissionPage,
    formEditorController,
    ...decisionState,
    submissions,
    setSubmissions,
    submissionsLoading,
    submissionTotal,
    submissionSummary,
    surveyStats,
    selectedSubmission,
    setSelectedSubmission,
    loadSubmissions,
    cancelPendingSubmissionRequests,
    invalidateSubmissionLoad,
    syncSubmissionState,
    openSubmissionDetail,
  };
}
