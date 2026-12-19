import type { SectionTab } from "./bookingTypes";
import {
  buildHalfHourSlots,
  emptyEventSeriesDraft,
  emptyRoomDraft,
  emptyTableDraft,
  firstDayOfMonthIso,
  normalizeSection,
  parseBookingSlotText,
} from "./bookingUtils";
import {
  fetchOrgAdminBookingEventSeries,
  fetchOrgAdminBooking,
  fetchOrgAdminFormSummaries,
  fetchOrgAdminRoomMap,
  fetchOrgAdminRooms,
  fetchOrgAdminRoomTables,
  type AssociationBooking,
  type OrgAdminBookingEventSeries,
  type AssociationRoom,
  type AssociationRoomTable,
} from "../../../../lib/api";
import { applySeo } from "../../../../lib/seo";
import { useCallback, useEffect, useMemo } from "react";
import type { useBookingWorkspaceState } from "./useBookingWorkspaceState";

export function useBookingNavigation(state: ReturnType<typeof useBookingWorkspaceState>) {
  const {
    setSectionState,
    searchParams,
    setSearchParams,
    setExternalBookingTarget,
    setSelectedBookingId,
    setEventSeriesDraft,
    setManagementOverlay,
    setRoomDraft,
    setSelectedRoomId,
    setSelectedMapTableId,
    setTableDraft,
    selectedRoomId,
    setIsMobileAgendaViewport,
    setSelectedCalendarDate,
    setAgendaMonth,
    queryBookingId,
    selectedBookingId,
    setDayFilter,
    setStatusFilter,
    setFormFilter,
    setDayPage,
    setMapDate,
    setMapTime,
    locked,
    setSelectedBooking,
    setAssignmentRoomId,
    setAssignmentTableId,
    showToast,
    assignmentRoomId,
    setAssignmentTables,
    selectedBooking,
    manualDraft,
    setManualDraftTables,
    setManualDraft,
    listItems,
    periodDays,
    agendaMonth,
    selectedCalendarDate,
    rooms,
    eventSeriesDraft,
    ready,
    isMobileAgendaViewport,
    setLoading,
    setForms,
    setRooms,
    setEventSeries,
    setLocked,
    setReady,
  } = state;

  const setSection = useCallback(
    (nextSection: SectionTab) => {
      const normalizedSection = normalizeSection(nextSection);
      setSectionState(normalizedSection);
      const nextParams = new URLSearchParams(searchParams);
      nextParams.set("section", normalizedSection);
      setSearchParams(nextParams, { replace: true });
    },
    [searchParams, setSearchParams],
  );

  const selectBooking = useCallback(
    (bookingId: number | null) => {
      setExternalBookingTarget(null);
      setSelectedBookingId(bookingId);
      const nextParams = new URLSearchParams(searchParams);
      if (bookingId) {
        nextParams.set("bookingId", String(bookingId));
      } else {
        nextParams.delete("bookingId");
      }
      setSearchParams(nextParams, { replace: true });
    },
    [searchParams, setSearchParams],
  );

  const openEventOverlay = useCallback((item?: OrgAdminBookingEventSeries, weekday = 0) => {
    setEventSeriesDraft(
      item
        ? {
            id: item.id,
            name: item.name,
            description: item.description || "",
            recurrence_type: item.recurrence_type || "weekly",
            weekday: item.weekday,
            specific_date: item.specific_date || "",
            is_active: item.is_active,
            is_default: Boolean(item.is_default),
            is_closed: Boolean(item.is_closed),
            time_slots_text: item.time_slots.map((slot) => slot.time.slice(0, 5)).join(", "),
          }
        : { ...emptyEventSeriesDraft(), weekday },
    );
    setManagementOverlay("event");
  }, []);

  const openRoomOverlay = useCallback((room?: AssociationRoom) => {
    setRoomDraft(room ? { id: room.id, name: room.name, is_active: room.is_active } : emptyRoomDraft());
    if (room) setSelectedRoomId(room.id);
    setManagementOverlay("room");
  }, []);

  const openTableOverlay = useCallback(
    (table?: AssociationRoomTable) => {
      if (table) {
        setSelectedMapTableId(table.id);
        setSelectedRoomId(table.room_id);
        setTableDraft({
          id: table.id,
          room_id: table.room_id,
          name: table.name,
          capacity: table.capacity,
          shape: table.shape,
          pos_x: table.pos_x,
          pos_y: table.pos_y,
          width: table.width ?? 94,
          height: table.height ?? 94,
          is_active: table.is_active,
          is_out_of_service: table.is_out_of_service,
        });
      } else {
        setTableDraft(emptyTableDraft(selectedRoomId));
      }
      setManagementOverlay("table");
    },
    [selectedRoomId],
  );

  const closeManagementOverlay = useCallback(() => setManagementOverlay(null), []);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const mediaQuery = window.matchMedia("(max-width: 720px)");
    const handleChange = () => setIsMobileAgendaViewport(mediaQuery.matches);
    handleChange();
    mediaQuery.addEventListener("change", handleChange);
    return () => mediaQuery.removeEventListener("change", handleChange);
  }, []);

  useEffect(() => {
    const nextSection = normalizeSection(searchParams.get("section"));
    setSectionState((current) => (current === nextSection ? current : nextSection));
    const queryDate = searchParams.get("date");
    if (queryDate) {
      setSelectedCalendarDate((current) => (current === queryDate ? current : queryDate));
      setAgendaMonth(firstDayOfMonthIso(queryDate));
    }
    if (queryBookingId) {
      if (queryBookingId !== selectedBookingId) {
        setExternalBookingTarget(queryBookingId);
        setDayFilter("all");
        setStatusFilter("");
        setFormFilter("");
        setDayPage(0);
        setSectionState("agenda");
      }
      setSelectedBookingId((current) => (current === queryBookingId ? current : queryBookingId));
    }
  }, [queryBookingId, searchParams]);

  const syncMapWithBooking = useCallback(
    (booking: Pick<AssociationBooking, "room_id" | "table_id" | "booking_date" | "booking_time">) => {
      if (typeof booking.room_id === "number") {
        setSelectedRoomId(booking.room_id);
      }
      if (booking.booking_date) {
        setMapDate(booking.booking_date);
        setSelectedCalendarDate(booking.booking_date);
        setAgendaMonth(firstDayOfMonthIso(booking.booking_date));
      }
      if (booking.booking_time) {
        setMapTime(booking.booking_time.slice(0, 5));
      }
      setSelectedMapTableId(typeof booking.table_id === "number" ? booking.table_id : null);
    },
    [],
  );

  useEffect(() => {
    applySeo({
      title: "Prenotazioni & Agenda",
      description: "Agenda operativa con sale, tavoli e mappa 2D per le prenotazioni create dai form.",
      noindex: true,
    });
    void loadInitial();
  }, []);

  useEffect(() => {
    if (!selectedBookingId || locked) {
      setSelectedBooking(null);
      return;
    }
    const controller = new AbortController();
    setSelectedBooking(null);
    fetchOrgAdminBooking(selectedBookingId, controller.signal)
      .then(({ booking }) => {
        if (controller.signal.aborted) return;
        setSelectedBooking(booking);
        setAssignmentRoomId(booking.room_id ?? "");
        setAssignmentTableId(booking.table_id ?? "");
        syncMapWithBooking(booking);
      })
      .catch((err) => {
        if (!controller.signal.aborted)
          showToast({
            tone: "error",
            title: "Dettaglio non disponibile",
            message: err instanceof Error ? err.message : "Errore caricamento prenotazione.",
          });
      });
    return () => controller.abort();
  }, [selectedBookingId, locked, showToast, syncMapWithBooking]);

  useEffect(() => {
    if (!assignmentRoomId || typeof assignmentRoomId !== "number") {
      setAssignmentTables([]);
      setAssignmentTableId("");
      return;
    }
    const focusDate = selectedBooking?.booking_date || null;
    const focusTime = selectedBooking?.booking_time ? selectedBooking.booking_time.slice(0, 5) : null;
    const request = selectedBooking
      ? fetchOrgAdminRoomMap(assignmentRoomId, { date: focusDate, time: focusTime })
      : fetchOrgAdminRoomTables(assignmentRoomId, { includeInactive: true });
    request
      .then((payload) => setAssignmentTables("tables" in payload ? payload.tables : payload.items))
      .catch(() => setAssignmentTables([]));
  }, [assignmentRoomId, selectedBooking?.id, selectedBooking?.booking_date, selectedBooking?.booking_time]);

  useEffect(() => {
    if (!manualDraft.room_id || typeof manualDraft.room_id !== "number") {
      setManualDraftTables([]);
      setManualDraft((prev) => ({ ...prev, table_id: "" }));
      return;
    }
    fetchOrgAdminRoomTables(manualDraft.room_id, { includeInactive: false })
      .then(({ items }) => setManualDraftTables(items))
      .catch(() => setManualDraftTables([]));
  }, [manualDraft.room_id]);

  const bookingsByDay = useMemo(() => {
    const map = new Map<string, AssociationBooking[]>();
    for (const booking of listItems) {
      const dateKey = booking.booking_date || "";
      if (!dateKey) continue;
      const current = map.get(dateKey) || [];
      current.push(booking);
      map.set(dateKey, current);
    }
    for (const [key, value] of map.entries()) {
      value.sort((left, right) => {
        const leftTime = left.booking_time || "";
        const rightTime = right.booking_time || "";
        return leftTime.localeCompare(rightTime);
      });
      map.set(key, value);
    }
    return map;
  }, [listItems]);
  const monthOccupancy = useMemo(
    () =>
      periodDays
        .filter((day) => day.date.startsWith(agendaMonth.slice(0, 7)))
        .reduce(
          (result, day) => ({
            total: result.total + day.total,
            confirmed: result.confirmed + day.confirmed,
            pending: result.pending + day.pending,
            completed: result.completed + day.completed,
          }),
          { total: 0, confirmed: 0, pending: 0, completed: 0 },
        ),
    [periodDays, agendaMonth],
  );
  const activeDayItems = useMemo(
    () => (selectedCalendarDate ? (bookingsByDay.get(selectedCalendarDate) ?? []) : []),
    [bookingsByDay, selectedCalendarDate],
  );
  const selectedRoom = useMemo(
    () => rooms.find((room) => room.id === selectedRoomId) ?? null,
    [rooms, selectedRoomId],
  );

  const eventSlotRange = useMemo(() => {
    const slots = parseBookingSlotText(eventSeriesDraft.time_slots_text);
    return { start: slots[0] || "19:00", end: slots[slots.length - 1] || "23:00" };
  }, [eventSeriesDraft.time_slots_text]);

  const applyEventSlotRange = useCallback((nextRange: { start: string; end: string }) => {
    const slots = buildHalfHourSlots(nextRange.start, nextRange.end);
    if (!slots.length) return;
    setEventSeriesDraft((current) => ({ ...current, time_slots_text: slots.join(", ") }));
  }, []);

  useEffect(() => {
    if (!ready || !selectedCalendarDate || queryBookingId === selectedBookingId) return;
    const items = bookingsByDay.get(selectedCalendarDate) ?? [];
    if (items.length === 0) {
      setSelectedBookingId(null);
      return;
    }
    if (selectedBookingId && !items.some((item) => item.id === selectedBookingId)) {
      setSelectedBookingId(null);
    }
  }, [bookingsByDay, isMobileAgendaViewport, queryBookingId, selectedBookingId, selectedCalendarDate, ready]);

  async function loadInitial() {
    setLoading(true);
    try {
      const [formsResponse, roomsResponse, eventSeriesResponse] = await Promise.all([
        fetchOrgAdminFormSummaries(),
        fetchOrgAdminRooms({ includeInactive: true }),
        fetchOrgAdminBookingEventSeries(),
      ]);
      const nextForms = Array.isArray(formsResponse.items) ? formsResponse.items : [];
      const nextRooms = Array.isArray(roomsResponse.items) ? roomsResponse.items : [];
      setForms(nextForms.filter((item) => item.booking_enabled));
      setRooms(nextRooms);
      setEventSeries(Array.isArray(eventSeriesResponse.items) ? eventSeriesResponse.items : []);
      const firstRoom = nextRooms[0] ?? null;
      setSelectedRoomId(firstRoom?.id ?? null);
      setRoomDraft(
        firstRoom ? { id: firstRoom.id, name: firstRoom.name, is_active: firstRoom.is_active } : emptyRoomDraft(),
      );
      setTableDraft(emptyTableDraft(firstRoom?.id ?? null));
      setLocked(false);
      setReady(true);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Errore caricamento prenotazioni.";
      const isLocked =
        message.toLowerCase().includes("modulo comunicazioni") ||
        message.toLowerCase().includes("richiedono il modulo");
      setLocked(isLocked);
      if (!isLocked) {
        showToast({ tone: "error", title: "Prenotazioni non disponibili", message });
      }
    } finally {
      setLoading(false);
    }
  }

  async function refreshRooms(nextRoomId?: number | null) {
    const { items } = await fetchOrgAdminRooms({ includeInactive: true });
    setRooms(items);
    const roomId = nextRoomId ?? items.find((room) => room.id === selectedRoomId)?.id ?? items[0]?.id ?? null;
    setSelectedRoomId(roomId);
    const room = items.find((item) => item.id === roomId) ?? null;
    setRoomDraft(room ? { id: room.id, name: room.name, is_active: room.is_active } : emptyRoomDraft());
  }

  return {
    setSection,
    selectBooking,
    openEventOverlay,
    openRoomOverlay,
    openTableOverlay,
    closeManagementOverlay,
    syncMapWithBooking,
    bookingsByDay,
    monthOccupancy,
    activeDayItems,
    selectedRoom,
    eventSlotRange,
    applyEventSlotRange,
    refreshRooms,
  };
}
