import { FormPublicCanvas } from "../../../../components/forms/FormPublicCanvas";
import ConfirmModal from "../../../../components/ui/ConfirmModal";
import SubmissionDecisionModal from "../../../../components/ui/SubmissionDecisionModal";
import { DESTRUCTIVE_ACTION_COPY, formatActionObject } from "../../../../lib/statusLabels";
import type { FormWorkspace } from "./useFormWorkspace";

export function FormWorkspaceDialogs(workspace: FormWorkspace["dialogs"]) {
  const {
    realPreviewOpen,
    setRealPreviewOpen,
    setPreviewMode,
    previewMode,
    previewForm,
    previewValues,
    confirmActionOpen,
    submissionActionState,
    submissionActionError,
    setConfirmActionOpen,
    setSubmissionActionError,
    handleSubmissionDecision,
    rejectActionOpen,
    setRejectActionOpen,
    deleteFormOpen,
    deleteTargetForm,
    selectedForm,
    deleteActionState,
    setDeleteFormOpen,
    setDeleteTargetForm,
    setDeleteActionState,
    restoreCardFocus,
    confirmDeleteForm,
  } = workspace;
  return (
    <>
      {/* Real Preview Modal */}
      {realPreviewOpen && (
        <div className="fixed inset-0 z-[100] flex flex-col bg-neutral-900/90 backdrop-blur-sm">
          <div className="flex h-14 shrink-0 items-center justify-between border-b border-white/10 bg-neutral-950 px-4 md:px-6">
            <div className="flex items-center gap-4">
              <button
                type="button"
                className="rounded-lg p-2 text-white/70 hover:bg-white/10 hover:text-white transition"
                onClick={() => setRealPreviewOpen(false)}
                title="Chiudi anteprima"
              >
                <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
              <div className="h-4 w-[1px] bg-white/20"></div>
              <span className="text-xs font-bold uppercase tracking-widest text-white/50">Anteprima Pubblica</span>
            </div>
            <div className="flex items-center gap-1 rounded-lg bg-black/50 p-1 ring-1 ring-white/10">
              <button
                type="button"
                onClick={() => setPreviewMode("desktop")}
                className={`flex items-center gap-2 rounded-md px-3 py-1.5 text-xs font-bold transition-colors ${
                  previewMode === "desktop"
                    ? "bg-white/10 text-white shadow-sm"
                    : "text-white/50 hover:text-white/80"
                }`}
              >
                <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
                  />
                </svg>
                Desktop
              </button>
              <button
                type="button"
                onClick={() => setPreviewMode("mobile")}
                className={`flex items-center gap-2 rounded-md px-3 py-1.5 text-xs font-bold transition-colors ${
                  previewMode === "mobile"
                    ? "bg-white/10 text-white shadow-sm"
                    : "text-white/50 hover:text-white/80"
                }`}
              >
                <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M12 18h.01M8 21h8a2 2 0 002-2V5a2 2 0 00-2-2H8a2 2 0 00-2 2v14a2 2 0 002 2z"
                  />
                </svg>
                Mobile
              </button>
            </div>
            <div className="w-10"></div> {/* Spacer for balance */}
          </div>

          <div className="flex-1 overflow-auto p-4 md:p-8 flex justify-center items-start custom-scrollbar">
            <div
              className={`bg-white rounded-[1.25rem] overflow-hidden shadow-2xl transition-all duration-300 ring-4 ring-white/5 ${previewMode === "mobile" ? "w-[375px] min-h-[812px]" : "w-full max-w-[1440px] min-h-[800px]"}`}
            >
              <FormPublicCanvas form={previewForm} values={previewValues} interactive />
            </div>
          </div>
        </div>
      )}
      <SubmissionDecisionModal
        open={confirmActionOpen === "confirmed"}
        mode="confirmed"
        title="Confermare la richiesta?"
        description="La richiesta passa a confermata. Gli eventuali WhatsApp al socio partono solo dalle regole configurate in WhatsApp > Automazioni."
        confirmLabel="Conferma richiesta"
        confirmState={submissionActionState}
        error={submissionActionError}
        onClose={() => {
          if (submissionActionState === "loading") return;
          setConfirmActionOpen(false);
          setSubmissionActionError(null);
        }}
        onConfirm={() => void handleSubmissionDecision("confirmed")}
      />
      <ConfirmModal
        open={confirmActionOpen === "pending"}
        title="Riportare la richiesta in attesa?"
        description="La review verrà azzerata e la richiesta tornerà nello stato in attesa."
        confirmLabel="Riporta in attesa"
        confirmState={submissionActionState}
        onClose={() => {
          if (submissionActionState === "loading") return;
          setConfirmActionOpen(false);
          setSubmissionActionError(null);
        }}
        onConfirm={() => void handleSubmissionDecision("pending")}
      />
      <SubmissionDecisionModal
        open={rejectActionOpen}
        mode="rejected"
        title="Rigettare la richiesta?"
        description="Il motivo viene salvato nell'audit. Gli eventuali WhatsApp di rigetto partono solo dalle regole configurate in WhatsApp > Automazioni."
        confirmLabel="Rigetta richiesta"
        confirmState={submissionActionState}
        error={submissionActionError}
        onClose={() => {
          if (submissionActionState === "loading") return;
          setRejectActionOpen(false);
          setSubmissionActionError(null);
        }}
        onConfirm={(values) => void handleSubmissionDecision("rejected", values.reason)}
      />
      <ConfirmModal
        open={deleteFormOpen}
        title={DESTRUCTIVE_ACTION_COPY.deleteForm.title}
        description="Il link pubblico verrà chiuso e le risposte non saranno più consultabili da questa pagina."
        objectName={formatActionObject(deleteTargetForm?.title ?? selectedForm?.title, "Modulo selezionato")}
        impact="Usa questa azione solo se il modulo non serve più. L'operazione non è pensata come archiviazione temporanea."
        confirmLabel={DESTRUCTIVE_ACTION_COPY.deleteForm.confirmLabel}
        tone="danger"
        confirmState={deleteActionState}
        requireCheckbox
        checkboxLabel="Confermo l'eliminazione del modulo"
        onClose={() => {
          if (deleteActionState === "loading") return;
          const returnId = deleteTargetForm?.id;
          setDeleteFormOpen(false);
          setDeleteTargetForm(null);
          setDeleteActionState("idle");
          if (returnId) restoreCardFocus(returnId);
        }}
        onConfirm={() => void confirmDeleteForm()}
      />
    </>
  );
}
