import { updateOrgAdminFormSubmissionStatus } from "../../../../lib/api";
import type { useFormWorkspaceState } from "./useFormWorkspaceState";

export function createSubmissionActions(state: ReturnType<typeof useFormWorkspaceState>) {
  const {
    selectedFormId,
    selectedSubmission,
    setSubmissionActionState,
    setSubmissionActionError,
    syncSubmissionState,
    setConfirmActionOpen,
    setRejectActionOpen,
    showToast,
    loadSubmissions,
  } = state;

  async function handleSubmissionDecision(nextStatus: "pending" | "confirmed" | "rejected", reason?: string) {
    if (!selectedFormId || !selectedSubmission) return;
    setSubmissionActionState("loading");
    setSubmissionActionError(null);
    try {
      const response = await updateOrgAdminFormSubmissionStatus(selectedFormId, selectedSubmission.id, {
        status: nextStatus,
        reason: reason?.trim() || null,
        whatsapp_message: null,
      });
      syncSubmissionState(response.submission);
      setSubmissionActionState("success");
      setConfirmActionOpen(false);
      setRejectActionOpen(false);

      let message = "Lo stato della richiesta è stato aggiornato.";
      if (response.whatsapp_result?.sent) {
        message = "Richiesta aggiornata e messaggio WhatsApp inviato automaticamente.";
      } else if (response.whatsapp_result?.error) {
        message = "Richiesta aggiornata, ma il messaggio WhatsApp non ? partito.";
      } else if (response.whatsapp_result?.reason === "missing_phone") {
        message = "Richiesta aggiornata. Nessun WhatsApp inviato: numero non disponibile.";
      }

      showToast({
        tone: response.whatsapp_result?.error ? "info" : "success",
        title:
          nextStatus === "confirmed"
            ? "Richiesta confermata"
            : nextStatus === "rejected"
              ? "Richiesta rigettata"
              : "Richiesta riportata in attesa",
        message,
      });
      void loadSubmissions(selectedFormId);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Errore aggiornamento richiesta.";
      setSubmissionActionError(message);
      setSubmissionActionState("error");
      showToast({
        tone: "error",
        title: "Aggiornamento non riuscito",
        message,
      });
    } finally {
      window.setTimeout(() => setSubmissionActionState("idle"), 1200);
    }
  }

  return { handleSubmissionDecision };
}
