import { useEffect, useRef, useState, type Dispatch, type SetStateAction } from "react";
import {
  fetchOrgAdminFormStatistics,
  fetchOrgAdminFormSubmission,
  fetchOrgAdminFormSubmissions,
  type AssociationForm,
  type AssociationFormSubmission,
  type AssociationFormSummary,
  type FormSubmissionSummary,
  type SurveyStatistics,
} from "../../../../lib/api";
import type { BuilderField } from "../../../../components/forms/builder/utils";
import { useToast } from "../../../../components/ui/ToastProvider";
import type { EditorTab, OrgAdminFormsWorkspaceProps } from "./formWorkspaceTypes";
import { decodeBuilderFields } from "./formWorkspaceUtils";

type FormSubmissionsOptions = {
  activeTab: EditorTab;
  mode: NonNullable<OrgAdminFormsWorkspaceProps["mode"]>;
  selectedFormId: number | null;
  submissionPage: number;
  setSelectedForm: Dispatch<SetStateAction<AssociationForm | null>>;
  setBuilderDraftFields: Dispatch<SetStateAction<BuilderField[]>>;
  setForms: Dispatch<SetStateAction<AssociationFormSummary[]>>;
};

const EMPTY_SUMMARY: FormSubmissionSummary = { total: 0, pending: 0, confirmed: 0, rejected: 0, booking: 0 };
const EMPTY_SURVEY_STATS: SurveyStatistics = {
  total: 0,
  ratingAverage: null,
  npsAverage: null,
  scaleStats: [],
  choiceStats: [],
  comments: [],
  commentCount: 0,
  responseRateLabel: "",
};

export function useFormSubmissions({
  activeTab,
  mode,
  selectedFormId,
  submissionPage,
  setSelectedForm,
  setBuilderDraftFields,
  setForms,
}: FormSubmissionsOptions) {
  const { showToast } = useToast();
  const [submissions, setSubmissions] = useState<AssociationFormSubmission[]>([]);
  const [submissionsLoading, setSubmissionsLoading] = useState(false);
  const [submissionTotal, setSubmissionTotal] = useState(0);
  const [submissionSummary, setSubmissionSummary] = useState(EMPTY_SUMMARY);
  const [surveyStats, setSurveyStats] = useState(EMPTY_SURVEY_STATS);
  const [selectedSubmission, setSelectedSubmission] = useState<AssociationFormSubmission | null>(null);
  const submissionsGeneration = useRef(0);
  const submissionsController = useRef<AbortController | null>(null);
  const submissionDetailGeneration = useRef(0);

  function cancelPendingRequests() {
    submissionsController.current?.abort();
    submissionsGeneration.current += 1;
    submissionDetailGeneration.current += 1;
  }

  function invalidateSubmissionLoad() {
    submissionsGeneration.current += 1;
  }

  async function loadSubmissions(formId: number) {
    const generation = ++submissionsGeneration.current;
    submissionsController.current?.abort();
    const controller = new AbortController();
    submissionsController.current = controller;
    setSubmissionsLoading(true);
    try {
      const response = await fetchOrgAdminFormSubmissions(formId, {
        limit: 25,
        offset: submissionPage * 25,
        signal: controller.signal,
      });
      if (generation !== submissionsGeneration.current) return;
      setSubmissionTotal(response.total);
      setSubmissionSummary(response.summary);
      if (mode === "surveys") {
        const statistics = await fetchOrgAdminFormStatistics(formId, controller.signal);
        if (generation !== submissionsGeneration.current) return;
        setSurveyStats(statistics);
      }
      setSubmissions(response.items);
      setSelectedForm(response.form);
      setBuilderDraftFields(decodeBuilderFields(response.form));
      setForms((current) => current.map((item) => (item.id === response.form.id ? response.form : item)));
      if (response.items.length > 0) {
        const preferredSubmission =
          response.items.find((item) => item.id === selectedSubmission?.id) || response.items[0];
        const detail = await fetchOrgAdminFormSubmission(formId, preferredSubmission.id).catch(() => ({
          submission: preferredSubmission,
        }));
        if (generation === submissionsGeneration.current) setSelectedSubmission(detail.submission);
      } else {
        setSelectedSubmission(null);
      }
    } catch (err) {
      if (generation !== submissionsGeneration.current || controller.signal.aborted) return;
      showToast({
        tone: "error",
        title: "Risposte non disponibili",
        message: err instanceof Error ? err.message : "Errore caricamento risposte.",
      });
    } finally {
      if (generation === submissionsGeneration.current) setSubmissionsLoading(false);
    }
  }

  useEffect(() => {
    if (!selectedFormId || activeTab !== "responses") {
      if (!selectedFormId) {
        setSubmissions([]);
        setSelectedSubmission(null);
      }
      return;
    }
    void loadSubmissions(selectedFormId);
    return () => {
      submissionsController.current?.abort();
      submissionsGeneration.current += 1;
      submissionDetailGeneration.current += 1;
    };
  }, [activeTab, selectedFormId, submissionPage]);

  function syncSubmissionState(nextSubmission: AssociationFormSubmission) {
    setSubmissions((current) =>
      current.map((item) => (item.id === nextSubmission.id ? { ...item, ...nextSubmission } : item)),
    );
    setSelectedSubmission(nextSubmission);
  }

  async function openSubmissionDetail(submission: AssociationFormSubmission) {
    if (!selectedFormId) return;
    const generation = ++submissionDetailGeneration.current;
    setSelectedSubmission(submission);
    try {
      const response = await fetchOrgAdminFormSubmission(selectedFormId, submission.id);
      if (generation === submissionDetailGeneration.current) syncSubmissionState(response.submission);
    } catch {
      if (generation === submissionDetailGeneration.current) setSelectedSubmission(submission);
    }
  }

  return {
    submissions,
    setSubmissions,
    submissionsLoading,
    submissionTotal,
    submissionSummary,
    surveyStats,
    selectedSubmission,
    setSelectedSubmission,
    loadSubmissions,
    cancelPendingRequests,
    invalidateSubmissionLoad,
    syncSubmissionState,
    openSubmissionDetail,
  };
}
