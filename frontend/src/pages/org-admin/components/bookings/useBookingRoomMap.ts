import { useEffect, useMemo, useRef, useState } from "react";
import { useToast } from "../../../../components/ui/ToastProvider";
import { fetchOrgAdminRoomTables, fetchOrgAdminRoomMap, type AssociationRoomTable, type AssociationRoomMap } from "../../../../lib/api";
import type { SectionTab } from "./bookingTypes";
import { emptyTableDraft, todayIso } from "./bookingUtils";

export function useBookingRoomMap(locked: boolean, section: SectionTab, selectedRoomId: number | null) {
  const { showToast } = useToast();
  const [mapDate, setMapDate] = useState(todayIso());
  const [mapTime, setMapTime] = useState("");
  const [tableDraft, setTableDraft] = useState(emptyTableDraft());
  const [roomTables, setRoomTables] = useState<AssociationRoomTable[]>([]);
  const [roomMap, setRoomMap] = useState<AssociationRoomMap | null>(null);
  const [mapTables, setMapTables] = useState<AssociationRoomTable[]>([]);
  const [selectedMapTableId, setSelectedMapTableId] = useState<number | null>(null);
  const roomGeneration = useRef(0);
  useEffect(() => {
    if (locked || !selectedRoomId) return;
    if (section === "map") void loadRoomState(selectedRoomId);
    else if (section === "rooms") void loadRoomTables(selectedRoomId);
  }, [section, selectedRoomId, mapDate, mapTime, locked]);
  const selectedRoomTables = roomTables.filter(table => table.room_id === selectedRoomId);
  const selectedMapTable = useMemo(
    () => mapTables.find((table) => table.id === selectedMapTableId) ?? null,
    [mapTables, selectedMapTableId],
  );
  async function loadRoomTables(roomId: number) {
    const generation = ++roomGeneration.current;
    try {
      const tablesResponse = await fetchOrgAdminRoomTables(roomId, { includeInactive: true });
      if (generation !== roomGeneration.current) return;
      setRoomTables(Array.isArray(tablesResponse.items) ? tablesResponse.items : []);
    } catch (err) {
      if (generation !== roomGeneration.current) return;
      showToast({
        tone: "error",
        title: "Sala non disponibile",
        message: err instanceof Error ? err.message : "Errore caricamento sala.",
      });
    }
  }

  async function loadRoomState(roomId: number, focus?: { date?: string | null; time?: string | null }) {
    const generation = ++roomGeneration.current;
    const focusDate = focus?.date ?? mapDate;
    const focusTime = focus?.time ?? mapTime;
    try {
      const [tablesResponse, mapResponse] = await Promise.all([
        fetchOrgAdminRoomTables(roomId, { includeInactive: true }),
        fetchOrgAdminRoomMap(roomId, { date: focusDate, time: focusTime || null }),
      ]);
      if (generation !== roomGeneration.current) return;
      const nextRoomTables = Array.isArray(tablesResponse.items) ? tablesResponse.items : [];
      const nextMapTables = Array.isArray(mapResponse.tables) ? mapResponse.tables : [];
      setRoomTables(nextRoomTables);
      setRoomMap({ ...mapResponse, tables: nextMapTables });
      setMapTables(nextMapTables);
      if (nextMapTables[0] && !selectedMapTableId) setSelectedMapTableId(nextMapTables[0].id);
    } catch (err) {
      if (generation !== roomGeneration.current) return;
      showToast({
        tone: "error",
        title: "Sala non disponibile",
        message: err instanceof Error ? err.message : "Errore caricamento sala.",
      });
    }
  }
  function updateMapTablePosition(tableId: number, next: { pos_x: number; pos_y: number }) {
    setMapTables((current) =>
      current.map((table) =>
        table.id === tableId ? { ...table, pos_x: next.pos_x, pos_y: next.pos_y } : table,
      ),
    );
    setTableDraft((current) =>
      current.id === tableId ? { ...current, pos_x: next.pos_x, pos_y: next.pos_y } : current,
    );
  }

  return {
    mapDate,
    setMapDate,
    mapTime,
    setMapTime,
    roomTables,
    selectedRoomTables,
    roomMap,
    mapTables,
    selectedMapTableId,
    setSelectedMapTableId,
    selectedMapTable,
    loadRoomState,
    updateMapTablePosition,
    tableDraft,
    setTableDraft,
  };
}
