import { ActionRow, Field, Toggle } from "./bookingPrimitives";
import { inputClass, weekdayOptions } from "./bookingUtils";
import ModalShell from "../../../../components/ui/ModalShell";
import type { BookingWorkspace } from "./useBookingWorkspace";

export function BookingEventDialog(workspace: BookingWorkspace["eventEditor"]) {
  const {
    managementOverlay,
    closeManagementOverlay,
    eventSeriesDraft,
    setEventSeriesDraft,
    eventSlotRange,
    applyEventSlotRange,
    handleEventSeriesSave,
    handleEventSeriesDelete,
    saving,
  } = workspace;
  return (
    <>
      <ModalShell
        open={managementOverlay === "event"}
        onClose={closeManagementOverlay}
        title={eventSeriesDraft.id ? "Modifica serata" : "Nuova serata"}
        description="Imposta nome, data e orari prenotabili. I form leggono subito questa configurazione."
        sizeClassName="max-w-2xl"
        contentClassName="p-5 max-h-[86vh] overflow-y-auto"
      >
        <div className="booking-overlay-form">
          <Field label="Nome serata">
            <input
              className={inputClass}
              value={eventSeriesDraft.name}
              onChange={(event) => setEventSeriesDraft((current) => ({ ...current, name: event.target.value }))}
              placeholder="Cartomante"
            />
          </Field>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Tipo regola">
              <select
                className={inputClass}
                value={eventSeriesDraft.recurrence_type}
                onChange={(event) =>
                  setEventSeriesDraft((current) => ({
                    ...current,
                    recurrence_type: event.target.value,
                    weekday: 0,
                    specific_date: "",
                  }))
                }
              >
                <option value="weekly">Settimanale</option>
                <option value="date">Data specifica</option>
              </select>
            </Field>
            {eventSeriesDraft.recurrence_type === "weekly" ? (
              <Field label="Giorno">
                <select
                  className={inputClass}
                  value={eventSeriesDraft.weekday ?? 0}
                  onChange={(event) =>
                    setEventSeriesDraft((current) => ({ ...current, weekday: Number(event.target.value) }))
                  }
                >
                  {weekdayOptions.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </Field>
            ) : (
              <Field label="Data">
                <input
                  className={inputClass}
                  type="date"
                  value={eventSeriesDraft.specific_date}
                  onChange={(event) =>
                    setEventSeriesDraft((current) => ({ ...current, specific_date: event.target.value }))
                  }
                />
              </Field>
            )}
          </div>
          <Field label="Orari disponibili">
            <div className="grid gap-3 sm:grid-cols-2">
              <label className="block text-xs font-semibold uppercase tracking-[0.12em] text-slate-500">
                Dalle
                <input
                  className={`${inputClass} !mt-1 !py-2`}
                  type="time"
                  step={1800}
                  disabled={eventSeriesDraft.is_closed}
                  value={eventSlotRange.start}
                  onChange={(event) => applyEventSlotRange({ ...eventSlotRange, start: event.target.value })}
                />
              </label>
              <label className="block text-xs font-semibold uppercase tracking-[0.12em] text-slate-500">
                Alle
                <input
                  className={`${inputClass} !mt-1 !py-2`}
                  type="time"
                  step={1800}
                  disabled={eventSeriesDraft.is_closed}
                  value={eventSlotRange.end}
                  onChange={(event) => applyEventSlotRange({ ...eventSlotRange, end: event.target.value })}
                />
              </label>
            </div>
            <details className="mt-3">
              <summary className="cursor-pointer text-sm font-semibold text-slate-700">
                Modifica manuale slot
              </summary>
              <textarea
                className={`${inputClass} mt-3 min-h-[90px]`}
                disabled={eventSeriesDraft.is_closed}
                value={eventSeriesDraft.time_slots_text}
                onChange={(event) =>
                  setEventSeriesDraft((current) => ({ ...current, time_slots_text: event.target.value }))
                }
                placeholder="19:30, 20:00, 20:30"
              />
            </details>
          </Field>
          <Field label="Descrizione">
            <textarea
              className={`${inputClass} min-h-[82px]`}
              value={eventSeriesDraft.description}
              onChange={(event) =>
                setEventSeriesDraft((current) => ({ ...current, description: event.target.value }))
              }
              placeholder="Note visibili all'organizzazione"
            />
          </Field>
          <Toggle
            label="Serata attiva nei form pubblici"
            checked={eventSeriesDraft.is_active}
            onChange={(checked) => setEventSeriesDraft((current) => ({ ...current, is_active: checked }))}
          />
          <Toggle
            label="Giorno di chiusura"
            checked={eventSeriesDraft.is_closed}
            onChange={(checked) =>
              setEventSeriesDraft((current) => ({
                ...current,
                is_closed: checked,
                is_default: checked ? false : current.is_default,
              }))
            }
          />
          <Toggle
            label="Usa come default quando non ci sono eventi per data e orario scelti"
            checked={eventSeriesDraft.is_default && !eventSeriesDraft.is_closed}
            onChange={(checked) => setEventSeriesDraft((current) => ({ ...current, is_default: checked }))}
            disabled={eventSeriesDraft.is_closed}
          />
          <ActionRow
            primaryLabel="Salva serata"
            secondaryLabel={eventSeriesDraft.id ? "Elimina" : "Annulla"}
            onPrimary={handleEventSeriesSave}
            onSecondary={eventSeriesDraft.id ? handleEventSeriesDelete : closeManagementOverlay}
            busy={saving.startsWith("event-series")}
          />
        </div>
      </ModalShell>
    </>
  );
}
