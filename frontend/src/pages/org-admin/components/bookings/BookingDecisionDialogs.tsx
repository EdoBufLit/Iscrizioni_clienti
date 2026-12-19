import ConfirmModal from "../../../../components/ui/ConfirmModal";
import SubmissionDecisionModal from "../../../../components/ui/SubmissionDecisionModal";
import { DESTRUCTIVE_ACTION_COPY, formatActionObject } from "../../../../lib/statusLabels";
import type { BookingWorkspace } from "./useBookingWorkspace";

export function BookingDecisionDialogs(workspace: BookingWorkspace["dialogs"]) {
  const {
    requestConfirmOpen,
    requestActionState,
    requestActionError,
    setRequestConfirmOpen,
    setRequestActionError,
    handleLinkedRequestDecision,
    requestRejectOpen,
    setRequestRejectOpen,
    deleteTarget,
    saving,
    setDeleteTarget,
    confirmRoomDelete,
    confirmTableDelete,
  } = workspace;
  return (
    <>
      <SubmissionDecisionModal
        open={requestConfirmOpen === "confirmed"}
        mode="confirmed"
        title="Confermare la richiesta collegata?"
        description="La richiesta passa a confermata. Gli eventuali WhatsApp al socio partono solo dalle regole configurate in WhatsApp > Automazioni."
        confirmLabel="Conferma richiesta"
        confirmState={requestActionState}
        error={requestActionError}
        onClose={() => {
          if (requestActionState === "loading") return;
          setRequestConfirmOpen(false);
          setRequestActionError(null);
        }}
        onConfirm={() => void handleLinkedRequestDecision("confirmed")}
      />
      <ConfirmModal
        open={requestConfirmOpen === "pending"}
        title="Riportare la richiesta collegata in attesa?"
        description="La review verra rimossa e la richiesta tornera nello stato pending."
        confirmLabel="Riporta a pending"
        confirmState={requestActionState}
        onClose={() => {
          if (requestActionState === "loading") return;
          setRequestConfirmOpen(false);
          setRequestActionError(null);
        }}
        onConfirm={() => void handleLinkedRequestDecision("pending")}
      />
      <SubmissionDecisionModal
        open={requestRejectOpen}
        mode="rejected"
        title="Rigettare la richiesta collegata?"
        description="Il motivo viene salvato nell'audit. Gli eventuali WhatsApp di rigetto partono solo dalle regole configurate in WhatsApp > Automazioni."
        confirmLabel="Rigetta richiesta"
        confirmState={requestActionState}
        error={requestActionError}
        onClose={() => {
          if (requestActionState === "loading") return;
          setRequestRejectOpen(false);
          setRequestActionError(null);
        }}
        onConfirm={(values) => void handleLinkedRequestDecision("rejected", values.reason)}
      />
      <ConfirmModal
        open={deleteTarget?.type === "room"}
        title={DESTRUCTIVE_ACTION_COPY.deleteRoom.title}
        description="La sala verra rimossa dall'area prenotazioni insieme ai tavoli collegati."
        objectName={formatActionObject(deleteTarget?.name, "Sala selezionata")}
        impact="Controlla di non avere prenotazioni operative collegate prima di procedere."
        confirmLabel={DESTRUCTIVE_ACTION_COPY.deleteRoom.confirmLabel}
        tone="danger"
        confirmState={saving === "room-delete" ? "loading" : "idle"}
        requireCheckbox
        checkboxLabel="Confermo l'eliminazione della sala e dei tavoli collegati"
        onClose={() => {
          if (saving === "room-delete") return;
          setDeleteTarget(null);
        }}
        onConfirm={() => void confirmRoomDelete()}
      />
      <ConfirmModal
        open={deleteTarget?.type === "table"}
        title={DESTRUCTIVE_ACTION_COPY.deleteTable.title}
        description="Il tavolo verra rimosso dalla sala e non sara piu selezionabile sulla mappa."
        objectName={formatActionObject(deleteTarget?.name, "Tavolo selezionato")}
        impact="Le prenotazioni gia salvate manterranno lo storico, ma il tavolo non sara piu assegnabile."
        confirmLabel={DESTRUCTIVE_ACTION_COPY.deleteTable.confirmLabel}
        tone="danger"
        confirmState={saving === "table-delete" ? "loading" : "idle"}
        onClose={() => {
          if (saving === "table-delete") return;
          setDeleteTarget(null);
        }}
        onConfirm={() => void confirmTableDelete()}
      />
    </>
  );
}
