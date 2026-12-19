import { useBookingRequestActions } from "./useBookingRequestActions";
import {
  assignOrgAdminBookingTable,
  fetchOrgAdminBooking,
  unassignOrgAdminBookingTable,
  updateOrgAdminFormSubmissionStatus,
  type AssociationBooking,
} from "../../../../lib/api";
import type { useBookingWorkspaceState } from "./useBookingWorkspaceState";
import type { useBookingNavigation } from "./useBookingNavigation";

export function useBookingAssignments(
  state: ReturnType<typeof useBookingWorkspaceState>,
  navigation: Pick<ReturnType<typeof useBookingNavigation>, "syncMapWithBooking">,
) {
  const {
    selectedBookingId,
    selectedBooking,
    selectedRoomId,
    saving,
    mutationLock,
    setSaving,
    setSelectedBooking,
    setListItems,
    setRequestActionError,
    setRequestConfirmOpen,
    setRequestRejectOpen,
    setDayFilter,
    cancelDayRequest,
    loadBookings,
    loadRoomState,
    assignmentRoomId,
    rooms,
    assignmentTables,
    assignmentTableId,
    showToast,
    setAssignmentRoomId,
    setAssignmentTableId,
    setSelectedMapTableId,
    setRequestActionState,
  } = state;
  const { syncMapWithBooking } = navigation;

  const { handleBookingStatus, handleRejectWithoutMessage, handleMarkCustomerNoteRead, handleBookingDetailsSave } =
    useBookingRequestActions({
      selectedBookingId,
      selectedBooking,
      selectedRoomId,
      saving,
      mutationLock,
      setSaving,
      setSelectedBooking,
      setListItems,
      setRequestActionError,
      setRequestConfirmOpen,
      setRequestRejectOpen,
      setDayFilter,
      cancelDayRequest,
      loadBookings,
      loadRoomState,
      syncMapWithBooking,
    });

  // Keep the touched row responsive; a failed refresh must not undo a saved mutation.
  function displayBooking(booking: AssociationBooking) {
    setSelectedBooking((current) => (current?.id === booking.id ? booking : current));
    setListItems((current) => current.map((item) => (item.id === booking.id ? booking : item)));
  }

  async function handleAssignmentSave() {
    if (
      !selectedBookingId ||
      !selectedBooking ||
      !assignmentRoomId ||
      typeof assignmentRoomId !== "number" ||
      mutationLock.current ||
      saving
    )
      return;
    mutationLock.current = true;
    cancelDayRequest();
    const previous = selectedBooking;
    const room = rooms.find((item) => item.id === assignmentRoomId) ?? null;
    const table = assignmentTables.find((item) => item.id === assignmentTableId) ?? null;
    displayBooking({ ...previous, room_id: assignmentRoomId, table_id: table?.id ?? null, room, table });
    setSaving("assignment");
    try {
      const { booking } = await assignOrgAdminBookingTable(previous.id, {
        room_id: assignmentRoomId,
        table_id: typeof assignmentTableId === "number" ? assignmentTableId : null,
      });
      displayBooking(booking);
      void loadBookings();
      void loadRoomState(assignmentRoomId, {
        date: booking.booking_date,
        time: booking.booking_time?.slice(0, 5),
      });
      showToast({
        tone: "success",
        title: "Assegnazione salvata",
        message: "Sala e tavolo collegati alla prenotazione.",
      });
    } catch (err) {
      displayBooking(previous);
      showToast({
        tone: "error",
        title: "Assegnazione non riuscita",
        message: err instanceof Error ? err.message : "Errore assegnazione tavolo.",
      });
    } finally {
      mutationLock.current = false;
      setSaving("");
    }
  }

  async function handleAssignmentClear() {
    if (!selectedBookingId || !selectedBooking || mutationLock.current || saving) return;
    mutationLock.current = true;
    cancelDayRequest();
    const previous = selectedBooking;
    displayBooking({ ...previous, room_id: null, table_id: null, room: null, table: null });
    setSaving("assignment-clear");
    try {
      const { booking } = await unassignOrgAdminBookingTable(previous.id);
      displayBooking(booking);
      setAssignmentRoomId("");
      setAssignmentTableId("");
      setSelectedMapTableId(null);
      void loadBookings();
      if (selectedRoomId) void loadRoomState(selectedRoomId);
      showToast({
        tone: "success",
        title: "Assegnazione rimossa",
        message: "La prenotazione non ha piu sala o tavolo.",
      });
    } catch (err) {
      displayBooking(previous);
      showToast({
        tone: "error",
        title: "Operazione non riuscita",
        message: err instanceof Error ? err.message : "Errore rimozione assegnazione.",
      });
    } finally {
      mutationLock.current = false;
      setSaving("");
    }
  }

  async function handleLinkedRequestDecision(nextStatus: "pending" | "confirmed" | "rejected", reason?: string) {
    if (!selectedBooking?.form_id || !selectedBooking?.submission_id) return;
    if (nextStatus === "confirmed" && !selectedBooking.table_id && rooms.some((room) => room.is_active)) {
      const fallbackRoomId =
        selectedBooking.room_id ?? selectedRoomId ?? rooms.find((room) => room.is_active)?.id ?? "";
      setAssignmentRoomId(fallbackRoomId);
      setRequestConfirmOpen(false);
      showToast({
        tone: "info",
        title: "Assegna prima il tavolo",
        message: "Seleziona un tavolo libero o semi-libero, salva l'assegnazione e poi conferma la richiesta.",
      });
      return;
    }
    setRequestActionState("loading");
    setRequestActionError(null);
    try {
      const response = await updateOrgAdminFormSubmissionStatus(
        selectedBooking.form_id,
        selectedBooking.submission_id,
        {
          status: nextStatus,
          reason: reason?.trim() || null,
          whatsapp_message: null,
        },
      );
      const detail = await fetchOrgAdminBooking(selectedBooking.id);
      setSelectedBooking(detail.booking);
      await loadBookings();
      if (selectedRoomId) {
        await loadRoomState(selectedRoomId);
      }
      setRequestConfirmOpen(false);
      setRequestRejectOpen(false);
      if (nextStatus === "confirmed" && window.matchMedia("(max-width: 720px)").matches) {
        setDayFilter("managed");
        window.requestAnimationFrame(() => {
          document
            .querySelector(`[data-booking-id="${selectedBooking.id}"]`)
            ?.scrollIntoView({ block: "start", behavior: "smooth" });
        });
      } else if (nextStatus === "rejected" && window.matchMedia("(max-width: 720px)").matches) {
        setDayFilter("managed");
      } else if (nextStatus === "pending" && window.matchMedia("(max-width: 720px)").matches) {
        setDayFilter("pending");
      }
      setRequestActionState("success");
      let message = "Dettaglio prenotazione e stato della richiesta aggiornati.";
      if (response.whatsapp_result?.sent) {
        message = "Dettaglio prenotazione aggiornato e messaggio WhatsApp inviato al socio.";
      } else if (response.whatsapp_result?.error) {
        message = "Dettaglio prenotazione aggiornato, ma il messaggio WhatsApp non e partito.";
      } else if (response.whatsapp_result?.reason === "no_automations") {
        message =
          "Dettaglio prenotazione aggiornato. Nessun WhatsApp inviato: manca una regola attiva in WhatsApp > Automazioni per questo form.";
      } else if (response.whatsapp_result?.reason === "connection_unavailable") {
        message =
          "Dettaglio prenotazione aggiornato. Nessun WhatsApp inviato: connessione WhatsApp non disponibile.";
      } else if (response.whatsapp_result?.reason === "missing_phone") {
        message = "Dettaglio prenotazione aggiornato. Nessun WhatsApp inviato: numero non disponibile.";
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
    } catch (err) {
      const message = err instanceof Error ? err.message : "Errore aggiornamento richiesta collegata.";
      setRequestActionError(message);
      setRequestActionState("error");
      showToast({
        tone: "error",
        title: "Aggiornamento non riuscito",
        message,
      });
    } finally {
      window.setTimeout(() => setRequestActionState("idle"), 1200);
    }
  }

  return {
    handleBookingStatus,
    handleRejectWithoutMessage,
    handleMarkCustomerNoteRead,
    handleBookingDetailsSave,
    handleAssignmentSave,
    handleAssignmentClear,
    handleLinkedRequestDecision,
  };
}
