// Extracted from OrgAdminBookings.tsx during Phase 5; behavior unchanged.
import type { BookingDetailsDraft, BookingDetailsUpdate } from "./bookingTypes";
import { bookingDetailsDraftFromBooking, formatDateTime, inputClass } from "./bookingUtils";
import type { AssociationBooking } from "../../../../lib/api";
import { useEffect, useState } from "react";

export function BookingQuickEdit(props: {
  booking: AssociationBooking;
  onSave: (payload: BookingDetailsUpdate) => void;
  saving: boolean;
  defaultOpen?: boolean;
}) {
  const [draft, setDraft] = useState<BookingDetailsDraft>(() => bookingDetailsDraftFromBooking(props.booking));
  const [open, setOpen] = useState(Boolean(props.defaultOpen));
  const [error, setError] = useState("");

  useEffect(() => {
    setDraft(bookingDetailsDraftFromBooking(props.booking));
    setOpen(Boolean(props.defaultOpen));
    setError("");
  }, [
    props.booking.id,
    props.booking.customer_name,
    props.booking.customer_email,
    props.booking.customer_phone,
    props.booking.booking_date,
    props.booking.booking_time,
    props.booking.party_size,
    props.booking.notes,
    props.defaultOpen,
  ]);

  const normalizedPartySize = draft.party_size.trim() ? Number(draft.party_size) : null;
  const changed = (
    draft.customer_name.trim() !== (props.booking.customer_name || "")
    || (draft.customer_email.trim() || null) !== (props.booking.customer_email || null)
    || (draft.customer_phone.trim() || null) !== (props.booking.customer_phone || null)
    || (draft.booking_date || null) !== (props.booking.booking_date || null)
    || (draft.booking_time || null) !== (props.booking.booking_time ? props.booking.booking_time.slice(0, 5) : null)
    || normalizedPartySize !== (props.booking.party_size || null)
    || (draft.notes.trim() || null) !== (props.booking.notes || null)
  );

  function updateDraft(field: keyof BookingDetailsDraft, value: string) {
    setDraft((current) => ({ ...current, [field]: value }));
  }

  function saveDetails() {
    const customerName = draft.customer_name.trim();
    if (!customerName) {
      setError("Inserisci il nome della prenotazione.");
      return;
    }
    if (draft.party_size.trim() && (!Number.isInteger(normalizedPartySize) || Number(normalizedPartySize) < 1)) {
      setError("Inserisci un numero persone valido.");
      return;
    }
    setError("");
    props.onSave({
      customer_name: customerName,
      customer_email: draft.customer_email.trim() || null,
      customer_phone: draft.customer_phone.trim() || null,
      booking_date: draft.booking_date || null,
      booking_time: draft.booking_time || null,
      party_size: normalizedPartySize,
      notes: draft.notes.trim() || null,
    });
  }

  const editBody = (
    <>
      <div className="booking-quick-edit__grid">
        <label>
          <span>Nome</span>
          <input className={inputClass} value={draft.customer_name} onChange={(event) => updateDraft("customer_name", event.target.value)} />
        </label>
        <label>
          <span>Email</span>
          <input className={inputClass} type="email" value={draft.customer_email} onChange={(event) => updateDraft("customer_email", event.target.value)} />
        </label>
        <label>
          <span>Numero</span>
          <input className={inputClass} type="tel" value={draft.customer_phone} onChange={(event) => updateDraft("customer_phone", event.target.value)} placeholder="+39 333 0000000" />
        </label>
        <label>
          <span>Giorno</span>
          <input className={inputClass} type="date" value={draft.booking_date} onChange={(event) => updateDraft("booking_date", event.target.value)} />
        </label>
        <label>
          <span>Orario</span>
          <input className={inputClass} type="time" step={300} value={draft.booking_time} onChange={(event) => updateDraft("booking_time", event.target.value)} />
        </label>
        <label>
          <span>Persone</span>
          <input className={inputClass} type="number" min={1} value={draft.party_size} onChange={(event) => updateDraft("party_size", event.target.value)} />
        </label>
        <label className="booking-quick-edit__notes">
          <span>Note interne</span>
          <textarea className={`${inputClass} min-h-[82px]`} value={draft.notes} onChange={(event) => updateDraft("notes", event.target.value)} />
        </label>
      </div>
      {error ? <p className="booking-quick-edit__error">{error}</p> : null}
      <button type="button" onClick={saveDetails} disabled={props.saving || !changed}>
        {props.saving ? "Salvataggio..." : "Salva modifiche"}
      </button>
    </>
  );

  if (props.defaultOpen) {
    return (
      <section className="booking-quick-edit booking-quick-edit--inline">
        <div className="booking-quick-edit__inline-head">
          <span>Dettagli prenotazione</span>
          <small>{formatDateTime(props.booking.booking_date, props.booking.booking_time)} - {props.booking.party_size || "-"} pax</small>
        </div>
        {editBody}
      </section>
    );
  }

  return (
    <details className="booking-quick-edit" open={open} onToggle={(event) => setOpen(event.currentTarget.open)}>
      <summary>
        <span>Modifica prenotazione</span>
        <small>{formatDateTime(props.booking.booking_date, props.booking.booking_time)} - {props.booking.party_size || "-"} pax</small>
      </summary>
      {editBody}
    </details>
  );
}
