// API domain module: bookings. Generated from the Phase 4 api.ts surface without semantic changes.
import { AuthError, fetch, parseApiErrorDetail } from "./http";

export type AssociationBookingEvent = {
  id: number;
  booking_id: number;
  event_type: string;
  payload_json: Record<string, unknown>;
  created_at: string | null;
  created_by_user_id: number | null;
};

export type AssociationBooking = {
  id: number;
  association_id: number;
  form_id: number | null;
  submission_id: number | null;
  status: string;
  customer_name: string;
  customer_email: string | null;
  customer_phone: string | null;
  booking_date: string | null;
  booking_time: string | null;
  party_size: number | null;
  notes: string | null;
  notes_preview: string | null;
  event_summary: string | null;
  customer_note: string | null;
  customer_note_submitted_at: string | null;
  customer_note_reviewed_at: string | null;
  has_unreviewed_customer_note: boolean;
  customer_reminder_response: {
    status: "confirmed" | "cancelled" | "note" | string;
    label: string;
    event_type: string;
    created_at: string | null;
  } | null;
  room_id: number | null;
  table_id: number | null;
  room: {
    id: number;
    name: string;
    is_active: boolean;
  } | null;
  table: {
    id: number;
    name: string;
    capacity: number;
    shape: string;
    room_id: number;
    is_active: boolean;
    is_out_of_service: boolean;
  } | null;
  created_at: string | null;
  updated_at: string | null;
  confirmed_at: string | null;
  cancelled_at: string | null;
  source_form: {
    id: number;
    title: string;
    public_slug: string;
  } | null;
  submission: {
    id: number;
    submitted_at: string | null;
    status: string | null;
  } | null;
  request_status: string | null;
  request_review_summary: {
    status: string | null;
    reviewed_at: string | null;
    review_reason: string | null;
    reviewed_by: {
      id: number;
      email: string | null;
    } | null;
  } | null;
  request_payload_summary: Array<{
    key: string;
    label: string;
    value: string;
  }>;
  events: AssociationBookingEvent[];
};

export type PublicBookingReminderResponse = {
  ok: boolean;
  action: "confirm" | "cancel" | "note" | string;
  expired?: boolean;
  title?: string;
  message?: string;
  booking?: {
    customer_name: string;
    booking_date: string | null;
    booking_time: string | null;
    party_size: number | null;
    event_summary: string | null;
  };
};

export type BookingEventTimeSlot = {
  id: number;
  event_series_id: number;
  time: string;
  start_time?: string;
  is_active: boolean;
  sort_order: number;
};

export type OrgAdminBookingEventSeries = {
  id: number;
  association_id: number;
  name: string;
  title?: string;
  description: string | null;
  recurrence_type: "weekly" | "date" | string;
  weekday: number | null;
  specific_date: string | null;
  event_date?: string | null;
  is_active: boolean;
  is_default?: boolean;
  is_closed?: boolean;
  created_at: string | null;
  updated_at: string | null;
  time_slots: BookingEventTimeSlot[];
};

export type BookingEventSeriesListResponse = {
  items: OrgAdminBookingEventSeries[];
  total: number;
  using_default?: boolean;
  has_active_rules?: boolean;
  date_open?: boolean;
  available_slots?: string[];
  date_closed?: boolean;
};

export type PublicBookingAvailableDate = {
  date: string;
  available_slots: string[];
  using_default: boolean;
  has_active_rules: boolean;
  date_open: boolean;
  date_closed: boolean;
};

export type PublicBookingAvailableDatesResponse = {
  items: PublicBookingAvailableDate[];
  start_date: string;
  days: number;
};

export type AssociationRoom = {
  id: number;
  association_id: number;
  name: string;
  is_active: boolean;
  created_at: string | null;
  updated_at: string | null;
  table_count: number;
  booking_count: number;
};

export type AssociationRoomTable = {
  id: number;
  association_id: number;
  room_id: number;
  name: string;
  capacity: number;
  shape: "round" | "square" | "rectangle" | string;
  pos_x: number;
  pos_y: number;
  width: number | null;
  height: number | null;
  is_active: boolean;
  is_out_of_service: boolean;
  created_at: string | null;
  updated_at: string | null;
  occupancy_state: "free" | "semi_free" | "reserved" | "occupied" | "out_of_service" | string;
  active_booking: {
    id: number;
    status: string;
    customer_name: string;
    booking_date: string | null;
    booking_time: string | null;
    party_size: number | null;
    form_title: string | null;
  } | null;
  active_bookings?: Array<{
    id: number;
    status: string;
    customer_name: string;
    booking_date: string | null;
    booking_time: string | null;
    party_size: number | null;
    form_title: string | null;
  }>;
  occupied_seats?: number;
  remaining_seats?: number;
};

