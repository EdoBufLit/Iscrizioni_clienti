import type { Dispatch, SetStateAction } from "react";
import { useToast } from "../../../../components/ui/ToastProvider";
import {
  markOrgAdminBookingCustomerNoteRead,
  rejectOrgAdminBookingWithoutMessage,
  updateOrgAdminBooking,
  type AssociationBooking,
} from "../../../../lib/api";
import type { BookingDetailsUpdate, DayStatusFilter } from "./bookingTypes";

type BookingRequestActionsOptions = {
  selectedBookingId: number | null;
  selectedBooking: AssociationBooking | null;
  selectedRoomId: number | null;
  saving: string;
  mutationLock: { current: boolean };
  setSaving: Dispatch<SetStateAction<string>>;
  setSelectedBooking: Dispatch<SetStateAction<AssociationBooking | null>>;
  setListItems: Dispatch<SetStateAction<AssociationBooking[]>>;
  setRequestActionError: Dispatch<SetStateAction<string | null>>;
  setRequestConfirmOpen: Dispatch<SetStateAction<false | "confirmed" | "pending">>;
  setRequestRejectOpen: Dispatch<SetStateAction<boolean>>;
  setDayFilter: (filter: DayStatusFilter) => void;
  cancelDayRequest: () => void;
  loadBookings: () => Promise<void>;
  loadRoomState: (roomId: number, options?: { date?: string | null; time?: string | null }) => Promise<void>;
  syncMapWithBooking: (booking: AssociationBooking) => void;
};

export function useBookingRequestActions({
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
}: BookingRequestActionsOptions) {
  const { showToast } = useToast();

  async function handleBookingStatus(status: string) {
    if (!selectedBookingId || !selectedBooking || mutationLock.current || saving) return;
    const isPendingLinkedRequest = Boolean(
      selectedBooking.submission_id
        && selectedBooking.source_form?.id
        && selectedBooking.request_status === "pending",
    );
    if (isPendingLinkedRequest && status === "confirmed") {
      setRequestActionError("");
      setRequestConfirmOpen("confirmed");
      return;
    }
    if (isPendingLinkedRequest && status === "cancelled") {
      setRequestActionError("");
      setRequestRejectOpen(true);
      return;
    }
    mutationLock.current = true;
    cancelDayRequest();
    const previousBooking = selectedBooking;
    const optimisticBooking: AssociationBooking = { ...selectedBooking, status };
    setSelectedBooking(optimisticBooking);
    setListItems((current) =>
      current.map((item) => (item.id === selectedBookingId ? optimisticBooking : item)),
    );
    setSaving("booking-status");
    try {
      const { booking } = await updateOrgAdminBooking(selectedBookingId, {
        status,
        room_id: selectedBooking.room_id,
        table_id: selectedBooking.table_id,
        notes: selectedBooking.notes,
      });
      setSelectedBooking((current) => current?.id === booking.id ? booking : current);
      setListItems((current) => current.map((item) => item.id === booking.id ? booking : item));
      void loadBookings();
      if (selectedRoomId) void loadRoomState(selectedRoomId);
      if (window.matchMedia("(max-width: 720px)").matches && status !== "pending" && status !== "new") {
        setDayFilter("managed");
      }
      showToast({ tone: "success", title: "Stato aggiornato", message: `Prenotazione impostata su ${status}.` });
    } catch (err) {
      setSelectedBooking((current) => current?.id === previousBooking.id ? previousBooking : current);
      setListItems((current) =>
        current.map((item) => (item.id === previousBooking.id ? previousBooking : item)),
      );
      showToast({
        tone: "error",
        title: "Aggiornamento non riuscito",
        message: err instanceof Error ? err.message : "Errore aggiornamento stato prenotazione.",
      });
    } finally {
      mutationLock.current = false;
      setSaving("");
    }
  }

  async function handleRejectWithoutMessage() {
    if (!selectedBookingId) return;
    setSaving("reject-silent");
    try {
      const { booking } = await rejectOrgAdminBookingWithoutMessage(selectedBookingId);
      setSelectedBooking(booking);
      await loadBookings();
      if (window.matchMedia("(max-width: 720px)").matches) setDayFilter("managed");
      showToast({
        tone: "success",
        title: "Rigetto salvato",
        message: "Prenotazione annullata senza inviare messaggi al socio.",
      });
    } catch (err) {
      showToast({
        tone: "error",
        title: "Rigetto non riuscito",
        message: err instanceof Error ? err.message : "Errore rigetto senza messaggio.",
      });
    } finally {
      setSaving("");
    }
  }

  async function handleMarkCustomerNoteRead() {
    if (!selectedBookingId) return;
    setSaving("customer-note-read");
    try {
      const { booking } = await markOrgAdminBookingCustomerNoteRead(selectedBookingId);
      setSelectedBooking(booking);
      await loadBookings();
      showToast({ tone: "success", title: "Nota gestita", message: "La nota cliente e stata segnata come letta." });
    } catch (err) {
      showToast({
        tone: "error",
        title: "Nota non aggiornata",
        message: err instanceof Error ? err.message : "Errore aggiornamento nota cliente.",
      });
    } finally {
      setSaving("");
    }
  }

  async function handleBookingDetailsSave(payload: BookingDetailsUpdate) {
    if (!selectedBookingId || !selectedBooking) return;
    setSaving("booking-details");
    try {
      const { booking } = await updateOrgAdminBooking(selectedBookingId, {
        status: selectedBooking.status,
        room_id: selectedBooking.room_id,
        table_id: selectedBooking.table_id,
        customer_name: payload.customer_name,
        customer_email: payload.customer_email,
        customer_phone: payload.customer_phone,
        booking_date: payload.booking_date,
        booking_time: payload.booking_time,
        party_size: payload.party_size,
        notes: payload.notes,
      });
      setSelectedBooking(booking);
      syncMapWithBooking(booking);
      await loadBookings();
      const nextRoomId = booking.room_id ?? selectedRoomId;
      if (nextRoomId) {
        await loadRoomState(nextRoomId, {
          date: booking.booking_date,
          time: booking.booking_time ? booking.booking_time.slice(0, 5) : null,
        });
      }
      showToast({
        tone: "success",
        title: "Prenotazione aggiornata",
        message: "I dati principali sono stati salvati.",
      });
    } catch (err) {
      showToast({
        tone: "error",
        title: "Modifica non riuscita",
        message: err instanceof Error ? err.message : "Errore aggiornamento prenotazione.",
      });
    } finally {
      setSaving("");
    }
  }

  return {
    handleBookingStatus,
    handleRejectWithoutMessage,
    handleMarkCustomerNoteRead,
    handleBookingDetailsSave,
  };
}
