// Extracted from OrgAdminBookings.tsx during Phase 5; behavior unchanged.
import { ReminderResponseIndicator } from "./bookingPrimitives";
import { bookingCardToneClass, bookingDisplayName, bookingStatusChipClass, bookingStatusDotClass, formatBookingTable, formatStatusLabel, initialsFromName, isFormLinkedBooking } from "./bookingUtils";
import type { AssociationBooking } from "../../../../lib/api";

export function DayBookingRow({
  booking,
  expanded,
  selectedBooking,
  onSelect,
  detail,
}: {
  booking: AssociationBooking;
  expanded: boolean;
  selectedBooking: AssociationBooking | null;
  onSelect: () => void;
  detail: React.ReactNode;
}) {
  const isFormRequest = isFormLinkedBooking(booking);
  const displayName = bookingDisplayName(booking);
  return (
    <article className={`booking-day-row ${bookingCardToneClass(booking)} ${expanded ? "is-expanded" : ""}`} data-booking-id={booking.id}>
      <button type="button" className="booking-day-row__summary" onClick={onSelect} aria-expanded={expanded}>
        <span className="booking-day-row__avatar">{initialsFromName(displayName)}</span>
        <span className="booking-day-row__main">
          <span className="booking-day-row__topline">
            <span>{booking.party_size || "-"} pax</span>
            <span>{(booking.booking_time || "--:--").slice(0, 5)}</span>
            {isFormRequest ? <span className="booking-day-row__form-icon" title="Richiesta da form" aria-label="Richiesta da form" /> : null}
          </span>
          <span className="booking-day-row__name-line">
            <span className="booking-day-row__name">{displayName}</span>
            <ReminderResponseIndicator booking={booking} />
            {isFormRequest ? <span className="booking-day-row__request-badge">Richiesta form</span> : null}
          </span>
          <span className="booking-day-row__meta">
            {formatBookingTable(booking)}
          </span>
          {expanded && selectedBooking ? (
            <span className="booking-day-row__contact">{selectedBooking.customer_email || selectedBooking.customer_phone || "Contatto non disponibile"}</span>
          ) : null}
        </span>
        <span className="booking-day-row__side">
          <span className={bookingStatusDotClass(booking.status)} aria-hidden="true" />
          <span className={bookingStatusChipClass(booking.status)}>{formatStatusLabel(booking.status)}</span>
          <span className="booking-day-row__pax">- {booking.party_size || "-"} pax</span>
        </span>
        <span className="booking-day-row__chevron" aria-hidden="true">v</span>
      </button>
      <div className="booking-day-row__expanded" aria-hidden={!expanded}>{expanded ? detail : null}</div>
    </article>
  );
}
