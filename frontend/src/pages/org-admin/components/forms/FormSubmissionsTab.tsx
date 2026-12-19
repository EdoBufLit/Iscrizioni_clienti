import { FormResponsesTab } from "./FormResponsesTab";
import { SurveyResponsesTab } from "./SurveyResponsesTab";
import type { FormWorkspace } from "./useFormWorkspace";

export function FormSubmissionsTab(workspace: FormWorkspace["responses"]) {
  const {
    selectedFormId,
    submissions,
    surveyStats,
    submissionsLoading,
    selectedSubmission,
    openSubmissionDetail,
    selectedSubmissionEntries,
    submissionSummary,
    selectedSubmissionStatus,
    selectedSubmissionAttachmentEntries,
    submissionActionState,
    setSubmissionActionError,
    setConfirmActionOpen,
    setRejectActionOpen,
    submissionTotal,
    submissionPage,
    setSubmissionPage,
    mode,
  } = workspace;
  const surveyResponsesTab = (
    <SurveyResponsesTab
      selectedFormId={selectedFormId}
      submissions={submissions}
      surveyStats={surveyStats}
      submissionsLoading={submissionsLoading}
      selectedSubmission={selectedSubmission}
      openSubmissionDetail={openSubmissionDetail}
      selectedSubmissionEntries={selectedSubmissionEntries}
    />
  );

  const formResponsesTab = (
    <FormResponsesTab
      selectedFormId={selectedFormId}
      submissions={submissions}
      submissionSummary={submissionSummary}
      submissionsLoading={submissionsLoading}
      selectedSubmission={selectedSubmission}
      openSubmissionDetail={openSubmissionDetail}
      selectedSubmissionStatus={selectedSubmissionStatus}
      selectedSubmissionAttachmentEntries={selectedSubmissionAttachmentEntries}
      selectedSubmissionEntries={selectedSubmissionEntries}
      submissionActionState={submissionActionState}
      setSubmissionActionError={setSubmissionActionError}
      setConfirmActionOpen={setConfirmActionOpen}
      setRejectActionOpen={setRejectActionOpen}
    />
  );

  return (
    <>
      <nav className="flex items-center justify-end gap-3" aria-label="Pagine risposte">
        <span className="text-sm">
          {submissionTotal} risposte · pagina {submissionPage + 1}
        </span>
        <button
          type="button"
          className="btn-secondary"
          disabled={submissionsLoading || submissionPage === 0}
          onClick={() => setSubmissionPage((page) => page - 1)}
        >
          Precedente
        </button>
        <button
          type="button"
          className="btn-secondary"
          disabled={submissionsLoading || (submissionPage + 1) * 25 >= submissionTotal}
          onClick={() => setSubmissionPage((page) => page + 1)}
        >
          Successiva
        </button>
      </nav>
      {mode === "surveys" ? surveyResponsesTab : formResponsesTab}
    </>
  );
}
