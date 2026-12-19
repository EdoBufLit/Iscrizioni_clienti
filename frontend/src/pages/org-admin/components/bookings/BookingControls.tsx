// Extracted from OrgAdminBookings.tsx during Phase 5; behavior unchanged.
import { bookingStatuses, formatServiceStatusLabel, occupancyLabel, serviceStatusButtonLabel } from "./bookingUtils";
import type { AssociationBooking, AssociationRoom, AssociationRoomTable } from "../../../../lib/api";

export function BookingServiceStatusControls(props: {
  booking: AssociationBooking;
  onStatusChange: (status: string) => void;
  saving: boolean;
  compact?: boolean;
}) {
  return (
    <div className={props.compact ? "booking-service-status-panel booking-service-status-panel--compact" : "booking-service-status-panel"}>
      <p>Stato servizio</p>
      <div className="booking-service-status-grid">
        {bookingStatuses.map((status) => (
          <button
            key={status}
            type="button"
            onClick={() => props.onStatusChange(status)}
            disabled={props.saving}
            aria-pressed={props.booking.status === status}
            aria-label={formatServiceStatusLabel(status)}
            title={formatServiceStatusLabel(status)}
            className={`booking-service-status-button ${status === "no_show" ? "is-wide" : ""} ${
              props.booking.status === status ? "is-active" : ""
            }`}
          >
            {serviceStatusButtonLabel(status)}
          </button>
        ))}
      </div>
      <div className="booking-inline-actions">
        <button
          type="button"
          className="booking-inline-action"
          disabled={props.saving || props.booking.status === "completed"}
          onClick={() => props.onStatusChange("completed")}
        >
          Completa
        </button>
      </div>
    </div>
  );
}

export function BookingAssignmentPicker(props: {
  rooms: AssociationRoom[];
  assignmentRoomId: number | "";
  setAssignmentRoomId: (value: number | "") => void;
  assignmentTableId: number | "";
  setAssignmentTableId: (value: number | "") => void;
  assignmentTables: AssociationRoomTable[];
  compact?: boolean;
}) {
  const selectRoom = (roomId: number | "") => {
    props.setAssignmentRoomId(roomId);
    props.setAssignmentTableId("");
  };
  return (
    <div className={props.compact ? "booking-assignment-picker booking-assignment-picker--compact" : "booking-assignment-picker"}>
      <div className="booking-assignment-picker__rail" aria-label="Scegli sala">
        <button
          type="button"
          className={props.assignmentRoomId === "" ? "is-selected" : ""}
          onClick={() => selectRoom("")}
        >
          Non assegnato
        </button>
        {props.rooms.map((room) => (
          <button
            key={room.id}
            type="button"
            className={props.assignmentRoomId === room.id ? "is-selected" : ""}
            onClick={() => selectRoom(room.id)}
          >
            {room.name}
          </button>
        ))}
      </div>
      {props.assignmentRoomId ? (
        <div className="booking-assignment-picker__tables" aria-label="Scegli tavolo">
          <button
            type="button"
            className={props.assignmentTableId === "" ? "is-selected" : ""}
            onClick={() => props.setAssignmentTableId("")}
          >
            Solo sala
          </button>
          {props.assignmentTables.map((table) => {
            const disabled =
              !table.is_active
              || table.is_out_of_service
              || (table.occupancy_state === "occupied" && props.assignmentTableId !== table.id);
            return (
              <button
                key={table.id}
                type="button"
                className={props.assignmentTableId === table.id ? "is-selected" : ""}
                disabled={disabled}
                onClick={() => props.setAssignmentTableId(table.id)}
              >
                <strong>{table.name}</strong>
                <span>{table.occupied_seats ?? 0}/{table.capacity} posti</span>
                <em>{occupancyLabel(table.occupancy_state)}{table.occupancy_state === "semi_free" ? ` - ${table.remaining_seats ?? 0} residui` : ""}</em>
                {disabled ? <em>Non disponibile</em> : null}
              </button>
            );
          })}
        </div>
      ) : null}
    </div>
  );
}
