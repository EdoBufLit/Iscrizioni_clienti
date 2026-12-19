// Extracted from OrgAdminBookings.tsx during Phase 5; behavior unchanged.
import type { BookingDetailsDraft, DayStatusFilter, SectionTab } from "./bookingTypes";
import type { AssociationBooking, OrgAdminBookingEventSeries } from "../../../../lib/api";

export const bookingStatuses = ["new", "pending", "confirmed", "seated", "completed", "cancelled", "no_show"];

export const dayStatusFilters: Array<{ key: DayStatusFilter; label: string }> = [
  { key: "pending", label: "Richieste" },
  { key: "managed", label: "Gestite" },
  { key: "all", label: "Tutte" },
];

export const bookingStatusMeta: Record<string, { label: string; chipClass: string; dotClass: string; serviceLabel: string }> = {
  new: {
    label: "In attesa",
    chipClass: "booking-status-chip booking-status-chip--pending",
    dotClass: "booking-status-dot booking-status-dot--pending",
    serviceLabel: "Nuova",
  },
  pending: {
    label: "In attesa",
    chipClass: "booking-status-chip booking-status-chip--pending",
    dotClass: "booking-status-dot booking-status-dot--pending",
    serviceLabel: "In attesa",
  },
  confirmed: {
    label: "Confermata",
    chipClass: "booking-status-chip booking-status-chip--confirmed",
    dotClass: "booking-status-dot booking-status-dot--confirmed",
    serviceLabel: "Confermata",
  },
  seated: {
    label: "Seduta",
    chipClass: "booking-status-chip booking-status-chip--seated",
    dotClass: "booking-status-dot booking-status-dot--seated",
    serviceLabel: "Seduta",
  },
  completed: {
    label: "Completata",
    chipClass: "booking-status-chip booking-status-chip--completed",
    dotClass: "booking-status-dot booking-status-dot--completed",
    serviceLabel: "Completata",
  },
  cancelled: {
    label: "Cancellata",
    chipClass: "booking-status-chip booking-status-chip--cancelled",
    dotClass: "booking-status-dot booking-status-dot--cancelled",
    serviceLabel: "Cancellata",
  },
  no_show: {
    label: "No show",
    chipClass: "booking-status-chip booking-status-chip--cancelled",
    dotClass: "booking-status-dot booking-status-dot--cancelled",
    serviceLabel: "No show",
  },
};

export const sectionTabs: Array<{ key: SectionTab; label: string; hint: string }> = [
  { key: "agenda", label: "Agenda", hint: "Prenotazioni e assegnazioni" },
  { key: "events", label: "Serate", hint: "Eventi prenotabili" },
  { key: "rooms", label: "Sale/Tavoli", hint: "Spazi, capienza e stato" },
  { key: "map", label: "Mappa sala", hint: "Piantina 2D" },
];

export const weekdayOptions = [
  { value: 0, label: "Lunedì" },
  { value: 1, label: "Martedì" },
  { value: 2, label: "Mercoledì" },
  { value: 3, label: "Giovedì" },
  { value: 4, label: "Venerdì" },
  { value: 5, label: "Sabato" },
  { value: 6, label: "Domenica" },
];

export function normalizeSection(value: string | null | undefined): SectionTab {
  if (value === "tables") return "rooms";
  if (value === "rooms" || value === "map" || value === "events" || value === "agenda") return value;
  return "agenda";
}

export const inputClass =
  "theme-input mt-1 w-full rounded-[1rem] px-3.5 py-2.5 text-sm";

export function todayIso() {
  return new Date().toISOString().slice(0, 10);
}

export function parsePositiveInt(value: string | null | undefined) {
  const parsed = Number(value || 0);
  return Number.isInteger(parsed) && parsed > 0 ? parsed : null;
}

export function firstDayOfMonthIso(value?: string) {
  const base = value ? new Date(value) : new Date();
  const safe = Number.isNaN(base.getTime()) ? new Date() : base;
  return `${safe.getFullYear()}-${String(safe.getMonth() + 1).padStart(2, "0")}-01`;
}

export function formatDate(value: string | null | undefined) {
  if (!value) return "Data da definire";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString("it-IT", { weekday: "short", day: "2-digit", month: "short" });
}

export function formatDateTime(dateValue: string | null | undefined, timeValue?: string | null) {
  const timeLabel = timeValue && /^\d{2}:\d{2}/.test(timeValue) ? timeValue.slice(0, 5) : timeValue;
  if (!dateValue) return timeLabel || "Da definire";
  const date = new Date(dateValue);
  const label = Number.isNaN(date.getTime())
    ? dateValue
    : date.toLocaleDateString("it-IT", { day: "2-digit", month: "short", year: "numeric" });
  return timeLabel ? `${label} - ${timeLabel}` : label;
}

