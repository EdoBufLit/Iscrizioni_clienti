// Extracted from OrgAdminBookings.tsx during Phase 5; behavior unchanged.
import type { AssociationBooking } from "../../../../lib/api";

export function ReminderResponseIndicator({ booking }: { booking: AssociationBooking }) {
  const response = booking.customer_reminder_response;
  if (!response) return null;
  const status = response.status === "note" && booking.has_unreviewed_customer_note ? "note" : response.status;
  if (status !== "confirmed" && status !== "cancelled" && status !== "note") return null;
  const label =
    status === "confirmed"
      ? "Confermata dal cliente"
      : status === "cancelled"
        ? "Annullata dal cliente"
        : "Note cliente da leggere";
  return (
    <span className={`booking-reminder-indicator is-${status}`} title={label} aria-label={label}>
      <span aria-hidden="true" />
      <em>{label}</em>
    </span>
  );
}

export function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block text-sm font-medium text-slate-700">
      {label}
      {children}
    </label>
  );
}

export function Toggle({
  label,
  checked,
  onChange,
  disabled = false,
}: {
  label: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
  disabled?: boolean;
}) {
  return (
    <label className={`theme-card-muted flex items-center gap-3 rounded-[1rem] px-4 py-3 text-sm text-slate-700 ${disabled ? "opacity-60" : ""}`}>
      <input type="checkbox" checked={checked} disabled={disabled} onChange={(event) => onChange(event.target.checked)} />
      {label}
    </label>
  );
}

export function EmptyState({ message }: { message: string }) {
  return (
    <div className="rounded-[1.25rem] bg-slate-50 p-8 text-center ring-1 ring-inset ring-slate-200/60 border-dashed shadow-sm">
      <p className="text-sm font-medium text-slate-500">{message}</p>
    </div>
  );
}

export function ActionRow({ primaryLabel, secondaryLabel, onPrimary, onSecondary, busy }: { primaryLabel: string; secondaryLabel: string; onPrimary: () => void; onSecondary: () => void; busy: boolean; }) {
  return (
    <div className="flex gap-3 pt-4 border-t border-slate-100">
      <button type="button" onClick={onPrimary} disabled={busy} className="btn-primary flex-1 !rounded-full text-sm font-semibold">
        {primaryLabel}
      </button>
      <button type="button" onClick={onSecondary} disabled={busy} className="btn-secondary !rounded-full px-5 text-sm font-semibold text-rose-600 hover:text-rose-700 hover:bg-rose-50">
        {secondaryLabel}
      </button>
    </div>
  );
}
