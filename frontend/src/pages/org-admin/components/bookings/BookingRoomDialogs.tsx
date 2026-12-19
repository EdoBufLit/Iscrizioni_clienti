import { ActionRow, Field, Toggle } from "./bookingPrimitives";
import { inputClass, tableShapeLabels } from "./bookingUtils";
import ModalShell from "../../../../components/ui/ModalShell";
import type { BookingWorkspace } from "./useBookingWorkspace";

export function BookingRoomDialogs(workspace: BookingWorkspace["roomEditor"]) {
  const {
    managementOverlay,
    closeManagementOverlay,
    roomDraft,
    setRoomDraft,
    handleRoomSave,
    handleRoomDelete,
    saving,
    tableDraft,
    setTableDraft,
    rooms,
    handleTableSave,
    handleTableDelete,
  } = workspace;
  return (
    <>
      <ModalShell
        open={managementOverlay === "room"}
        onClose={closeManagementOverlay}
        title={roomDraft.id ? "Modifica sala" : "Nuova sala"}
        description="Nome e stato operativo della sala."
        sizeClassName="max-w-lg"
        contentClassName="p-5 max-h-[86vh] overflow-y-auto"
      >
        <div className="booking-overlay-form">
          <Field label="Nome sala">
            <input
              className={inputClass}
              value={roomDraft.name}
              onChange={(event) => setRoomDraft((current) => ({ ...current, name: event.target.value }))}
            />
          </Field>
          <Toggle
            label="Sala attiva per agenda e assegnazioni"
            checked={roomDraft.is_active}
            onChange={(checked) => setRoomDraft((current) => ({ ...current, is_active: checked }))}
          />
          <ActionRow
            primaryLabel="Salva sala"
            secondaryLabel={roomDraft.id ? "Elimina" : "Annulla"}
            onPrimary={handleRoomSave}
            onSecondary={roomDraft.id ? handleRoomDelete : closeManagementOverlay}
            busy={saving.startsWith("room")}
          />
        </div>
      </ModalShell>
      <ModalShell
        open={managementOverlay === "table"}
        onClose={closeManagementOverlay}
        title={tableDraft.id ? "Modifica tavolo" : "Nuovo tavolo"}
        description="Capienza, forma e stato del tavolo."
        sizeClassName="max-w-lg"
        contentClassName="p-5 max-h-[86vh] overflow-y-auto"
      >
        <div className="booking-overlay-form">
          <Field label="Sala">
            <select
              className={inputClass}
              value={tableDraft.room_id || ""}
              onChange={(event) =>
                setTableDraft((current) => ({
                  ...current,
                  room_id: event.target.value ? Number(event.target.value) : 0,
                }))
              }
            >
              <option value="">Seleziona sala</option>
              {rooms.map((room) => (
                <option key={room.id} value={room.id}>
                  {room.name}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Nome tavolo">
            <input
              className={inputClass}
              value={tableDraft.name}
              onChange={(event) => setTableDraft((current) => ({ ...current, name: event.target.value }))}
            />
          </Field>
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Capienza">
              <input
                className={inputClass}
                type="number"
                min={1}
                value={tableDraft.capacity}
                onChange={(event) =>
                  setTableDraft((current) => ({ ...current, capacity: Number(event.target.value) || 1 }))
                }
              />
            </Field>
            <Field label="Forma">
              <select
                className={inputClass}
                value={tableDraft.shape}
                onChange={(event) => setTableDraft((current) => ({ ...current, shape: event.target.value }))}
              >
                <option value="round">{tableShapeLabels.round}</option>
                <option value="square">{tableShapeLabels.square}</option>
                <option value="rectangle">{tableShapeLabels.rectangle}</option>
              </select>
            </Field>
          </div>
          <Toggle
            label="Tavolo attivo"
            checked={tableDraft.is_active}
            onChange={(checked) => setTableDraft((current) => ({ ...current, is_active: checked }))}
          />
          <Toggle
            label="Fuori servizio"
            checked={tableDraft.is_out_of_service}
            onChange={(checked) => setTableDraft((current) => ({ ...current, is_out_of_service: checked }))}
          />
          <ActionRow
            primaryLabel="Salva tavolo"
            secondaryLabel={tableDraft.id ? "Elimina" : "Annulla"}
            onPrimary={handleTableSave}
            onSecondary={tableDraft.id ? handleTableDelete : closeManagementOverlay}
            busy={saving.startsWith("table")}
          />
        </div>
      </ModalShell>
    </>
  );
}
