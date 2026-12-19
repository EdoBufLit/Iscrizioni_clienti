import { emptyRoomDraft, emptyTableDraft } from "./bookingUtils";
import {
  createOrgAdminRoom,
  createOrgAdminRoomTable,
  deleteOrgAdminRoom,
  deleteOrgAdminRoomTable,
  saveOrgAdminRoomMap,
  updateOrgAdminRoom,
  updateOrgAdminRoomTable,
} from "../../../../lib/api";
import type { useBookingWorkspaceState } from "./useBookingWorkspaceState";
import type { useBookingNavigation } from "./useBookingNavigation";

export function createRoomActions(
  state: ReturnType<typeof useBookingWorkspaceState>,
  navigation: Pick<ReturnType<typeof useBookingNavigation>, "refreshRooms">,
) {
  const {
    setSaving,
    roomDraft,
    setSelectedRoomId,
    setManagementOverlay,
    showToast,
    setRoomDraft,
    setDeleteTarget,
    deleteTarget,
    tableDraft,
    setSelectedMapTableId,
    loadRoomState,
    setTableDraft,
    selectedRoomId,
    mapTables,
  } = state;
  const { refreshRooms } = navigation;

  async function handleRoomSave() {
    setSaving("room");
    try {
      if (roomDraft.id) {
        await updateOrgAdminRoom(roomDraft.id, { name: roomDraft.name, is_active: roomDraft.is_active });
      } else {
        const { room } = await createOrgAdminRoom({ name: roomDraft.name, is_active: roomDraft.is_active });
        setSelectedRoomId(room.id);
      }
      await refreshRooms(roomDraft.id ?? undefined);
      setManagementOverlay(null);
      showToast({ tone: "success", title: "Sala salvata", message: "Configurazione sala aggiornata." });
    } catch (err) {
      showToast({
        tone: "error",
        title: "Salvataggio sala non riuscito",
        message: err instanceof Error ? err.message : "Errore salvataggio sala.",
      });
    } finally {
      setSaving("");
    }
  }

  async function handleRoomDelete() {
    if (!roomDraft.id) {
      setRoomDraft(emptyRoomDraft());
      return;
    }
    setDeleteTarget({ type: "room", id: roomDraft.id, name: roomDraft.name });
  }

  async function confirmRoomDelete() {
    if (!deleteTarget || deleteTarget.type !== "room") return;
    setSaving("room-delete");
    try {
      await deleteOrgAdminRoom(deleteTarget.id);
      setRoomDraft(emptyRoomDraft());
      setDeleteTarget(null);
      setManagementOverlay(null);
      await refreshRooms(null);
      showToast({
        tone: "success",
        title: "Sala eliminata",
        message: "La sala e i suoi tavoli sono stati rimossi.",
      });
    } catch (err) {
      showToast({
        tone: "error",
        title: "Eliminazione non riuscita",
        message: err instanceof Error ? err.message : "Errore eliminazione sala.",
      });
    } finally {
      setSaving("");
    }
  }

  async function handleTableSave() {
    if (!tableDraft.room_id) {
      showToast({
        tone: "error",
        title: "Seleziona una sala",
        message: "Ogni tavolo deve appartenere a una sala.",
      });
      return;
    }
    setSaving("table");
    try {
      if (tableDraft.id) {
        await updateOrgAdminRoomTable(tableDraft.id, tableDraft);
      } else {
        const { table } = await createOrgAdminRoomTable(tableDraft.room_id, tableDraft);
        setSelectedMapTableId(table.id);
      }
      setSelectedRoomId(tableDraft.room_id);
      await loadRoomState(tableDraft.room_id);
      await refreshRooms(tableDraft.room_id);
      setManagementOverlay(null);
      showToast({ tone: "success", title: "Tavolo salvato", message: "Dati tavolo aggiornati." });
    } catch (err) {
      showToast({
        tone: "error",
        title: "Salvataggio tavolo non riuscito",
        message: err instanceof Error ? err.message : "Errore salvataggio tavolo.",
      });
    } finally {
      setSaving("");
    }
  }

  async function handleTableDelete() {
    if (!tableDraft.id) {
      setTableDraft(emptyTableDraft(selectedRoomId));
      return;
    }
    setDeleteTarget({ type: "table", id: tableDraft.id, name: tableDraft.name });
  }

  async function confirmTableDelete() {
    if (!deleteTarget || deleteTarget.type !== "table") return;
    setSaving("table-delete");
    try {
      await deleteOrgAdminRoomTable(deleteTarget.id);
      setTableDraft(emptyTableDraft(selectedRoomId));
      setDeleteTarget(null);
      setManagementOverlay(null);
      if (selectedRoomId) {
        await loadRoomState(selectedRoomId);
        await refreshRooms(selectedRoomId);
      }
      showToast({ tone: "success", title: "Tavolo eliminato", message: "Il tavolo e stato rimosso dalla sala." });
    } catch (err) {
      showToast({
        tone: "error",
        title: "Eliminazione non riuscita",
        message: err instanceof Error ? err.message : "Errore eliminazione tavolo.",
      });
    } finally {
      setSaving("");
    }
  }

  async function handleMapSave() {
    if (!selectedRoomId) return;
    setSaving("map");
    try {
      await saveOrgAdminRoomMap(
        selectedRoomId,
        mapTables.map((table) => ({
          id: table.id,
          pos_x: table.pos_x,
          pos_y: table.pos_y,
          width: table.width,
          height: table.height,
        })),
      );
      await loadRoomState(selectedRoomId);
      showToast({
        tone: "success",
        title: "Mappa salvata",
        message: "Le nuove coordinate tavolo sono state registrate.",
      });
    } catch (err) {
      showToast({
        tone: "error",
        title: "Salvataggio mappa non riuscito",
        message: err instanceof Error ? err.message : "Errore salvataggio mappa.",
      });
    } finally {
      setSaving("");
    }
  }

  return {
    handleRoomSave,
    handleRoomDelete,
    confirmRoomDelete,
    handleTableSave,
    handleTableDelete,
    confirmTableDelete,
    handleMapSave,
  };
}