export function formatMobileDayTitle(value: string | null | undefined) {
  if (!value) return "Agenda";
  if (value === todayIso()) return "Oggi";
  if (value === addDaysIso(todayIso(), 1)) return "Domani";
  if (value === addDaysIso(todayIso(), -1)) return "Ieri";
  return formatDate(value);
}

export function formatStatusLabel(status: string) {
  return bookingStatusMeta[status]?.label ?? status
    .replace(/_/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export function formatServiceStatusLabel(status: string) {
  return bookingStatusMeta[status]?.serviceLabel ?? formatStatusLabel(status);
}

export function serviceStatusButtonLabel(status: string) {
  switch (status) {
    case "new":
      return "Nuova";
    case "pending":
      return "Attesa";
    case "confirmed":
      return "Conferm.";
    case "seated":
      return "Seduta";
    case "completed":
      return "Compl.";
    case "cancelled":
      return "Annull.";
    case "no_show":
      return "No show";
    default:
      return formatServiceStatusLabel(status);
  }
}

export function bookingStatusChipClass(status: string) {
  return bookingStatusMeta[status]?.chipClass ?? "booking-status-chip booking-status-chip--neutral";
}

export function bookingStatusDotClass(status: string) {
  return bookingStatusMeta[status]?.dotClass ?? "booking-status-dot booking-status-dot--neutral";
}

export function matchesDayStatusFilter(booking: AssociationBooking, filter: DayStatusFilter) {
  return filter === "all" || isPendingBookingRequest(booking) === (filter === "pending");
}

export function isPendingBookingRequest(booking: AssociationBooking) {
  const requestStatus = booking.request_status || "";
  return (
    booking.status === "pending"
    || booking.status === "new"
    || requestStatus === "pending"
    || requestStatus === "new"
  );
}

export function initialsFromName(value: string | null | undefined) {
  const parts = (value || "?").trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "?";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

export function bookingDisplayName(booking: AssociationBooking) {
  const stored = String(booking.customer_name || "").trim();
  if (stored && !["prenotazione", "richiesta prenotazione"].includes(stored.toLowerCase())) {
    return stored;
  }
  const fromPayload = (booking.request_payload_summary || []).find((field) => {
    const haystack = `${field.key} ${field.label}`.toLowerCase();
    if (/(email|mail|telefono|phone|numero|persone|pax|privacy|consenso|data|orario|ora)/.test(haystack)) {
      return false;
    }
    return /(nome|cognome|nominativo|cliente|socio)/.test(haystack) && field.value.trim();
  });
  return fromPayload?.value.trim() || stored || "Prenotazione";
}

export function isBookingRequestFactField(field: { key: string; label: string }) {
  const haystack = `${field.key || ""} ${field.label || ""}`.toLowerCase();
  return /(nome|cognome|nominativo|cliente|socio|email|mail|telefono|phone|cellulare|contatto|booking_date|booking_time|party_size|data|orario|ora|persone|pax|serata|evento)/.test(haystack);
}

export function formatBookingTable(booking: Pick<AssociationBooking, "room" | "table">) {
  if (booking.table?.name) return `Tavolo ${booking.table.name}`;
  if (booking.room?.name) return booking.room.name;
  return "Non assegnato";
}

export function isFormLinkedBooking(booking: Pick<AssociationBooking, "submission_id" | "source_form">) {
  return Boolean(booking.submission_id && booking.source_form?.id);
}

export function bookingCardToneClass(booking: AssociationBooking) {
  const reminderStatus = booking.customer_reminder_response?.status;
  if (booking.has_unreviewed_customer_note || reminderStatus === "note") return "has-customer-note";
  if (reminderStatus === "cancelled") return "is-cancelled";
  if (booking.status === "cancelled" || booking.status === "no_show" || booking.request_status === "rejected") return "is-cancelled";
  if (booking.status === "confirmed" || booking.status === "seated" || booking.status === "completed") return "is-confirmed";
  return "";
}

export function toDateKey(value: Date) {
  return `${value.getFullYear()}-${String(value.getMonth() + 1).padStart(2, "0")}-${String(value.getDate()).padStart(2, "0")}`;
}

export function addDaysIso(value: string, delta: number) {
  const date = new Date(`${value}T00:00:00`);
  const safe = Number.isNaN(date.getTime()) ? new Date() : date;
  safe.setDate(safe.getDate() + delta);
  return toDateKey(safe);
}

export function buildDayRail(anchorDate: string) {
  return Array.from({ length: 7 }, (_, index) => {
    const dateKey = addDaysIso(anchorDate, index - 2);
    const date = new Date(`${dateKey}T00:00:00`);
    return { dateKey, date };
  });
}

export function requestStatusMeta(status: string | null | undefined) {
  switch ((status || "").toLowerCase()) {
    case "confirmed":
      return { label: "Richiesta confermata", className: "status-badge status-badge--success" };
    case "rejected":
      return { label: "Richiesta rigettata", className: "status-badge status-badge--danger" };
    case "pending":
    case "new":
      return { label: "Richiesta pending", className: "status-badge status-badge--pending" };
    default:
      return { label: "Richiesta non disponibile", className: "status-badge status-badge--info" };
  }
}

export function occupancyTone(state: string) {
  switch (state) {
    case "semi_free":
      return "bg-amber-50 text-amber-800 border-amber-200";
    case "reserved":
      return "bg-amber-50 text-amber-800 border-amber-200";
    case "occupied":
      return "bg-rose-50 text-rose-800 border-rose-200";
    case "out_of_service":
      return "bg-slate-100 text-slate-700 border-slate-300";
    default:
      return "bg-success-soft text-success border-success/30";
  }
}

export function occupancyLabel(state: string) {
  switch (state) {
    case "semi_free":
      return "Semi-libero";
    case "reserved":
      return "Riservato";
    case "occupied":
      return "Occupato";
    case "out_of_service":
      return "Fuori servizio";
    default:
      return "Libero";
  }
}

export function emptyRoomDraft() {
  return { id: null as number | null, name: "", is_active: true };
}

export const tableShapeLabels: Record<string, string> = {
  round: "Rotondo",
  square: "Quadrato",
  rectangle: "Rettangolare",
};

export function emptyTableDraft(roomId: number | null = null) {
  return {
    id: null as number | null,
    room_id: roomId ?? 0,
    name: "",
    capacity: 4,
    shape: "round",
    pos_x: 80,
    pos_y: 80,
    width: 94,
    height: 94,
    is_active: true,
    is_out_of_service: false,
  };
}

export function emptyEventSeriesDraft() {
  return {
    id: null as number | null,
    name: "",
    description: "",
    recurrence_type: "weekly",
    weekday: 0 as number | null,
    specific_date: "",
    is_active: true,
    is_default: false,
    is_closed: false,
    time_slots_text: "19:30, 20:00, 20:30",
  };
}

export function parseBookingSlotText(value: string) {
  return value
    .split(/[,\n;\s]+/)
    .map((item) => item.trim().slice(0, 5))
    .filter((item) => /^(?:[01]\d|2[0-3]):[0-5]\d$/.test(item));
}

export function timeToMinutes(value: string) {
  const [hours, minutes] = value.split(":").map((item) => Number(item));
  if (!Number.isFinite(hours) || !Number.isFinite(minutes)) return null;
  return hours * 60 + minutes;
}

export function minutesToTime(totalMinutes: number) {
  const normalized = ((totalMinutes % 1440) + 1440) % 1440;
  const hours = Math.floor(normalized / 60);
  const minutes = normalized % 60;
  return `${String(hours).padStart(2, "0")}:${String(minutes).padStart(2, "0")}`;
}

export function buildHalfHourSlots(start: string, end: string) {
  const startMinutes = timeToMinutes(start);
  const endMinutes = timeToMinutes(end);
  if (startMinutes === null || endMinutes === null) return [];
  const resolvedEnd = endMinutes < startMinutes ? endMinutes + 1440 : endMinutes;
  const slots: string[] = [];
  for (let minute = startMinutes; minute <= resolvedEnd && slots.length < 49; minute += 30) {
    slots.push(minutesToTime(minute));
  }
  return slots;
}

export function summarizeEventSlots(item: OrgAdminBookingEventSeries) {
  if (item.is_closed) return "Nessuna prenotazione";
  const times = [...item.time_slots].sort((a, b) => a.sort_order - b.sort_order).map(slot => slot.time.slice(0, 5));
  if (times.length < 2) return times[0] ?? "Nessun orario";
  const minutes = times.map(time => Number(time.slice(0, 2)) * 60 + Number(time.slice(3)));
  const intervals = minutes.slice(1).map((minute, index) => (minute - minutes[index] + 1440) % 1440);
  const step = intervals[0];
  const cadence = times.length > 2 && step > 0 && intervals.every(interval => interval === step)
    ? `ogni ${step} minuti`
    : `${times.length} orari`;
  return `${times[0]}–${times[times.length - 1]}, ${cadence}`;
}

export function bookingDetailsDraftFromBooking(booking: AssociationBooking): BookingDetailsDraft {
  return {
    customer_name: booking.customer_name || "",
    customer_email: booking.customer_email || "",
    customer_phone: booking.customer_phone || "",
    booking_date: booking.booking_date || "",
    booking_time: booking.booking_time ? booking.booking_time.slice(0, 5) : "",
    party_size: booking.party_size ? String(booking.party_size) : "",
    notes: booking.notes || "",
  };
}
