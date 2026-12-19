import { Field } from "./bookingPrimitives";
import { inputClass, occupancyLabel, occupancyTone, tableShapeLabels } from "./bookingUtils";
import { RoomFloorMap } from "../../../../components/bookings/RoomFloorMap";
import BottomSheet from "../../../../components/ui/BottomSheet";
import { KpiCard, SectionPanel } from "../OrgAdminPrimitives";
import type { BookingWorkspace } from "./useBookingWorkspace";

export function BookingRoomSections(workspace: BookingWorkspace["roomsPanel"]) {
  const {
    section,
    openTableOverlay,
    selectedRoom,
    rooms,
    selectedRoomId,
    setSelectedRoomId,
    openRoomOverlay,
    selectedRoomTables,
    mapDate,
    setMapDate,
    mapTime,
    setMapTime,
    roomMap,
    roomTables,
    mapTables,
    selectedMapTableId,
    setSelectedMapTableId,
    updateMapTablePosition,
    handleMapSave,
    saving,
    selectedMapTable,
    isMobileAgendaViewport,
  } = workspace;
  return (
    <>
      {section === "rooms" && (
        <section className="booking-catalog">
          <header className="booking-catalog__header">
            <h1>Sale/Tavoli</h1>
            <button
              type="button"
              className="btn-primary"
              onClick={() => openTableOverlay()}
              disabled={!selectedRoom}
            >
              + Tavolo
            </button>
          </header>
          <div className="booking-catalog__room-bar">
            <div role="group" aria-label="Filtra tavoli per sala" className="booking-catalog__chips">
              {rooms.map((room) => (
                <button
                  type="button"
                  key={room.id}
                  aria-pressed={selectedRoomId === room.id}
                  onClick={() => setSelectedRoomId(room.id)}
                >
                  {room.name}
                  {!room.is_active && " · Disattivata"}
                </button>
              ))}
            </div>
            <button type="button" className="btn-secondary" onClick={() => openRoomOverlay()}>
              + Sala
            </button>
          </div>
          {selectedRoom && (
            <div className="booking-catalog__header">
              <h2>Tavoli di {selectedRoom.name}</h2>
              <button type="button" className="btn-ghost" onClick={() => openRoomOverlay(selectedRoom)}>
                Modifica sala
              </button>
            </div>
          )}
          {selectedRoomTables.length ? (
            <ul className="booking-catalog__tables">
              {selectedRoomTables.map((table) => (
                <li key={table.id}>
                  <button type="button" className="booking-catalog__table" onClick={() => openTableOverlay(table)}>
                    <strong>{table.name}</strong>
                    <small>{tableShapeLabels[table.shape] ?? "Forma non specificata"}</small>
                    <small>
                      {table.capacity} {table.capacity === 1 ? "posto" : "posti"}
                    </small>
                    {(!table.is_active || table.is_out_of_service) && (
                      <span className="booking-catalog__inactive">
                        {table.is_active ? "Fuori servizio" : "Disattivato"}
                      </span>
                    )}
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <p className="booking-catalog__empty">
              {selectedRoom ? "Nessun tavolo in questa sala." : "Aggiungi una sala per configurare i tavoli."}
            </p>
          )}
        </section>
      )}

      {section === "map" && (
        <section className="booking-map-section grid gap-6 xl:grid-cols-[minmax(0,1.25fr)_380px]">
          <SectionPanel title="Mappa sala" eyebrow="Workspace operativo">
            <div className="booking-map-controls grid gap-3 md:grid-cols-3">
              <Field label="Sala">
                <select
                  className={inputClass}
                  value={selectedRoomId ?? ""}
                  onChange={(event) => setSelectedRoomId(event.target.value ? Number(event.target.value) : null)}
                >
                  <option value="">Seleziona una sala</option>
                  {rooms.map((room) => (
                    <option key={room.id} value={room.id}>
                      {room.name}
                    </option>
                  ))}
                </select>
              </Field>
              <Field label="Data focus">
                <input
                  className={inputClass}
                  type="date"
                  value={mapDate}
                  onChange={(event) => setMapDate(event.target.value)}
                />
              </Field>
              <Field label="Orario focus">
                <input
                  className={inputClass}
                  type="time"
                  value={mapTime}
                  onChange={(event) => setMapTime(event.target.value)}
                />
              </Field>
            </div>
            <div className="booking-map-mobile-stats" aria-label="Riepilogo mappa sala">
              <span>
                <strong>{rooms.length}</strong> Sale
              </span>
              <span>
                <strong>{roomMap?.totals.tables ?? roomTables.length}</strong> Tavoli
              </span>
              <span>
                <strong>{roomMap?.totals.free ?? 0}</strong> Liberi
              </span>
              <span>
                <strong>{roomMap?.totals.semi_free ?? 0}</strong> Semi
              </span>
              <span>
                <strong>{roomMap?.totals.occupied ?? 0}</strong> Occupati
              </span>
            </div>
            <div className="booking-map-kpis mt-6 grid gap-4 md:grid-cols-5">
              <KpiCard label="Sale" value={rooms.length} tone="success" />
              <KpiCard label="Tavoli" value={roomMap?.totals.tables ?? roomTables.length} tone="info" />
              <KpiCard label="Liberi" value={roomMap?.totals.free ?? 0} tone="success" />
              <KpiCard label="Semi-liberi" value={roomMap?.totals.semi_free ?? 0} tone="warning" />
              <KpiCard label="Occupati" value={roomMap?.totals.occupied ?? 0} tone="danger" />
            </div>
            <div className="booking-map-canvas-shell mt-6">
              <RoomFloorMap
                roomName={selectedRoom?.name}
                tables={mapTables}
                editable
                selectedTableId={selectedMapTableId}
                onSelectTable={(table) => setSelectedMapTableId(table.id)}
                onMoveTable={updateMapTablePosition}
              />
            </div>
          </SectionPanel>
          <aside className="booking-map-side-panels space-y-4">
            <div className="surface-strong rounded-[1.25rem] p-5">
              <p className="text-xs font-bold uppercase tracking-[0.22em] text-slate-500">Legenda</p>
              <div className="mt-4 space-y-3">
                {["free", "semi_free", "occupied", "out_of_service"].map((state) => (
                  <div
                    key={state}
                    className={`rounded-[1rem] border px-3 py-3 text-sm font-semibold ${occupancyTone(state)}`}
                  >
                    {occupancyLabel(state)}
                  </div>
                ))}
              </div>
              <button
                type="button"
                onClick={handleMapSave}
                disabled={saving === "map" || !selectedRoomId}
                className="btn-primary mt-4 w-full !rounded-[1rem] !px-4 !py-2.5 text-sm font-semibold"
              >
                Salva posizione tavoli
              </button>
            </div>
            <div className="surface-strong rounded-[1.25rem] p-5">
              <p className="text-xs font-bold uppercase tracking-[0.22em] text-slate-500">Tavolo selezionato</p>
              {selectedMapTable ? (
                <div className="mt-4 space-y-2 text-sm text-slate-700">
                  <p className="text-lg font-semibold text-slate-950">{selectedMapTable.name}</p>
                  <p>
                    {tableShapeLabels[selectedMapTable.shape] ?? "Forma non specificata"} -{" "}
                    {selectedMapTable.capacity} posti
                  </p>
                  <p>Stato: {occupancyLabel(selectedMapTable.occupancy_state)}</p>
                  <p>
                    Posti: {selectedMapTable.occupied_seats ?? 0}/{selectedMapTable.capacity} occupati,{" "}
                    {selectedMapTable.remaining_seats ?? selectedMapTable.capacity} residui
                  </p>
                  <p>
                    Coordinate: {selectedMapTable.pos_x} / {selectedMapTable.pos_y}
                  </p>
                  <p>Booking live: {selectedMapTable.active_booking?.customer_name || "Nessuno"}</p>
                </div>
              ) : (
                <p className="mt-4 text-sm text-slate-500">Seleziona un tavolo dalla mappa.</p>
              )}
            </div>
          </aside>

          {isMobileAgendaViewport && selectedMapTable && (
            <BottomSheet open={true} onClose={() => setSelectedMapTableId(null)} title={selectedMapTable.name}>
              <div className="space-y-3 pb-6">
                <div className="rounded-xl bg-slate-50 p-4 ring-1 ring-inset ring-slate-200/60 text-sm text-slate-700">
                  <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-slate-500">Stato</p>
                  <p className="mt-1 font-medium text-slate-900">
                    {occupancyLabel(selectedMapTable.occupancy_state)}
                  </p>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-xl bg-slate-50 p-4 ring-1 ring-inset ring-slate-200/60 text-sm text-slate-700">
                    <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-slate-500">Forma</p>
                    <p className="mt-1 font-medium text-slate-900 capitalize">
                      {tableShapeLabels[selectedMapTable.shape] ?? "Forma non specificata"}
                    </p>
                  </div>
                  <div className="rounded-xl bg-slate-50 p-4 ring-1 ring-inset ring-slate-200/60 text-sm text-slate-700">
                    <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-slate-500">Capienza</p>
                    <p className="mt-1 font-medium text-slate-900">{selectedMapTable.capacity} posti</p>
                  </div>
                </div>
                <div className="rounded-xl bg-slate-50 p-4 ring-1 ring-inset ring-slate-200/60 text-sm text-slate-700">
                  <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-slate-500">Occupazione</p>
                  <p className="mt-1 font-medium text-slate-900">
                    {selectedMapTable.occupied_seats ?? 0}/{selectedMapTable.capacity} occupati,{" "}
                    {selectedMapTable.remaining_seats ?? selectedMapTable.capacity} residui
                  </p>
                </div>
                <div className="rounded-xl bg-slate-50 p-4 ring-1 ring-inset ring-slate-200/60 text-sm text-slate-700">
                  <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-slate-500">Booking live</p>
                  <p className="mt-1 font-medium text-slate-900">
                    {selectedMapTable.active_booking?.customer_name || "Nessuno"}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={handleMapSave}
                  disabled={saving === "map" || !selectedRoomId}
                  className="btn-primary w-full"
                >
                  Salva posizione tavoli
                </button>
                <div className="grid grid-cols-2 gap-2">
                  {["free", "semi_free", "occupied", "out_of_service"].map((state) => (
                    <div
                      key={state}
                      className={`rounded-lg border px-2 py-2 text-xs font-semibold text-center ${occupancyTone(state)}`}
                    >
                      {occupancyLabel(state)}
                    </div>
                  ))}
                </div>
              </div>
            </BottomSheet>
          )}
        </section>
      )}
    </>
  );
}