export type AssociationRoomMap = {
  room: AssociationRoom;
  focus_date: string | null;
  focus_time: string | null;
  tables: AssociationRoomTable[];
  totals: {
    tables: number;
    free: number;
    reserved: number;
    semi_free?: number;
    occupied: number;
    out_of_service: number;
  };
};

export async function fetchOrgAdminBookings(input?: {
  status?: string;
  formId?: number | null;
  bookingDate?: string | null;
}): Promise<{ items: AssociationBooking[]; total: number }> {
  const params = new URLSearchParams();
  if (input?.status) params.set("status", input.status);
  if (input?.formId) params.set("form_id", String(input.formId));
  if (input?.bookingDate) params.set("booking_date", input.bookingDate);
  const res = await fetch(`/api/org-admin/bookings${params.toString() ? `?${params.toString()}` : ""}`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento prenotazioni"));
  return res.json();
}

export async function fetchOrgAdminBooking(
  bookingId: number,
  signal?: AbortSignal,
): Promise<{ booking: AssociationBooking }> {
  const res = await fetch(`/api/org-admin/bookings/${bookingId}`, { signal });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento dettaglio prenotazione"));
  return res.json();
}

export async function createOrgAdminBooking(data: {
  customer_name: string;
  customer_email?: string | null;
  customer_phone?: string | null;
  booking_date?: string | null;
  booking_time?: string | null;
  party_size?: number | null;
  room_id?: number | null;
  table_id?: number | null;
  status: string;
  notes?: string | null;
}): Promise<{ booking: AssociationBooking }> {
  const res = await fetch(`/api/org-admin/bookings`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore creazione prenotazione manuale"));
  return res.json();
}

export async function updateOrgAdminBooking(
  bookingId: number,
  data: {
    status: string;
    room_id?: number | null;
    table_id?: number | null;
    notes?: string | null;
    notify_customer?: boolean;
    customer_name?: string | null;
    customer_email?: string | null;
    customer_phone?: string | null;
    booking_date?: string | null;
    booking_time?: string | null;
    party_size?: number | null;
  },
): Promise<{ booking: AssociationBooking }> {
  const res = await fetch(`/api/org-admin/bookings/${bookingId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore aggiornamento prenotazione"));
  return res.json();
}

export async function updateOrgAdminBookingPhone(
  bookingId: number,
  data: { customer_phone: string | null },
): Promise<{ booking: AssociationBooking }> {
  const res = await fetch(`/api/org-admin/bookings/${bookingId}/phone`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore aggiornamento telefono prenotazione"));
  return res.json();
}

export async function rejectOrgAdminBookingWithoutMessage(
  bookingId: number,
): Promise<{ booking: AssociationBooking }> {
  const res = await fetch(`/api/org-admin/bookings/${bookingId}/reject-silent`, { method: "POST" });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore rigetto senza messaggio"));
  return res.json();
}

export async function markOrgAdminBookingCustomerNoteRead(
  bookingId: number,
): Promise<{ booking: AssociationBooking }> {
  const res = await fetch(`/api/org-admin/bookings/${bookingId}/customer-note/read`, { method: "POST" });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore lettura nota cliente"));
  return res.json();
}

export async function fetchPublicBookingReminderResponse(
  token: string,
): Promise<PublicBookingReminderResponse> {
  const res = await fetch(`/api/public/bookings/response/${encodeURIComponent(token)}/json`, {
    headers: { Accept: "application/json" },
  });
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Link prenotazione non valido"));
  return res.json();
}

export async function submitPublicBookingReminderResponse(
  token: string,
  note?: string,
): Promise<PublicBookingReminderResponse> {
  const body = new FormData();
  if (note !== undefined) body.append("note", note);
  const res = await fetch(`/api/public/bookings/response/${encodeURIComponent(token)}/json`, {
    method: "POST",
    body,
    headers: { Accept: "application/json" },
  });
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore registrazione risposta"));
  return res.json();
}

type BookingEventSeriesInput = {
  name: string;
  description?: string | null;
  recurrence_type?: "weekly" | "date" | string;
  weekday?: number | null;
  specific_date?: string | null;
  is_active?: boolean;
  is_default?: boolean;
  is_closed?: boolean;
  time_slots?: string[];
};

function normalizeBookingEventSeries(raw: any): OrgAdminBookingEventSeries {
  const rawSlots = Array.isArray(raw?.time_slots) ? raw.time_slots : [];
  return {
    id: Number(raw?.id || 0),
    association_id: Number(raw?.association_id || 0),
    name: String(raw?.name ?? raw?.title ?? ""),
    title: raw?.title ?? raw?.name ?? "",
    description: raw?.description ?? null,
    recurrence_type: raw?.recurrence_type ?? "weekly",
    weekday: typeof raw?.weekday === "number" ? raw.weekday : null,
    specific_date: raw?.specific_date ?? raw?.event_date ?? null,
    event_date: raw?.event_date ?? raw?.specific_date ?? null,
    is_active: Boolean(raw?.is_active),
    is_default: Boolean(raw?.is_default),
    is_closed: Boolean(raw?.is_closed),
    created_at: raw?.created_at ?? null,
    updated_at: raw?.updated_at ?? null,
    time_slots: rawSlots
      .map((slot: any, index: number) => {
        const timeValue = typeof slot === "string" ? slot : slot?.time ?? slot?.start_time ?? "";
        return {
          id: typeof slot === "object" && slot?.id ? Number(slot.id) : index,
          event_series_id:
            typeof slot === "object" && slot?.event_series_id
              ? Number(slot.event_series_id)
              : Number(raw?.id || 0),
          time: String(timeValue || "").slice(0, 5),
          start_time: typeof slot === "object" ? slot?.start_time ?? timeValue : timeValue,
          is_active: typeof slot === "object" && slot?.is_active !== undefined ? Boolean(slot.is_active) : true,
          sort_order: typeof slot === "object" && typeof slot?.sort_order === "number" ? slot.sort_order : index,
        };
      })
      .filter((slot: BookingEventTimeSlot) => slot.time),
  };
}

export function normalizeBookingEventSeriesList(payload: any): BookingEventSeriesListResponse {
  const items: OrgAdminBookingEventSeries[] = Array.isArray(payload?.items) ? payload.items.map(normalizeBookingEventSeries) : [];
  const uniqueSlots = (slots: string[]) => {
    const seen = new Set<string>();
    const ordered: string[] = [];
    slots.forEach((slot) => {
      const normalized = String(slot || "").slice(0, 5);
      if (!normalized || seen.has(normalized)) return;
      seen.add(normalized);
      ordered.push(normalized);
    });
    return ordered;
  };
  const derivedSlots = uniqueSlots(
    items.flatMap((item: OrgAdminBookingEventSeries) =>
      item.time_slots.map((slot: BookingEventTimeSlot) => String(slot.time || slot.start_time || "").slice(0, 5)),
    ),
  );
  const payloadSlots: string[] = Array.isArray(payload?.available_slots)
    ? uniqueSlots(payload.available_slots.map((slot: unknown) => String(slot || "").slice(0, 5)))
    : [];
  const availableSlots = derivedSlots.length ? derivedSlots : payloadSlots;
  return {
    items,
    total: Number(payload?.total ?? items.length),
    using_default: Boolean(payload?.using_default),
    has_active_rules: Boolean(payload?.has_active_rules),
    date_open: payload?.date_open !== false,
    date_closed: Boolean(payload?.date_closed),
    available_slots: availableSlots,
  };
}

function bookingEventSeriesRequestBody(data: BookingEventSeriesInput) {
  return {
    title: data.name,
    description: data.description ?? null,
    recurrence_type: data.recurrence_type ?? "weekly",
    weekday: data.recurrence_type === "weekly" ? data.weekday ?? null : null,
    event_date: data.recurrence_type === "date" ? data.specific_date ?? null : null,
    is_active: data.is_active ?? true,
    is_default: data.is_default ?? false,
    is_closed: data.is_closed ?? false,
    time_slots: data.time_slots ?? [],
  };
}

export async function fetchOrgAdminBookingEventSeries(): Promise<{
  items: OrgAdminBookingEventSeries[];
  total: number;
}> {
  const res = await fetch("/api/org-admin/booking-event-series");
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento serate prenotabili"));
  return normalizeBookingEventSeriesList(await res.json());
}

export async function createOrgAdminBookingEventSeries(data: BookingEventSeriesInput): Promise<{ item: OrgAdminBookingEventSeries }> {
  const res = await fetch("/api/org-admin/booking-event-series", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(bookingEventSeriesRequestBody(data)),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore creazione serata prenotabile"));
  const payload = await res.json();
  return { item: normalizeBookingEventSeries(payload.item ?? payload.series) };
}

export async function updateOrgAdminBookingEventSeries(
  seriesId: number,
  data: BookingEventSeriesInput,
): Promise<{ item: OrgAdminBookingEventSeries }> {
  const res = await fetch(`/api/org-admin/booking-event-series/${seriesId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(bookingEventSeriesRequestBody(data)),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore aggiornamento serata prenotabile"));
  const payload = await res.json();
  return { item: normalizeBookingEventSeries(payload.item ?? payload.series) };
}

export async function deleteOrgAdminBookingEventSeries(
  seriesId: number,
): Promise<{ ok: boolean; deleted_id: number }> {
  const res = await fetch(`/api/org-admin/booking-event-series/${seriesId}`, { method: "DELETE" });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore eliminazione serata prenotabile"));
  const payload = await res.json();
  return { ok: Boolean(payload?.ok), deleted_id: Number(payload?.deleted_id ?? payload?.deleted_series_id ?? seriesId) };
}

export async function fetchOrgAdminBookingsAgendaDay(input?: {
  date?: string | null;
  status?: string;
  queue?: "pending" | "managed";
  formId?: number | null;
  limit?: number; offset?: number; signal?: AbortSignal;
}): Promise<{
  date: string;
  items: AssociationBooking[];
  total: number;
}> {
  const params = new URLSearchParams();
  if (input?.date) params.set("date", input.date);
  if (input?.status) params.set("status", input.status);
  if (input?.queue) params.set("queue", input.queue);
  if (input?.formId) params.set("form_id", String(input.formId));
  if (input?.limit != null) params.set("limit", String(input.limit));
  if (input?.offset != null) params.set("offset", String(input.offset));
  const res = await fetch(`/api/org-admin/bookings/agenda/day${params.toString() ? `?${params.toString()}` : ""}`, { signal: input?.signal });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore agenda giornaliera"));
  return res.json();
}

export type BookingDaySummary = { date: string; total: number; pending: number; confirmed: number; completed: number; party_size: number; request_pending: number };

export async function fetchOrgAdminBookingSummary(input: {
  dateFrom: string; dateTo: string; status?: string; formId?: number | null; signal?: AbortSignal;
}): Promise<{ days: BookingDaySummary[] }> {
  const params = new URLSearchParams({ date_from: input.dateFrom, date_to: input.dateTo });
  if (input.status) params.set("status", input.status);
  if (input.formId) params.set("form_id", String(input.formId));
  const res = await fetch(`/api/org-admin/bookings/agenda/summary?${params}`, { signal: input.signal });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore riepilogo agenda"));
  return res.json();
}

export async function fetchOrgAdminBookingsAgendaWeek(input?: {
  date?: string | null;
  status?: string;
  formId?: number | null;
}): Promise<{
  week_start: string;
  week_end: string;
  days: Array<{
    date: string;
    weekday: string;
    items: AssociationBooking[];
    total: number;
  }>;
  total: number;
}> {
  const params = new URLSearchParams();
  if (input?.date) params.set("date", input.date);
  if (input?.status) params.set("status", input.status);
  if (input?.formId) params.set("form_id", String(input.formId));
  const res = await fetch(`/api/org-admin/bookings/agenda/week${params.toString() ? `?${params.toString()}` : ""}`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore agenda settimanale"));
  return res.json();
}

export async function fetchOrgAdminRooms(input?: {
  includeInactive?: boolean;
}): Promise<{ items: AssociationRoom[]; total: number }> {
  const params = new URLSearchParams();
  if (input?.includeInactive !== undefined) {
    params.set("include_inactive", input.includeInactive ? "true" : "false");
  }
  const res = await fetch(`/api/org-admin/rooms${params.toString() ? `?${params.toString()}` : ""}`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento sale"));
  return res.json();
}

export async function createOrgAdminRoom(data: {
  name: string;
  is_active?: boolean;
}): Promise<{ room: AssociationRoom }> {
  const res = await fetch("/api/org-admin/rooms", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore creazione sala"));
  return res.json();
}

export async function updateOrgAdminRoom(
  roomId: number,
  data: { name: string; is_active?: boolean },
): Promise<{ room: AssociationRoom }> {
  const res = await fetch(`/api/org-admin/rooms/${roomId}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore aggiornamento sala"));
  return res.json();
}

export async function deleteOrgAdminRoom(
  roomId: number,
): Promise<{ ok: boolean; deleted_room_id: number }> {
  const res = await fetch(`/api/org-admin/rooms/${roomId}`, {
    method: "DELETE",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore eliminazione sala"));
  return res.json();
}

export async function fetchOrgAdminRoomTables(
  roomId: number,
  input?: { includeInactive?: boolean },
): Promise<{ items: AssociationRoomTable[]; total: number }> {
  const params = new URLSearchParams();
  if (input?.includeInactive !== undefined) {
    params.set("include_inactive", input.includeInactive ? "true" : "false");
  }
  const res = await fetch(
    `/api/org-admin/rooms/${roomId}/tables${params.toString() ? `?${params.toString()}` : ""}`,
  );
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento tavoli"));
  return res.json();
}

export async function createOrgAdminRoomTable(
  roomId: number,
  data: {
    name: string;
    capacity: number;
    shape: string;
    pos_x: number;
    pos_y: number;
    width?: number | null;
    height?: number | null;
    is_active?: boolean;
    is_out_of_service?: boolean;
  },
): Promise<{ table: AssociationRoomTable }> {
  const res = await fetch(`/api/org-admin/rooms/${roomId}/tables`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore creazione tavolo"));
  return res.json();
}

export async function updateOrgAdminRoomTable(
  tableId: number,
  data: {
    room_id: number;
    name: string;
    capacity: number;
    shape: string;
    pos_x: number;
    pos_y: number;
    width?: number | null;
    height?: number | null;
    is_active?: boolean;
    is_out_of_service?: boolean;
  },
): Promise<{ table: AssociationRoomTable }> {
  const res = await fetch(`/api/org-admin/tables/${tableId}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore aggiornamento tavolo"));
  return res.json();
}

export async function deleteOrgAdminRoomTable(
  tableId: number,
): Promise<{ ok: boolean; deleted_table_id: number }> {
  const res = await fetch(`/api/org-admin/tables/${tableId}`, {
    method: "DELETE",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore eliminazione tavolo"));
  return res.json();
}

export async function fetchOrgAdminRoomMap(
  roomId: number,
  input?: { date?: string | null; time?: string | null },
): Promise<AssociationRoomMap> {
  const params = new URLSearchParams();
  if (input?.date) params.set("date", input.date);
  if (input?.time) params.set("time", input.time);
  const res = await fetch(`/api/org-admin/rooms/${roomId}/map${params.toString() ? `?${params.toString()}` : ""}`);
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore caricamento mappa sala"));
  return res.json();
}

export async function saveOrgAdminRoomMap(
  roomId: number,
  positions: Array<{ id: number; pos_x: number; pos_y: number; width?: number | null; height?: number | null }>,
): Promise<{ ok: boolean; items: AssociationRoomTable[] }> {
  const res = await fetch(`/api/org-admin/rooms/${roomId}/map`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ positions }),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore salvataggio mappa sala"));
  return res.json();
}

export async function assignOrgAdminBookingTable(
  bookingId: number,
  data: { room_id?: number | null; table_id?: number | null },
): Promise<{ booking: AssociationBooking }> {
  const res = await fetch(`/api/org-admin/bookings/${bookingId}/assignment`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore assegnazione tavolo"));
  return res.json();
}

export async function unassignOrgAdminBookingTable(
  bookingId: number,
): Promise<{ booking: AssociationBooking }> {
  const res = await fetch(`/api/org-admin/bookings/${bookingId}/assignment`, {
    method: "DELETE",
  });
  if (res.status === 401) throw new AuthError("Not authenticated");
  if (!res.ok) throw new Error(await parseApiErrorDetail(res, "Errore rimozione assegnazione"));
  return res.json();
}
