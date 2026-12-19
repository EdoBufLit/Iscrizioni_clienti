import { useState, useCallback, useEffect, useRef } from "react";
import { useToast } from "../../../../components/ui/ToastProvider";
import { fetchOrgAdminBookingsAgendaDay, fetchOrgAdminBookingSummary, type AssociationBooking, type BookingDaySummary } from "../../../../lib/api";
import type { DayStatusFilter } from "./bookingTypes";
import { addDaysIso, firstDayOfMonthIso, toDateKey, todayIso } from "./bookingUtils";

export function useBookingAgenda(locked: boolean, queryBookingId: number | null, initialDate: string | null) {
  const { showToast } = useToast();
  const [statusFilter, setStatusFilter] = useState("");
  const [dayFilter, setDayFilterValue] = useState<DayStatusFilter>(queryBookingId ? "all" : "pending");
  const [formFilter, setFormFilter] = useState<number | "">("");
  const [listItems, setListItems] = useState<AssociationBooking[]>([]);
  const [periodDays, setPeriodDays] = useState<BookingDaySummary[]>([]);
  const [dayTotal, setDayTotal] = useState(0);
  const [dayPage, setDayPage] = useState(0);
  const setDayFilter = useCallback((filter: DayStatusFilter) => {
    setDayFilterValue(filter);
    setDayPage(0);
  }, []);
  const bookingsController = useRef<AbortController | null>(null);
  const summaryController = useRef<AbortController | null>(null);
  const dayGeneration = useRef(0);
  const summaryGeneration = useRef(0);
  const [selectedCalendarDate, setSelectedCalendarDate] = useState<string | null>(initialDate || todayIso());

  useEffect(() => {
    if (locked) return;
    void loadDay();
    return () => { bookingsController.current?.abort(); };
  }, [statusFilter, formFilter, locked, selectedCalendarDate, dayPage, dayFilter]);

  useEffect(() => {
    if (locked) return;
    void loadSummary();
    return () => { summaryController.current?.abort(); };
  }, [statusFilter, formFilter, locked, selectedCalendarDate]);

  useEffect(() => { setDayPage(0); }, [selectedCalendarDate, statusFilter, formFilter]);

  async function loadDay() {
    bookingsController.current?.abort();
    const controller = new AbortController();
    bookingsController.current = controller;
    const generation = ++dayGeneration.current;
    const focusDate = selectedCalendarDate || todayIso();
    try {
      const response = await fetchOrgAdminBookingsAgendaDay({
        date: focusDate,
        status: statusFilter || undefined,
        formId: formFilter || null,
        queue: dayFilter === "all" ? undefined : dayFilter,
        limit: 100,
        offset: dayPage * 100,
        signal: controller.signal,
      });
      if (controller.signal.aborted || generation !== dayGeneration.current) return;
      setListItems(Array.isArray(response.items) ? response.items : []);
      setDayTotal(response.total);
    } catch (err) {
      if (controller.signal.aborted || generation !== dayGeneration.current) return;
      showToast({ tone: "error", title: "Agenda non disponibile",
        message: err instanceof Error ? err.message : "Errore caricamento prenotazioni." });
    }
  }

  async function loadSummary() {
    summaryController.current?.abort();
    const controller = new AbortController();
    summaryController.current = controller;
    const generation = ++summaryGeneration.current;
    const focusDate = selectedCalendarDate || todayIso();
    const monthStart = firstDayOfMonthIso(focusDate);
    const nextMonth = new Date(`${monthStart}T12:00:00`);
    nextMonth.setMonth(nextMonth.getMonth() + 1);
    const monthEnd = addDaysIso(toDateKey(nextMonth), -1);
    const dateFrom = [monthStart, addDaysIso(focusDate, -2)].sort()[0];
    const dateTo = [monthEnd, addDaysIso(focusDate, 4)].sort()[1];
    try {
      const summary = await fetchOrgAdminBookingSummary({
        dateFrom,
        dateTo,
        status: statusFilter || undefined,
        formId: formFilter || null,
        signal: controller.signal,
      });
      if (controller.signal.aborted || generation !== summaryGeneration.current) return;
      setPeriodDays(Array.isArray(summary.days) ? summary.days : []);
    } catch (err) {
      if (controller.signal.aborted || generation !== summaryGeneration.current) return;
      showToast({ tone: "error", title: "Agenda non disponibile",
        message: err instanceof Error ? err.message : "Errore caricamento prenotazioni." });
    }
  }

  async function loadBookings() {
    await Promise.all([loadDay(), loadSummary()]);
  }

  return {
    statusFilter,
    setStatusFilter,
    formFilter,
    setFormFilter,
    dayFilter,
    setDayFilter,
    listItems,
    setListItems,
    periodDays,
    dayTotal,
    dayPage,
    setDayPage,
    selectedCalendarDate,
    setSelectedCalendarDate,
    loadBookings,
    cancelDayRequest: () => bookingsController.current?.abort(),
  };
}
