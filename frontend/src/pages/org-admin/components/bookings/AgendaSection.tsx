// Extracted from OrgAdminBookings.tsx during Phase 5; behavior unchanged.
import { BookingDetailPanel } from "./BookingDetailPanel";
import { EmptyState } from "./bookingPrimitives";
import { DayBookingRow } from "./BookingRow";
import type { BookingDetailsUpdate, DayStatusFilter } from "./bookingTypes";
import { addDaysIso, bookingStatuses, buildDayRail, dayStatusFilters, firstDayOfMonthIso, formatDate, formatMobileDayTitle, formatStatusLabel, matchesDayStatusFilter, todayIso } from "./bookingUtils";
import BottomSheet from "../../../../components/ui/BottomSheet";
import type { BookingDaySummary, AssociationBooking, AssociationFormSummary, AssociationRoom, AssociationRoomTable } from "../../../../lib/api";
import { useEffect, useMemo, useState } from "react";

export function AgendaSection(props: {
  agendaMonth: string;
  setAgendaMonth: (value: string) => void;
  isMobileAgendaViewport: boolean;
  statusFilter: string;
  setStatusFilter: (value: string) => void;
  dayFilter: DayStatusFilter;
  setDayFilter: (value: DayStatusFilter) => void;
  formFilter: number | "";
  setFormFilter: (value: number | "") => void;
  forms: AssociationFormSummary[];
  bookingsByDay: Map<string, AssociationBooking[]>;
  dailySummary: Map<string, BookingDaySummary>;
  dayTotal: number; dayPage: number; setDayPage: (page: number) => void;
  selectedCalendarDate: string | null;
  setSelectedCalendarDate: (value: string | null) => void;
  activeDayItems: AssociationBooking[];
  selectedBookingId: number | null;
  externalBookingTarget: number | null;
  setSelectedBookingId: (id: number | null) => void;
  selectedBooking: AssociationBooking | null;
  rooms: AssociationRoom[];
  assignmentRoomId: number | "";
  setAssignmentRoomId: (value: number | "") => void;
  assignmentTableId: number | "";
  setAssignmentTableId: (value: number | "") => void;
  assignmentTables: AssociationRoomTable[];
  onStatusChange: (status: string) => void;
  onRejectWithoutMessage: () => void;
  onMarkCustomerNoteRead: () => void;
  onSaveDetails: (payload: BookingDetailsUpdate) => void;
  onSaveAssignment: () => void;
  onClearAssignment: () => void;
  requestActionState: "idle" | "loading" | "success" | "error";
  onOpenRequestConfirm: (value: false | "confirmed" | "pending") => void;
  onOpenRequestReject: (value: boolean) => void;
  saving: string;
}) {
  const activeDayIsToday = props.selectedCalendarDate === todayIso();
  const mobileActionDayItems = props.activeDayItems;
  const selectedSummary = props.dailySummary.get(props.selectedCalendarDate || todayIso());
  const dayPending = selectedSummary?.request_pending ?? 0;
  const dayCovers = selectedSummary?.party_size ?? 0;
  const filteredDayItems = mobileActionDayItems.filter((booking) => matchesDayStatusFilter(booking, props.dayFilter));
  const selectedDateKey = props.selectedCalendarDate || todayIso();
  const dayRail = useMemo(() => buildDayRail(selectedDateKey), [selectedDateKey]);
  const selectedDayTotal = selectedSummary?.total ?? 0;
  const selectedDayPending = selectedSummary?.request_pending ?? 0;
  const selectedDayConfirmed = selectedSummary?.confirmed ?? 0;
  const [detailSheetOpen, setDetailSheetOpen] = useState(false);
  useEffect(() => {
    if (props.isMobileAgendaViewport && props.externalBookingTarget && props.selectedBookingId === props.externalBookingTarget && props.selectedBooking?.id === props.externalBookingTarget) {
      setDetailSheetOpen(true);
    }
  }, [props.isMobileAgendaViewport, props.externalBookingTarget, props.selectedBookingId, props.selectedBooking?.id]);

  const selectDay = (dateKey: string, expandFirstBooking = false) => {
    const items = props.bookingsByDay.get(dateKey) ?? [];
    props.setSelectedCalendarDate(dateKey);
    props.setSelectedBookingId(expandFirstBooking ? items[0]?.id ?? null : null);
    props.setAgendaMonth(firstDayOfMonthIso(dateKey));
    if (window.matchMedia("(max-width: 720px)").matches) {
      window.requestAnimationFrame(() => {
        document.querySelector(".booking-day-panel")?.scrollIntoView({ block: "start", behavior: "auto" });
      });
    }
  };

  const handleSelectBooking = (bookingId: number) => {
    if (props.isMobileAgendaViewport) {
      props.setSelectedBookingId(bookingId);
      setDetailSheetOpen(true);
    } else {
      const isExpanded = props.selectedBookingId === bookingId;
      props.setSelectedBookingId(isExpanded ? null : bookingId);
    }
  };

  const closeDetailSheet = () => {
    setDetailSheetOpen(false);
    props.setSelectedBookingId(null);
  };

  return (
    <section className="booking-agenda-stack space-y-8">
        <div className="booking-request-workbench">
          <div className="booking-day-rail" aria-label="Giorni agenda">
            {dayRail.map(({ dateKey, date }) => {
              const count = props.dailySummary.get(dateKey)?.total ?? 0;
              const isSelected = dateKey === selectedDateKey;
              const isToday = dateKey === todayIso();
              return (
                <button
                  key={dateKey}
                  type="button"
                  className={`booking-day-rail__item ${isSelected ? "is-selected" : ""}`}
                  onClick={() => selectDay(dateKey, true)}
                >
                  <span>{date.toLocaleDateString("it-IT", { weekday: "short" }).replace(".", "")}</span>
                  <strong>{date.getDate()}</strong>
                  <small>{date.toLocaleDateString("it-IT", { month: "short" }).replace(".", "")}</small>
                  {isToday ? <em>Oggi</em> : null}
                  {count > 0 ? <b>{count}</b> : null}
                </button>
              );
            })}
          </div>
          <div className="booking-request-strip">
            <div>
              <p>Richieste prenotazione</p>
              <strong>
                {selectedDayPending}/{selectedDayTotal}
              </strong>
            </div>
            <div className="booking-request-strip__rooms">
              <span>{selectedDayConfirmed} confermate</span>
              <span>{selectedDayPending} in attesa</span>
              <span>{dayCovers} persone</span>
            </div>
          </div>
        </div>

        <div className="booking-agenda-toolbar">
          <div className="booking-agenda-toolbar__day">
            <button type="button" aria-label="Giorno precedente" onClick={() => selectDay(addDaysIso(selectedDateKey, -1))}>
              &lsaquo;
            </button>
            <input
              type="date"
              aria-label="Scegli giorno agenda"
              value={selectedDateKey}
              onChange={(event) => {
                if (event.target.value) selectDay(event.target.value);
              }}
            />
            {!activeDayIsToday ? (
              <button type="button" onClick={() => selectDay(todayIso())}>
                Oggi
              </button>
            ) : null}
            <button type="button" aria-label="Giorno successivo" onClick={() => selectDay(addDaysIso(selectedDateKey, 1))}>
              &rsaquo;
            </button>
          </div>
          <div className="booking-agenda-toolbar__filters">
            <select value={props.statusFilter} onChange={(event) => props.setStatusFilter(event.target.value)}>
              <option value="">Tutti gli stati</option>
              {bookingStatuses.map((status) => <option key={status} value={status}>{formatStatusLabel(status)}</option>)}
            </select>
            <select value={props.formFilter} onChange={(event) => props.setFormFilter(event.target.value ? Number(event.target.value) : "")}>
              <option value="">Tutti i form</option>
              {props.forms.map((form) => <option key={form.id} value={form.id}>{form.title}</option>)}
            </select>
          </div>
        </div>

        {props.selectedCalendarDate ? (
          <section className="booking-day-panel" aria-live="polite">
            <header className="booking-day-panel__header">
              <div>
                <p className="booking-day-panel__eyebrow">{formatDate(props.selectedCalendarDate)}</p>
                <h2 className="booking-day-panel__title">
                  <span className="booking-day-panel__title-desktop">Prenotazioni</span>
                  <span className="booking-day-panel__title-mobile">
                    {formatMobileDayTitle(props.selectedCalendarDate)}
                  </span>
                </h2>
              </div>
              <div className="booking-mobile-day-rail" aria-label="Giorni agenda">
                {dayRail.map(({ dateKey, date }) => {
                  const count = props.dailySummary.get(dateKey)?.total ?? 0;
                  const isSelected = dateKey === selectedDateKey;
                  const isToday = dateKey === todayIso();
                  return (
                    <button
                      key={dateKey}
                      type="button"
                      className={`booking-mobile-day-rail__item ${isSelected ? "is-selected" : ""}`}
                      onClick={() => selectDay(dateKey, true)}
                    >
                      <span>{date.toLocaleDateString("it-IT", { weekday: "short" }).replace(".", "")}</span>
                      <strong>{date.getDate()}</strong>
                      <small>{date.toLocaleDateString("it-IT", { month: "short" }).replace(".", "")}</small>
                      {isToday ? <em>Oggi</em> : null}
                      {count > 0 ? <b>{count}</b> : null}
                    </button>
                  );
                })}
              </div>
              <button
                type="button"
                className="booking-day-panel__close"
                aria-label="Chiudi dettaglio giornata"
                onClick={() => {
                  props.setSelectedCalendarDate(null);
                  props.setSelectedBookingId(null);
                }}
              >
                X
              </button>
            </header>

            <div className="booking-day-panel__stats">
              <span>{selectedSummary?.total ?? props.dayTotal} totali</span>
              <span>{dayPending} da confermare</span>
              <span>{dayCovers} coperti</span>
            </div>

              {props.dayTotal > 100 ? <nav className="flex items-center gap-3 px-4 py-3" aria-label="Pagine prenotazioni">
              <button type="button" className="btn-secondary" disabled={props.dayPage === 0} onClick={() => props.setDayPage(props.dayPage - 1)}>Precedente</button>
              <span>Pagina {props.dayPage + 1} di {Math.ceil(props.dayTotal / 100)}</span>
              <button type="button" className="btn-secondary" disabled={(props.dayPage + 1) * 100 >= props.dayTotal} onClick={() => props.setDayPage(props.dayPage + 1)}>Successiva</button>
            </nav> : null}
            <div className="booking-day-panel__filters" role="tablist" aria-label="Filtra prenotazioni del giorno">
                {dayStatusFilters.map((filter) => (
                  <button
                    key={filter.key}
                    type="button"
                    role="tab"
                    aria-selected={props.dayFilter === filter.key}
                    aria-controls="booking-day-list-panel"
                    id={`booking-day-filter-${filter.key}`}
                    className={props.dayFilter === filter.key ? "is-active" : ""}
                    onClick={() => props.setDayFilter(filter.key)}
                  >
                    {filter.label}
                    {props.isMobileAgendaViewport ? (
                      <span>
                        {filter.key === "pending"
                          ? dayPending
                          : filter.key === "managed"
                            ? selectedDayTotal - dayPending
                            : selectedDayTotal}
                      </span>
                    ) : null}
                  </button>
                ))}
              </div>

            <div
              className="booking-day-list"
              id="booking-day-list-panel"
              role="tabpanel"
              aria-labelledby={props.isMobileAgendaViewport ? undefined : `booking-day-filter-${props.dayFilter}`}
            >
              {filteredDayItems.length === 0 ? (
                <EmptyState
                  message={
                    props.isMobileAgendaViewport
                      ? props.dayFilter === "pending"
                        ? "Nessuna richiesta da confermare."
                        : "Nessuna prenotazione in questo filtro."
                      : "Nessuna prenotazione in questo filtro."
                  }
                />
              ) : (
                filteredDayItems.map((booking) => {
                  const isExpanded = !props.isMobileAgendaViewport && props.selectedBookingId === booking.id;
                  const isDetailLoaded = props.selectedBooking?.id === booking.id;
                  return (
                    <DayBookingRow
                      key={booking.id}
                      booking={booking}
                      expanded={isExpanded}
                      selectedBooking={isDetailLoaded ? props.selectedBooking : null}
                      onSelect={() => handleSelectBooking(booking.id)}
                      detail={
                        isDetailLoaded && !props.isMobileAgendaViewport ? (
                          <BookingDetailPanel
                            selectedBooking={props.selectedBooking}
                            rooms={props.rooms}
                            assignmentRoomId={props.assignmentRoomId}
                            setAssignmentRoomId={props.setAssignmentRoomId}
                            assignmentTableId={props.assignmentTableId}
                            setAssignmentTableId={props.setAssignmentTableId}
                            assignmentTables={props.assignmentTables}
                            onStatusChange={props.onStatusChange}
                            onRejectWithoutMessage={props.onRejectWithoutMessage}
                            onMarkCustomerNoteRead={props.onMarkCustomerNoteRead}
                            onSaveDetails={props.onSaveDetails}
                            onSaveAssignment={props.onSaveAssignment}
                            onClearAssignment={props.onClearAssignment}
                            requestActionState={props.requestActionState}
                            onOpenRequestConfirm={props.onOpenRequestConfirm}
                            onOpenRequestReject={props.onOpenRequestReject}
                            saving={props.saving}
                            mobileOnly={props.isMobileAgendaViewport}
                          />
                        ) : (
                          <div className="booking-row-loading">Caricamento dettaglio...</div>
                        )
                      }
                    />
                  );
                })
              )}
            </div>
           </section>
        ) : null}

        {props.isMobileAgendaViewport && detailSheetOpen && props.selectedBooking ? (
          <BottomSheet open={detailSheetOpen} onClose={closeDetailSheet} title="Dettaglio prenotazione">
            <div className="space-y-4 pb-6">
              <BookingDetailPanel
                selectedBooking={props.selectedBooking}
                rooms={props.rooms}
                assignmentRoomId={props.assignmentRoomId}
                setAssignmentRoomId={props.setAssignmentRoomId}
                assignmentTableId={props.assignmentTableId}
                setAssignmentTableId={props.setAssignmentTableId}
                assignmentTables={props.assignmentTables}
                onStatusChange={props.onStatusChange}
                onRejectWithoutMessage={props.onRejectWithoutMessage}
                onMarkCustomerNoteRead={props.onMarkCustomerNoteRead}
                onSaveDetails={props.onSaveDetails}
                onSaveAssignment={props.onSaveAssignment}
                onClearAssignment={props.onClearAssignment}
                requestActionState={props.requestActionState}
                onOpenRequestConfirm={props.onOpenRequestConfirm}
                onOpenRequestReject={props.onOpenRequestReject}
                saving={props.saving}
                mobileOnly
              />
            </div>
          </BottomSheet>
        ) : null}
      </section>
  );
}
