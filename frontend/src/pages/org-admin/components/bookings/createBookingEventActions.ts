import { emptyEventSeriesDraft } from "./bookingUtils";
import {
  createOrgAdminBookingEventSeries,
  deleteOrgAdminBookingEventSeries,
  fetchOrgAdminBookingEventSeries,
  updateOrgAdminBookingEventSeries,
} from "../../../../lib/api";
import type { useBookingWorkspaceState } from "./useBookingWorkspaceState";

export function createBookingEventActions(state: ReturnType<typeof useBookingWorkspaceState>) {
  const { setEventSeries, setEventSeriesDraft, eventSeriesDraft, showToast, setSaving, setManagementOverlay } =
    state;

  async function refreshEventSeries(nextId?: number | null) {
    const response = await fetchOrgAdminBookingEventSeries();
    const items = Array.isArray(response.items) ? response.items : [];
    setEventSeries(items);
    const selected = nextId ? items.find((item) => item.id === nextId) : null;
    if (selected) {
      setEventSeriesDraft({
        id: selected.id,
        name: selected.name,
        description: selected.description || "",
        recurrence_type: selected.recurrence_type || "weekly",
        weekday: selected.weekday,
        specific_date: selected.specific_date || "",
        is_active: selected.is_active,
        is_default: Boolean(selected.is_default),
        is_closed: Boolean(selected.is_closed),
        time_slots_text: selected.time_slots.map((slot) => slot.time.slice(0, 5)).join(", "),
      });
    }
  }

  async function handleEventSeriesSave() {
    const name = eventSeriesDraft.name.trim();
    if (!name) {
      showToast({
        tone: "error",
        title: "Nome richiesto",
        message: "Inserisci il nome della serata prenotabile.",
      });
      return;
    }
    const timeSlots = eventSeriesDraft.is_closed
      ? []
      : eventSeriesDraft.time_slots_text
          .split(/[,\n;]/)
          .map((item) => item.trim())
          .filter(Boolean);
    setSaving("event-series");
    try {
      const payload = {
        name,
        description: eventSeriesDraft.description.trim() || null,
        recurrence_type: eventSeriesDraft.recurrence_type,
        weekday: eventSeriesDraft.recurrence_type === "weekly" ? eventSeriesDraft.weekday : null,
        specific_date: eventSeriesDraft.recurrence_type === "date" ? eventSeriesDraft.specific_date || null : null,
        is_active: eventSeriesDraft.is_active,
        is_default: eventSeriesDraft.is_closed ? false : eventSeriesDraft.is_default,
        is_closed: eventSeriesDraft.is_closed,
        time_slots: timeSlots,
      };
      const response = eventSeriesDraft.id
        ? await updateOrgAdminBookingEventSeries(eventSeriesDraft.id, payload)
        : await createOrgAdminBookingEventSeries(payload);
      await refreshEventSeries(response.item.id);
      setManagementOverlay(null);
      showToast({
        tone: "success",
        title: "Serata salvata",
        message: "La configurazione e disponibile nei form prenotazione.",
      });
    } catch (err) {
      showToast({
        tone: "error",
        title: "Serata non salvata",
        message: err instanceof Error ? err.message : "Errore salvataggio serata.",
      });
    } finally {
      setSaving("");
    }
  }

  async function handleEventSeriesDelete() {
    if (!eventSeriesDraft.id) return;
    setSaving("event-series-delete");
    try {
      await deleteOrgAdminBookingEventSeries(eventSeriesDraft.id);
      setEventSeriesDraft(emptyEventSeriesDraft());
      setManagementOverlay(null);
      await refreshEventSeries();
      showToast({ tone: "success", title: "Serata eliminata", message: "La regola non comparira piu nei form." });
    } catch (err) {
      showToast({
        tone: "error",
        title: "Eliminazione non riuscita",
        message: err instanceof Error ? err.message : "Errore eliminazione serata.",
      });
    } finally {
      setSaving("");
    }
  }

  return { handleEventSeriesSave, handleEventSeriesDelete };
}
