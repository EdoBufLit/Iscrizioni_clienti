// Extracted from OrgAdminBookings.tsx during Phase 5; behavior unchanged.
import { BookingAssignmentPicker, BookingServiceStatusControls } from "./BookingControls";
import { ActionRow } from "./bookingPrimitives";
import { BookingQuickEdit } from "./BookingQuickEdit";
import type { BookingDetailsUpdate } from "./bookingTypes";
import { bookingStatusChipClass, formatBookingTable, formatDateTime, formatStatusLabel, isBookingRequestFactField, requestStatusMeta } from "./bookingUtils";
import type { AssociationBooking, AssociationRoom, AssociationRoomTable } from "../../../../lib/api";
import { useEffect, useRef } from "react";

export function BookingDetailPanel(props: {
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
  mobileOnly?: boolean;
}) {
  if (!props.selectedBooking) {
    return <div className="rounded-[0.85rem] border border-dashed border-slate-200 bg-slate-50/50 p-6 text-center text-sm text-slate-500">Seleziona una prenotazione dal calendario per vedere dettaglio, stato e assegnazione tavolo.</div>;
  }

  const requestMeta = requestStatusMeta(props.selectedBooking.request_status);
  const requestPayloadSummary = props.selectedBooking.request_payload_summary ?? [];
  const compactRequestFields = requestPayloadSummary
    .filter((field) => !isBookingRequestFactField(field))
    .slice(0, 4);
  const contactLabel = props.selectedBooking.customer_phone ? "Telefono" : props.selectedBooking.customer_email ? "Email" : "";
  const contactValue = props.selectedBooking.customer_phone || props.selectedBooking.customer_email || "";
  const showMobileLinkedRequestOnly = Boolean(props.mobileOnly && props.selectedBooking.submission_id);
  const showMobileAssignment = Boolean(
    showMobileLinkedRequestOnly
      && (props.selectedBooking.request_status === "confirmed"
        || props.selectedBooking.status === "confirmed"
        || props.selectedBooking.status === "seated"
        || props.selectedBooking.status === "completed"),
  );
  const mobileCardRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!showMobileLinkedRequestOnly || showMobileAssignment || !mobileCardRef.current) return;
    window.requestAnimationFrame(() => {
      mobileCardRef.current?.scrollIntoView({ block: "start", behavior: "auto" });
    });
  }, [props.selectedBooking.id, showMobileAssignment, showMobileLinkedRequestOnly]);

  return (
    <div className="space-y-6">
      {props.selectedBooking.submission_id ? (
        <div ref={mobileCardRef} className="booking-request-mobile-card">
          <div className="booking-request-mobile-card__header">
            <div>
              <p className="booking-request-mobile-card__eyebrow">Richiesta form</p>
              <h3>{props.selectedBooking.customer_name}</h3>
              <p>{props.selectedBooking.source_form?.title || "Form prenotazione"}</p>
            </div>
            <span className={requestMeta.className}>{requestMeta.label}</span>
          </div>

          <BookingServiceStatusControls
            booking={props.selectedBooking}
            onStatusChange={props.onStatusChange}
            saving={Boolean(props.saving) || props.requestActionState === "loading"}
            compact
          />

          <div className="booking-request-mobile-card__facts">
            <span>
              <small>Quando</small>
              <strong>{formatDateTime(props.selectedBooking.booking_date, props.selectedBooking.booking_time)}</strong>
            </span>
            <span>
              <small>Persone</small>
              <strong>{props.selectedBooking.party_size || "-"}</strong>
            </span>
            {props.selectedBooking.event_summary ? (
              <span>
                <small>Serata</small>
                <strong>{props.selectedBooking.event_summary}</strong>
              </span>
            ) : null}
            {contactValue ? (
              <span>
                <small>{contactLabel}</small>
                <strong>{contactValue}</strong>
              </span>
            ) : null}
          </div>

          <BookingQuickEdit
            booking={props.selectedBooking}
            onSave={props.onSaveDetails}
            saving={props.saving === "booking-details"}
            defaultOpen={Boolean(props.mobileOnly)}
          />

          {showMobileAssignment ? (
            <div className="booking-request-mobile-card__assignment">
              <div className="booking-request-mobile-card__assignment-head">
                <div>
                  <small>Assegnazione</small>
                  <strong>{formatBookingTable(props.selectedBooking)}</strong>
                </div>
                {props.selectedBooking.table?.name ? (
                  <button
                    type="button"
                    disabled={Boolean(props.saving) || props.requestActionState === "loading"}
                    onClick={props.onClearAssignment}
                  >
                    Rimuovi
                  </button>
                ) : null}
              </div>
              {props.rooms.length === 0 ? (
                <a className="booking-request-mobile-card__assignment-empty" href="/org-admin/prenotazioni?section=rooms">
                  Crea prima una sala e i tavoli
                </a>
              ) : (
                <>
                  <BookingAssignmentPicker
                    rooms={props.rooms}
                    assignmentRoomId={props.assignmentRoomId}
                    setAssignmentRoomId={props.setAssignmentRoomId}
                    assignmentTableId={props.assignmentTableId}
                    setAssignmentTableId={props.setAssignmentTableId}
                    assignmentTables={props.assignmentTables}
                    compact
                  />
                  <button
                    type="button"
                    className="booking-request-mobile-card__assignment-save"
                    disabled={!props.assignmentRoomId || Boolean(props.saving) || props.requestActionState === "loading"}
                    onClick={props.onSaveAssignment}
                  >
                    {props.saving === "assignment" ? "Salvataggio..." : "Salva tavolo"}
                  </button>
                </>
              )}
            </div>
          ) : null}

          {props.selectedBooking.customer_note ? (
            <div className={`booking-request-mobile-card__reason ${props.selectedBooking.has_unreviewed_customer_note ? "is-unread-note" : ""}`}>
              <strong>Nota cliente</strong>
              <span>{props.selectedBooking.customer_note}</span>
              {props.selectedBooking.has_unreviewed_customer_note ? (
                <button
                  type="button"
                  disabled={props.saving === "customer-note-read"}
                  onClick={props.onMarkCustomerNoteRead}
                >
                  Segna gestita
                </button>
              ) : null}
            </div>
          ) : null}

          <div className="booking-request-mobile-card__actions">
            {props.selectedBooking.request_status !== "confirmed" ? (
              <button
                type="button"
                className="booking-request-mobile-card__confirm"
                disabled={props.requestActionState === "loading"}
                onClick={() => props.onOpenRequestConfirm("confirmed")}
              >
                Conferma
              </button>
            ) : null}
            {props.selectedBooking.request_status !== "rejected" ? (
              <button
                type="button"
                className="booking-request-mobile-card__reject"
                disabled={props.requestActionState === "loading"}
                onClick={() => props.onOpenRequestReject(true)}
              >
                Rigetta
              </button>
            ) : null}
            {props.selectedBooking.request_status !== "rejected" && props.selectedBooking.status !== "cancelled" ? (
              <button
                type="button"
                className="booking-request-mobile-card__reject"
                disabled={props.saving === "reject-silent"}
                onClick={props.onRejectWithoutMessage}
              >
                Rifiuta senza messaggio
              </button>
            ) : null}
            <a
              className="booking-request-mobile-card__link"
              href={`/org-admin/comunicazioni?tab=moduli&formId=${props.selectedBooking.form_id}&formTab=responses`}
            >
              Moduli
            </a>
          </div>

          {compactRequestFields.length > 0 ? (
            <div className="booking-request-mobile-card__fields">
              {compactRequestFields.map((field) => (
                <span key={`${field.key}-${field.label}`}>
                  <small>{field.label}</small>
                  <strong>{field.value}</strong>
                </span>
              ))}
            </div>
          ) : null}

          {props.selectedBooking.request_review_summary?.review_reason ? (
            <div className="booking-request-mobile-card__reason">
              {props.selectedBooking.request_review_summary.review_reason}
            </div>
          ) : null}
        </div>
      ) : null}

      {!showMobileLinkedRequestOnly ? (
      <>
      <div className="booking-detail-full-card rounded-[1.25rem] bg-slate-50 p-6 ring-1 ring-inset ring-slate-200/60 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-100 pb-5">
          <div>
            <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-slate-500">Prenotazione</p>
            <p className="mt-2 text-2xl font-light tracking-tight text-slate-900">{props.selectedBooking.customer_name}</p>
            <p className="mt-1 text-sm text-slate-500">{props.selectedBooking.customer_email || props.selectedBooking.customer_phone || "Contatto non disponibile"}</p>
          </div>
          <span className={bookingStatusChipClass(props.selectedBooking.status)}>{formatStatusLabel(props.selectedBooking.status)}</span>
        </div>
        <div className="mt-4">
          <BookingQuickEdit
            booking={props.selectedBooking}
            onSave={props.onSaveDetails}
            saving={props.saving === "booking-details"}
            defaultOpen={Boolean(props.mobileOnly)}
          />
        </div>
        <div className="mt-4">
        </div>
        <div className="mt-6 grid gap-4 md:grid-cols-2">
          <div className="rounded-xl bg-slate-50 p-4 ring-1 ring-inset ring-slate-200/60 text-sm text-slate-700">
            <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-slate-500">Quando</p>
            <p className="mt-2 font-medium text-slate-900">{formatDateTime(props.selectedBooking.booking_date, props.selectedBooking.booking_time)}</p>
          </div>
          <div className="rounded-xl bg-slate-50 p-4 ring-1 ring-inset ring-slate-200/60 text-sm text-slate-700">
            <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-slate-500">Persone</p>
            <p className="mt-2 font-medium text-slate-900">{props.selectedBooking.party_size || "-"}</p>
          </div>
          <div className="rounded-xl bg-slate-50 p-4 ring-1 ring-inset ring-slate-200/60 text-sm text-slate-700">
            <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-slate-500">Form origine</p>
            <p className="mt-2 font-medium text-slate-900">{props.selectedBooking.source_form?.title || "N/D"}</p>
          </div>
          <div className="rounded-xl bg-slate-50 p-4 ring-1 ring-inset ring-slate-200/60 text-sm text-slate-700">
            <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-slate-500">Assegnazione attuale</p>
            <p className="mt-2 font-medium text-slate-900">{props.selectedBooking.room?.name || "Sala da assegnare"} &bull; {props.selectedBooking.table?.name || "Tavolo da assegnare"}</p>
          </div>
        </div>
        {props.selectedBooking.notes ? (
          <div className="mt-4 rounded-xl bg-amber-50/50 p-4 ring-1 ring-inset ring-amber-500/20 text-sm text-amber-900">
            <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-amber-700">Note interne</p>
            <p className="mt-2 leading-relaxed font-medium">{props.selectedBooking.notes}</p>
          </div>
        ) : null}
        {props.selectedBooking.customer_note ? (
          <div className={`mt-4 rounded-xl p-4 text-sm ring-1 ring-inset ${
            props.selectedBooking.has_unreviewed_customer_note
              ? "bg-yellow-50 text-yellow-950 ring-yellow-500/30"
              : "bg-slate-50 text-slate-700 ring-slate-200/80"
          }`}>
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="text-[10px] font-bold uppercase tracking-[0.2em]">Nota cliente</p>
                <p className="mt-2 leading-relaxed font-medium">{props.selectedBooking.customer_note}</p>
              </div>
              {props.selectedBooking.has_unreviewed_customer_note ? (
                <button
                  type="button"
                  className="btn-secondary !px-4 !py-2 !text-sm"
                  disabled={props.saving === "customer-note-read"}
                  onClick={props.onMarkCustomerNoteRead}
                >
                  Segna gestita
                </button>
              ) : null}
            </div>
          </div>
        ) : null}
      </div>

      {props.selectedBooking.submission_id ? (
        <div className="booking-request-linked-card rounded-[1.25rem] bg-slate-50 p-6 ring-1 ring-inset ring-slate-200/60 shadow-sm">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-slate-500">Richiesta collegata</p>
              <p className="mt-2 text-lg font-semibold text-slate-900">{requestMeta.label}</p>
              <p className="mt-1 text-sm text-slate-500">
                Submission #{props.selectedBooking.submission_id}
                {props.selectedBooking.request_review_summary?.reviewed_at
                  ? ` - ${formatDateTime(props.selectedBooking.request_review_summary.reviewed_at)}`
                  : ""}
              </p>
            </div>
            <span className={requestMeta.className}>{requestMeta.label}</span>
          </div>
          {props.selectedBooking.request_review_summary?.review_reason ? (
            <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900">
              <p className="text-[10px] font-bold uppercase tracking-[0.18em] text-rose-700">Motivo rigetto</p>
              <p className="mt-2 leading-6">{props.selectedBooking.request_review_summary.review_reason}</p>
            </div>
          ) : null}
          <div className="mt-4 flex flex-wrap gap-3">
            <a
              className="btn-secondary !px-4 !py-2 !text-sm"
              href={`/org-admin/comunicazioni?tab=moduli&formId=${props.selectedBooking.form_id}&formTab=responses`}
            >
              Apri in Moduli
            </a>
            {props.selectedBooking.request_status !== "confirmed" ? (
              <button
                type="button"
                className="btn-success"
                disabled={props.requestActionState === "loading"}
                onClick={() => props.onOpenRequestConfirm("confirmed")}
              >
                Conferma richiesta
              </button>
            ) : null}
            {props.selectedBooking.request_status !== "rejected" ? (
              <button
                type="button"
                className="btn-danger"
                disabled={props.requestActionState === "loading"}
                onClick={() => props.onOpenRequestReject(true)}
              >
                Rigetta richiesta
              </button>
            ) : null}
            {props.selectedBooking.request_status !== "rejected" && props.selectedBooking.status !== "cancelled" ? (
              <button
                type="button"
                className="btn-secondary"
                disabled={props.saving === "reject-silent"}
                onClick={props.onRejectWithoutMessage}
              >
                Rifiuta senza messaggio
              </button>
            ) : null}
            {props.selectedBooking.request_status !== "pending" && props.selectedBooking.request_status !== "new" ? (
              <button
                type="button"
                className="btn-secondary"
                disabled={props.requestActionState === "loading"}
                onClick={() => props.onOpenRequestConfirm("pending")}
              >
                Riporta a pending
              </button>
            ) : null}
          </div>
        </div>
      ) : null}

      <BookingServiceStatusControls
        booking={props.selectedBooking}
        onStatusChange={props.onStatusChange}
        saving={Boolean(props.saving) || props.requestActionState === "loading"}
      />

      <div className="rounded-[1.25rem] bg-slate-50/50 p-6 ring-1 ring-inset ring-slate-200/60">
        <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-slate-500 mb-4">Assegna sala e tavolo</p>
        <BookingAssignmentPicker
          rooms={props.rooms}
          assignmentRoomId={props.assignmentRoomId}
          setAssignmentRoomId={props.setAssignmentRoomId}
          assignmentTableId={props.assignmentTableId}
          setAssignmentTableId={props.setAssignmentTableId}
          assignmentTables={props.assignmentTables}
        />
        <div className="mt-6">
          <ActionRow primaryLabel="Salva assegnazione" secondaryLabel="Rimuovi" onPrimary={props.onSaveAssignment} onSecondary={props.onClearAssignment} busy={Boolean(props.saving) || props.requestActionState === "loading"} />
        </div>
      </div>
      </>
      ) : null}
    </div>
  );
}
