import type { FormDraftEditorProps, BookingMappingTarget } from "./formWorkspaceTypes";
import { BOOKING_BLOCK_MAPPING_VALUE, bookingMappingTargets, formatBookingSeriesSlots, formatBookingSeriesWhen, inputClass, labelClass } from "./formWorkspaceUtils";
import { type AssociationFormFieldType, type OrgAdminBookingEventSeries } from "../../../../lib/api";

type Props = FormDraftEditorProps & {
  locked: boolean;
  hasBookingBlockField: boolean;
  ensureBookingBlockInDraft: () => void;
  selectedBookingSeriesCount: number;
  bookingSelectableSeries: OrgAdminBookingEventSeries[];
  bookingEventSeriesLoading: boolean;
  bookingEventSeriesError: string;
  selectedBookingSeriesIds: Set<number>;
  toggleBookingSeriesSelection: (seriesId: number, checked: boolean) => void;
  bookingMappingFieldOptions: { value: string; label: string; fieldType: AssociationFormFieldType; }[];
  syncBookingFieldMapping: (target: BookingMappingTarget, fieldKey: string) => void;
  mode: "forms" | "surveys";
};

export function FormBookingSettings({
  locked,
  formDraft,
  syncFormDraft,
  hasBookingBlockField,
  ensureBookingBlockInDraft,
  selectedBookingSeriesCount,
  bookingSelectableSeries,
  bookingEventSeriesLoading,
  bookingEventSeriesError,
  selectedBookingSeriesIds,
  toggleBookingSeriesSelection,
  bookingMappingFieldOptions,
  syncBookingFieldMapping,
  mode,
}: Props) {
  return (
    <>
      <section className="rounded-xl sm:rounded-[1.35rem] border border-neutral-200 bg-white p-3 sm:p-5 shadow-[0_18px_40px_-28px_rgba(15,23,42,0.16)]">
        <div className="flex items-center justify-between gap-4">
          <h3 className="text-sm font-semibold text-neutral-900">Prenotazioni</h3>
          <label className="relative inline-flex cursor-pointer items-center">
            <input type="checkbox" disabled={locked} checked={formDraft.booking_enabled} onChange={(event) => syncFormDraft("booking_enabled", event.target.checked)} className="peer sr-only" />
            <span className="h-6 w-11 rounded-full bg-neutral-200 transition peer-checked:bg-brand" />
            <span className="absolute left-1 h-4 w-4 rounded-full bg-white transition peer-checked:translate-x-5" />
          </label>
        </div>
        {formDraft.booking_enabled ? (
          <div className="mt-4 space-y-4">
            <section className="rounded-xl border border-neutral-200 p-3 space-y-3" aria-label="Visibilità prenotazione nell’area socio">
              <label className="flex items-start gap-3 text-sm font-semibold text-neutral-800">
                <input type="checkbox" className="mt-1 h-4 w-4 shrink-0 rounded border-neutral-300 text-brand" disabled={locked} checked={formDraft.member_booking_visibility !== "hidden"} onChange={event => syncFormDraft("member_booking_visibility", event.target.checked ? "permanent" : "hidden")} />
                <span>Mostra questa prenotazione nell’area socio<span className="mt-1 block text-xs font-normal leading-5 text-neutral-500">I soci vedranno il link in Prenotazioni solo se il form è attivo. I form non selezionati restano nascosti.</span></span>
              </label>
              {formDraft.member_booking_visibility !== "hidden" && <div className="grid min-w-0 gap-3 sm:grid-cols-2">
                <label className="min-w-0 text-xs font-semibold text-neutral-600">Durata visibilità
                  <select className={`${inputClass} mt-1 w-full min-w-0`} disabled={locked} value={formDraft.member_booking_visibility} onChange={event => syncFormDraft("member_booking_visibility", event.target.value as "permanent" | "until")}><option value="permanent">Permanente</option><option value="until">Fino a una data</option></select>
                </label>
                {formDraft.member_booking_visibility === "until" && <label className="min-w-0 text-xs font-semibold text-neutral-600">Ultimo giorno visibile
                  <input type="date" className={`${inputClass} mt-1 w-full min-w-0`} disabled={locked} required value={formDraft.member_booking_visible_until} onChange={event => syncFormDraft("member_booking_visible_until", event.target.value)} />
                  <span className="mt-1 block font-normal leading-5">Incluso fino alle 23:59, ora italiana.</span>
                </label>}
              </div>}
              <p className="text-xs leading-5 text-neutral-500">Nascondere il link non elimina lo storico delle prenotazioni.</p>
            </section>
            <div className="grid gap-2 text-sm text-neutral-700">
              <label className="inline-flex items-center gap-2">
                <input type="checkbox" disabled={locked} checked={formDraft.booking_requires_manual_confirmation} onChange={(event) => syncFormDraft("booking_requires_manual_confirmation", event.target.checked)} className="rounded border-neutral-300 text-brand" />
                Richiede conferma manuale
              </label>
              <label className="inline-flex items-center gap-2">
                <input type="checkbox" disabled={locked} checked={formDraft.booking_notification_enabled} onChange={(event) => syncFormDraft("booking_notification_enabled", event.target.checked)} className="rounded border-neutral-300 text-brand" />
                Invia email stato booking
              </label>
              <label className="inline-flex items-center gap-2">
                <input type="checkbox" disabled={locked} checked={formDraft.booking_auto_assign_enabled} onChange={(event) => syncFormDraft("booking_auto_assign_enabled", event.target.checked)} className="rounded border-neutral-300 text-brand" />
                Auto assegna tavolo
              </label>
            </div>
            <div className="border-l-4 border-success bg-success/20 p-3 sm:p-4">
              <p className="text-sm font-semibold text-neutral-900">Serate e orari dal blocco prenotazione</p>
              <p className="mt-1 text-xs font-medium leading-5 text-neutral-500">
                Inserisci il blocco Prenotazione nel builder e seleziona "Blocco prenotazione (serate)" nei menu Data/Ora. Il form utilizza le serate configurate quando disponibili, altrimenti la prenotazione libera.
              </p>
              <div className="mt-3 flex flex-wrap gap-2">
                <button
                  type="button"
                  className="inline-flex rounded-xl bg-white px-3 py-2 text-sm font-semibold text-success ring-1 ring-inset ring-success/30 transition hover:bg-success-soft disabled:cursor-not-allowed disabled:opacity-55"
                  disabled={locked || hasBookingBlockField}
                  onClick={ensureBookingBlockInDraft}
                >
                  {hasBookingBlockField ? "Blocco inserito" : "Inserisci blocco"}
                </button>
                <a className="inline-flex rounded-xl bg-white px-3 py-2 text-sm font-semibold text-success ring-1 ring-inset ring-success/30 transition hover:bg-success-soft" href="/org-admin/prenotazioni?section=events">
                  Gestisci serate e default
                </a>
              </div>
            </div>
            <div className="border-t border-neutral-100 pt-4">
              <p className="text-sm font-semibold text-neutral-900">Disponibilita del form</p>
              <p className="mt-1 text-xs font-medium leading-5 text-neutral-500">Le chiusure configurate in Prenotazioni restano sempre rispettate.</p>
              <div className="mt-3 grid gap-2">
                {[
                  { value: "all", label: "Usa tutte le serate/default disponibili", hint: "Il form segue il default orario e le serate aperte." },
                  { value: "selected", label: "Usa solo serate selezionate", hint: "Per offerte dedicate a un giorno o evento specifico." },
                ].map((option) => (
                  <label key={option.value} className={`flex cursor-pointer gap-3 rounded-xl border p-3 transition-colors ${formDraft.booking_availability_mode === option.value ? "border-success/40 bg-success-soft" : "border-neutral-200 bg-neutral-50 hover:bg-white"}`}>
                    <input type="radio" name="booking_availability_mode" value={option.value} checked={formDraft.booking_availability_mode === option.value} onChange={() => syncFormDraft("booking_availability_mode", option.value)} disabled={locked} className="mt-1 border-neutral-300 text-success focus:ring-success" />
                    <span>
                      <span className="block text-sm font-semibold text-neutral-900">{option.label}</span>
                      <span className="mt-1 block text-xs font-medium leading-5 text-neutral-500">{option.hint}</span>
                    </span>
                  </label>
                ))}
              </div>
              {formDraft.booking_availability_mode === "selected" ? (
                <div className="mt-3 space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-xs font-bold uppercase tracking-[0.14em] text-neutral-500">Serate selezionate</span>
                    <span className="text-xs font-semibold text-neutral-500">{selectedBookingSeriesCount}/{bookingSelectableSeries.length}</span>
                  </div>
                  {bookingEventSeriesLoading ? (
                    <p className="text-xs font-medium text-neutral-500">Caricamento serate...</p>
                  ) : bookingEventSeriesError ? (
                    <p className="text-xs font-semibold text-rose-700">{bookingEventSeriesError}</p>
                  ) : bookingSelectableSeries.length === 0 ? (
                    <p className="text-xs font-medium text-neutral-500">Nessuna serata prenotabile attiva. Aggiungila da Prenotazioni.</p>
                  ) : (
                    <div className="grid max-h-64 gap-2 overflow-y-auto pr-1">
                      {bookingSelectableSeries.map((series) => (
                        <label key={series.id} className="flex cursor-pointer gap-3 rounded-xl border border-neutral-200 bg-white p-3 transition hover:border-success/30 hover:bg-success/40">
                          <input type="checkbox" disabled={locked} checked={selectedBookingSeriesIds.has(series.id)} onChange={(event) => toggleBookingSeriesSelection(series.id, event.target.checked)} className="mt-1 rounded border-neutral-300 text-success focus:ring-success" />
                          <span className="min-w-0">
                            <span className="block truncate text-sm font-semibold text-neutral-900">{series.title || series.name || `Serata ${series.id}`}</span>
                            <span className="mt-1 block text-xs font-medium leading-5 text-neutral-500">{formatBookingSeriesWhen(series)} - {formatBookingSeriesSlots(series)}{series.is_default ? " - Default" : ""}</span>
                          </span>
                        </label>
                      ))}
                    </div>
                  )}
                </div>
              ) : null}
            </div>
            <div className="border-t border-neutral-100 pt-4">
              <p className="text-[11px] font-bold uppercase tracking-[0.14em] text-neutral-500">Mapping campi cliente</p>
              <div className="mt-2 divide-y divide-neutral-100">
                {bookingMappingTargets.map((target) => {
                  const canUseBookingBlock = hasBookingBlockField && (target.key === "booking_date" || target.key === "booking_time");
                  return (
                    <div key={target.key} className="py-3 grid gap-2 md:grid-cols-[170px_minmax(0,1fr)] md:items-center">
                      <span className="text-xs font-medium text-neutral-700">{target.label}</span>
                      <select className={`${inputClass} !mt-0 !py-2`} disabled={locked || (bookingMappingFieldOptions.length === 0 && !canUseBookingBlock)} value={formDraft.booking_field_mapping[target.key] || ""} onChange={(event) => syncBookingFieldMapping(target.key, event.target.value)}>
                        <option value="">-- Non collegato --</option>
                        {canUseBookingBlock ? <option value={BOOKING_BLOCK_MAPPING_VALUE}>Blocco prenotazione (serate)</option> : null}
                        {bookingMappingFieldOptions.map((option) => <option key={`${target.key}-${option.value}`} value={option.value}>{option.label}</option>)}
                      </select>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        ) : null}
      </section>
      {mode === "surveys" ? (
        <section className="rounded-[1.35rem] border border-success/30 bg-success/60 p-5 shadow-[0_18px_40px_-28px_rgba(15,23,42,0.12)]">
          <div className="flex items-center justify-between gap-4">
            <div>
              <h3 className="text-sm font-semibold text-neutral-900">Invio post evento</h3>
              <p className="mt-1 text-xs leading-5 text-neutral-600">Invia automaticamente questo sondaggio via email alle prenotazioni segnate come presenti in agenda.</p>
            </div>
            <label className="relative inline-flex cursor-pointer items-center">
              <input type="checkbox" disabled={locked} checked={formDraft.survey_post_event_enabled} onChange={(event) => syncFormDraft("survey_post_event_enabled", event.target.checked)} className="peer sr-only" />
              <span className="h-6 w-11 rounded-full bg-neutral-200 transition peer-checked:bg-brand" />
              <span className="absolute left-1 h-4 w-4 rounded-full bg-white transition peer-checked:translate-x-5" />
            </label>
          </div>
          <div className="mt-4 grid gap-4">
            <label className={labelClass}>
              Ore dopo l'evento
              <input className={inputClass} type="number" min={0} max={336} disabled={locked} value={formDraft.survey_post_event_delay_hours} onChange={(event) => syncFormDraft("survey_post_event_delay_hours", Number(event.target.value || 2))} />
            </label>
            <label className={labelClass}>
              Messaggio email
              <textarea className={`${inputClass} min-h-[96px] resize-none`} disabled={locked} value={formDraft.survey_post_event_message_template} onChange={(event) => syncFormDraft("survey_post_event_message_template", event.target.value)} placeholder="Ciao {{nome_contatto}}, grazie per aver partecipato. Ci aiuti con un breve sondaggio? {{link_sondaggio}}" />
            </label>
          </div>
        </section>
      ) : null}
    </>
  );
}
