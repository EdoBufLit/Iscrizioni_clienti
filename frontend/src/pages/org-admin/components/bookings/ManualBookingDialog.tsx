import { Field } from "./bookingPrimitives";
import { bookingStatuses, formatStatusLabel, inputClass } from "./bookingUtils";
import ModalShell from "../../../../components/ui/ModalShell";
import type { BookingWorkspace } from "./useBookingWorkspace";

export function ManualBookingDialog(workspace: BookingWorkspace["create"]) {
  const {
    isCreatingManual,
    setIsCreatingManual,
    handleManualBookingSave,
    manualDraft,
    setManualDraft,
    rooms,
    manualDraftTables,
    saving,
  } = workspace;
  return (
    <>
      <ModalShell open={isCreatingManual} onClose={() => setIsCreatingManual(false)} title="Nuova prenotazione">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void handleManualBookingSave();
          }}
          className="space-y-4"
        >
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Field label="Nome cliente *">
              <input
                className={inputClass}
                value={manualDraft.customer_name}
                onChange={(e) => setManualDraft({ ...manualDraft, customer_name: e.target.value })}
                required
              />
            </Field>
            <Field label="Numero persone">
              <input
                type="number"
                min="1"
                className={inputClass}
                value={manualDraft.party_size}
                onChange={(e) => setManualDraft({ ...manualDraft, party_size: parseInt(e.target.value) || 1 })}
              />
            </Field>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Field label="Data">
              <input
                type="date"
                className={inputClass}
                value={manualDraft.booking_date}
                onChange={(e) => setManualDraft({ ...manualDraft, booking_date: e.target.value })}
              />
            </Field>
            <Field label="Orario">
              <input
                type="time"
                className={inputClass}
                value={manualDraft.booking_time}
                onChange={(e) => setManualDraft({ ...manualDraft, booking_time: e.target.value })}
              />
            </Field>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Field label="Telefono">
              <input
                className={inputClass}
                value={manualDraft.customer_phone}
                onChange={(e) => setManualDraft({ ...manualDraft, customer_phone: e.target.value })}
              />
            </Field>
            <Field label="Email">
              <input
                type="email"
                className={inputClass}
                value={manualDraft.customer_email}
                onChange={(e) => setManualDraft({ ...manualDraft, customer_email: e.target.value })}
              />
            </Field>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Field label="Sala">
              <select
                className={inputClass}
                value={manualDraft.room_id}
                onChange={(e) =>
                  setManualDraft({ ...manualDraft, room_id: e.target.value ? Number(e.target.value) : "" })
                }
              >
                <option value="">Nessuna sala</option>
                {rooms.map((room) => (
                  <option key={room.id} value={room.id}>
                    {room.name}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Tavolo">
              <select
                className={inputClass}
                value={manualDraft.table_id}
                onChange={(e) =>
                  setManualDraft({ ...manualDraft, table_id: e.target.value ? Number(e.target.value) : "" })
                }
                disabled={!manualDraft.room_id || manualDraftTables.length === 0}
              >
                <option value="">Nessun tavolo</option>
                {manualDraftTables.map((table) => (
                  <option key={table.id} value={table.id}>
                    {table.name} ({table.capacity} posti)
                  </option>
                ))}
              </select>
            </Field>
          </div>

          <Field label="Stato">
            <select
              className={inputClass}
              value={manualDraft.status}
              onChange={(e) => setManualDraft({ ...manualDraft, status: e.target.value })}
            >
              {bookingStatuses.map((status) => (
                <option key={status} value={status}>
                  {formatStatusLabel(status)}
                </option>
              ))}
            </select>
          </Field>

          <Field label="Note">
            <textarea
              className={`${inputClass} min-h-[80px]`}
              value={manualDraft.notes}
              onChange={(e) => setManualDraft({ ...manualDraft, notes: e.target.value })}
            />
          </Field>

          <div className="flex justify-end gap-3 border-t ring-slate-200/60 pt-4">
            <button
              type="button"
              onClick={() => setIsCreatingManual(false)}
              className="btn-ghost !rounded-xl !px-4 !py-2 text-sm font-semibold"
            >
              Annulla
            </button>
            <button type="submit" disabled={saving === "manual-booking"} className="btn-primary">
              {saving === "manual-booking" ? "Salvataggio..." : "Crea prenotazione"}
            </button>
          </div>
        </form>
      </ModalShell>
    </>
  );
}
