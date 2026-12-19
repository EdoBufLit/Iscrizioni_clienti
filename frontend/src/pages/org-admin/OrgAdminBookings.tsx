import { AgendaSection } from "./components/bookings/AgendaSection";
import { BookingEventSeriesPanel } from "./components/bookings/BookingEventSeriesPanel";
import { sectionTabs } from "./components/bookings/bookingUtils";
import "./OrgAdminBookings.css";
import Skeleton from "../../components/ui/Skeleton";
import { KpiCard, PageHeader } from "./components/OrgAdminPrimitives";
import { useBookingWorkspace } from "./components/bookings/useBookingWorkspace";
import { BookingRoomSections } from "./components/bookings/BookingRoomSections";
import { ManualBookingDialog } from "./components/bookings/ManualBookingDialog";
import { BookingEventDialog } from "./components/bookings/BookingEventDialog";
import { BookingRoomDialogs } from "./components/bookings/BookingRoomDialogs";
import { BookingDecisionDialogs } from "./components/bookings/BookingDecisionDialogs";

export default function OrgAdminBookings() {
  const workspace = useBookingWorkspace();
  const {
    loading,
    locked,
    section,
    setIsCreatingManual,
    setSection,
    forms,
    monthOccupancy,
    rooms,
    agendaMonth,
    setAgendaMonth,
    isMobileAgendaViewport,
    statusFilter,
    setStatusFilter,
    dayFilter,
    setDayFilter,
    formFilter,
    setFormFilter,
    bookingsByDay,
    dailySummary,
    dayTotal,
    dayPage,
    setDayPage,
    selectedCalendarDate,
    setSelectedCalendarDate,
    activeDayItems,
    selectedBookingId,
    externalBookingTarget,
    selectBooking,
    selectedBooking,
    assignmentRoomId,
    setAssignmentRoomId,
    assignmentTableId,
    setAssignmentTableId,
    assignmentTables,
    handleBookingStatus,
    handleRejectWithoutMessage,
    handleMarkCustomerNoteRead,
    handleBookingDetailsSave,
    handleAssignmentSave,
    handleAssignmentClear,
    requestActionState,
    setRequestConfirmOpen,
    setRequestRejectOpen,
    saving,
    eventSeries,
    openEventOverlay,
  } = workspace.page;
  if (loading) {
    return (
      <div className="container-shell py-8 space-y-4">
        <Skeleton className="h-28 w-full rounded-[1.25rem]" />
        <Skeleton className="h-[38rem] w-full rounded-[1.25rem]" />
      </div>
    );
  }

  if (locked) {
    return (
      <div className="container-shell py-8">
        <div className="rounded-[1.25rem] border border-amber-200 bg-amber-50 px-6 py-6 text-sm text-amber-900">
          <p className="text-xs font-bold uppercase tracking-[0.22em] text-amber-700">Modulo bloccato</p>
          <p className="mt-2">Le Prenotazioni richiedono il modulo Comunicazioni attivo.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="container-shell py-8 md:py-10">
      <div className="booking-admin-page mx-auto max-w-[92rem] space-y-6" data-section={section}>
        {(section === "agenda" || section === "map") && (
          <div className="booking-admin-mobile-head">
            <div>
              <p>Prenotazioni</p>
              <h1>{sectionTabs.find((tab) => tab.key === section)?.label || "Agenda"}</h1>
            </div>
            {section === "agenda" ? (
              <button type="button" onClick={() => setIsCreatingManual(true)}>
                + Prenotazione
              </button>
            ) : null}
          </div>
        )}
        {(section === "agenda" || section === "map") && (
          <div className="booking-admin-page-header">
            <PageHeader
              eyebrow="Prenotazioni"
              title="Agenda prenotazioni"
              subtitle="Visualizza, gestisci e organizza prenotazioni, sale e tavoli."
              actions={
                <button type="button" onClick={() => setIsCreatingManual(true)} className="btn-primary">
                  + Nuova prenotazione
                </button>
              }
            />
          </div>
        )}

        <section className="booking-admin-tabs-shell rounded-[0.85rem] border border-slate-200 bg-white p-3 shadow-sm">
          <div
            className={
              section === "agenda" || section === "map"
                ? "grid gap-4 xl:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)] xl:items-center"
                : undefined
            }
          >
            <nav className="booking-admin-tabs flex gap-1 overflow-x-auto rounded-[0.7rem] bg-slate-50 p-1 scrollbar-hide">
              {sectionTabs.map((tab) => (
                <button
                  key={tab.key}
                  type="button"
                  aria-pressed={section === tab.key}
                  onClick={() => setSection(tab.key)}
                  className={`whitespace-nowrap rounded-[0.6rem] px-5 py-2.5 text-sm font-semibold transition ${
                    section === tab.key
                      ? "bg-brand text-white shadow-sm"
                      : "text-slate-600 hover:bg-white hover:text-slate-900"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </nav>
            {(section === "agenda" || section === "map") && (
              <div className="booking-top-kpis grid gap-3 sm:grid-cols-4">
                <KpiCard label="Form booking" value={forms.length} tone="success" />
                <KpiCard label="Prenotazioni mese" value={monthOccupancy.total} tone="info" />
                <KpiCard label="Da confermare" value={monthOccupancy.pending} tone="warning" />
                <KpiCard
                  label="Sale attive"
                  value={rooms.filter((room) => room.is_active).length}
                  tone="success"
                />
              </div>
            )}
          </div>
        </section>

        <div key={section} className="booking-tab-enter">
          {section === "agenda" && (
            <div className="booking-admin-section booking-admin-section--agenda space-y-6">
              <AgendaSection
                agendaMonth={agendaMonth}
                setAgendaMonth={setAgendaMonth}
                isMobileAgendaViewport={isMobileAgendaViewport}
                statusFilter={statusFilter}
                setStatusFilter={setStatusFilter}
                dayFilter={dayFilter}
                setDayFilter={setDayFilter}
                formFilter={formFilter}
                setFormFilter={setFormFilter}
                forms={forms}
                bookingsByDay={bookingsByDay}
                dailySummary={dailySummary}
                dayTotal={dayTotal}
                dayPage={dayPage}
                setDayPage={setDayPage}
                selectedCalendarDate={selectedCalendarDate}
                setSelectedCalendarDate={setSelectedCalendarDate}
                activeDayItems={activeDayItems}
                selectedBookingId={selectedBookingId}
                externalBookingTarget={externalBookingTarget}
                setSelectedBookingId={selectBooking}
                selectedBooking={selectedBooking}
                rooms={rooms}
                assignmentRoomId={assignmentRoomId}
                setAssignmentRoomId={setAssignmentRoomId}
                assignmentTableId={assignmentTableId}
                setAssignmentTableId={setAssignmentTableId}
                assignmentTables={assignmentTables}
                onStatusChange={handleBookingStatus}
                onRejectWithoutMessage={handleRejectWithoutMessage}
                onMarkCustomerNoteRead={handleMarkCustomerNoteRead}
                onSaveDetails={handleBookingDetailsSave}
                onSaveAssignment={handleAssignmentSave}
                onClearAssignment={handleAssignmentClear}
                requestActionState={requestActionState}
                onOpenRequestConfirm={setRequestConfirmOpen}
                onOpenRequestReject={setRequestRejectOpen}
                saving={saving}
              />
            </div>
          )}

          {section === "events" && (
            <BookingEventSeriesPanel
              items={eventSeries}
              onCreate={(weekday) => openEventOverlay(undefined, weekday)}
              onEdit={openEventOverlay}
            />
          )}

          <BookingRoomSections {...workspace.roomsPanel} />
        </div>
      </div>

      <ManualBookingDialog {...workspace.create} />
      <BookingEventDialog {...workspace.eventEditor} />
      <BookingRoomDialogs {...workspace.roomEditor} />
      <BookingDecisionDialogs {...workspace.dialogs} />
    </div>
  );
}
