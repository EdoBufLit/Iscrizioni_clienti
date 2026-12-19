import { todayIso } from "./bookingUtils";
import { createOrgAdminBooking } from "../../../../lib/api";
import type { useBookingWorkspaceState } from "./useBookingWorkspaceState";
import type { useBookingNavigation } from "./useBookingNavigation";

export function createManualBookingActions(
  state: ReturnType<typeof useBookingWorkspaceState>,
  navigation: Pick<ReturnType<typeof useBookingNavigation>, "syncMapWithBooking">,
) {
  const { manualDraft, showToast, setSaving, setIsCreatingManual, setManualDraft, loadBookings, loadRoomState } =
    state;
  const { syncMapWithBooking } = navigation;

  async function handleManualBookingSave() {
    if (!manualDraft.customer_name.trim()) {
      showToast({ tone: "error", title: "Dati mancanti", message: "Il nome cliente e obbligatorio." });
      return;
    }
    setSaving("manual-booking");
    try {
      const { booking } = await createOrgAdminBooking({
        customer_name: manualDraft.customer_name,
        customer_email: manualDraft.customer_email || null,
        customer_phone: manualDraft.customer_phone || null,
        booking_date: manualDraft.booking_date || null,
        booking_time: manualDraft.booking_time || null,
        party_size: manualDraft.party_size || null,
        room_id: manualDraft.room_id ? Number(manualDraft.room_id) : null,
        table_id: manualDraft.table_id ? Number(manualDraft.table_id) : null,
        status: manualDraft.status,
        notes: manualDraft.notes || null,
      });
      syncMapWithBooking(booking);
      showToast({
        tone: "success",
        title: "Prenotazione creata",
        message: "La prenotazione manuale e stata inserita in agenda.",
      });
      setIsCreatingManual(false);
      setManualDraft({
        customer_name: "",
        customer_email: "",
        customer_phone: "",
        booking_date: todayIso(),
        booking_time: "20:00",
        party_size: 2,
        room_id: "",
        table_id: "",
        status: "confirmed",
        notes: "",
      });
      await loadBookings();
      if (typeof booking.room_id === "number") {
        await loadRoomState(booking.room_id);
      }
    } catch (err) {
      showToast({
        tone: "error",
        title: "Creazione non riuscita",
        message: err instanceof Error ? err.message : "Errore creazione prenotazione manuale.",
      });
    } finally {
      setSaving("");
    }
  }

  return { handleManualBookingSave };
}
