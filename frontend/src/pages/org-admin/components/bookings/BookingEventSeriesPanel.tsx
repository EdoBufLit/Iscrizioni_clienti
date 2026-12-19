// Extracted from OrgAdminBookings.tsx during Phase 5; behavior unchanged.
import { formatDateTime, summarizeEventSlots, weekdayOptions } from "./bookingUtils";
import type { OrgAdminBookingEventSeries } from "../../../../lib/api";

export function BookingEventSeriesPanel({ items, onCreate, onEdit }: {
  items: OrgAdminBookingEventSeries[];
  onCreate: (weekday?: number) => void;
  onEdit: (item: OrgAdminBookingEventSeries) => void;
}) {
  const otherEvents = items.filter(item => item.recurrence_type !== "weekly" || item.weekday === null || !weekdayOptions[item.weekday])
    .sort((a, b) => (a.specific_date ?? "").localeCompare(b.specific_date ?? ""));
  const renderEvent = (item: OrgAdminBookingEventSeries, showDate = false) => (
    <button key={item.id} type="button" className="booking-catalog__event" onClick={() => onEdit(item)}>
      <span>
        <strong>{item.name}{item.is_default && !item.is_closed ? ", predefinita" : ""}</strong>
        <small>{showDate && item.specific_date ? `${formatDateTime(item.specific_date)} · ` : ""}{summarizeEventSlots(item)}</small>
        {!item.is_active && <span className="booking-catalog__inactive">Disattivata</span>}
      </span>
      <span aria-hidden="true">›</span>
    </button>
  );

  return (
    <section className="booking-catalog">
      <header className="booking-catalog__header">
        <h1>Serate</h1>
        <button type="button" className="btn-primary" onClick={() => onCreate()}>+ Serata</button>
      </header>
      <div className="booking-catalog__week">
        {weekdayOptions.map(({ label: day, value: weekday }) => {
          const events = items.filter(item => item.recurrence_type === "weekly" && item.weekday === weekday);
          return (
            <section key={day} className="booking-catalog__day" aria-label={day}>
              <h2>{day}</h2>
              {events.length ? events.map(item => renderEvent(item)) : (
                <button type="button" className="booking-catalog__event" onClick={() => onCreate(weekday)} aria-label={`Aggiungi serata per ${day.toLowerCase()}`}>
                  <span><strong>Nessuna serata</strong><small>Aggiungi una serata</small></span>
                  <span aria-hidden="true">+</span>
                </button>
              )}
            </section>
          );
        })}
        {otherEvents.length > 0 && (
          <section className="booking-catalog__day booking-catalog__day--dates" aria-label="Date singole">
            <h2>Date singole</h2>
            {otherEvents.map(item => renderEvent(item, true))}
          </section>
        )}
      </div>
    </section>
  );
}
