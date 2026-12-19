import { useBookingRoomMap } from "./useBookingRoomMap";
import { useBookingAgenda } from "./useBookingAgenda";
import type { BookingManagementOverlay, SectionTab } from "./bookingTypes";
import {
  emptyEventSeriesDraft,
  emptyRoomDraft,
  firstDayOfMonthIso,
  normalizeSection,
  parsePositiveInt,
  todayIso,
} from "./bookingUtils";
import { useToast } from "../../../../components/ui/ToastProvider";
import {
  type AssociationBooking,
  type AssociationFormSummary,
  type OrgAdminBookingEventSeries,
  type AssociationRoom,
  type AssociationRoomTable,
} from "../../../../lib/api";
import { useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
function useBookingSelection(queryBookingId: number | null) {
  const [selectedBookingId, setSelectedBookingId] = useState<number | null>(queryBookingId);
  const [externalBookingTarget, setExternalBookingTarget] = useState<number | null>(queryBookingId);
  const [selectedBooking, setSelectedBooking] = useState<AssociationBooking | null>(null);
  const [isMobileAgendaViewport, setIsMobileAgendaViewport] = useState(() =>
    typeof window !== "undefined" ? window.matchMedia("(max-width: 720px)").matches : false,
  );
  return {
    selectedBookingId,
    setSelectedBookingId,
    externalBookingTarget,
    setExternalBookingTarget,
    selectedBooking,
    setSelectedBooking,
    isMobileAgendaViewport,
    setIsMobileAgendaViewport,
  };
}

function useBookingDecisionState() {
  const [requestActionState, setRequestActionState] = useState<"idle" | "loading" | "success" | "error">("idle");
  const [requestActionError, setRequestActionError] = useState<string | null>(null);
  const [requestConfirmOpen, setRequestConfirmOpen] = useState<false | "confirmed" | "pending">(false);
  const [requestRejectOpen, setRequestRejectOpen] = useState(false);
  return {
    requestActionState,
    setRequestActionState,
    requestActionError,
    setRequestActionError,
    requestConfirmOpen,
    setRequestConfirmOpen,
    requestRejectOpen,
    setRequestRejectOpen,
  };
}

function useTableAssignment() {
  const [assignmentRoomId, setAssignmentRoomId] = useState<number | "">("");
  const [assignmentTableId, setAssignmentTableId] = useState<number | "">("");
  const [assignmentTables, setAssignmentTables] = useState<AssociationRoomTable[]>([]);
  return {
    assignmentRoomId,
    setAssignmentRoomId,
    assignmentTableId,
    setAssignmentTableId,
    assignmentTables,
    setAssignmentTables,
  };
}

function useManualBookingDraft() {
  // Manual booking creation
  const [isCreatingManual, setIsCreatingManual] = useState(false);
  const [manualDraft, setManualDraft] = useState({
    customer_name: "",
    customer_email: "",
    customer_phone: "",
    booking_date: todayIso(),
    booking_time: "20:00",
    party_size: 2,
    room_id: "" as number | "",
    table_id: "" as number | "",
    status: "confirmed",
    notes: "",
  });
  const [manualDraftTables, setManualDraftTables] = useState<AssociationRoomTable[]>([]);
  return {
    isCreatingManual,
    setIsCreatingManual,
    manualDraft,
    setManualDraft,
    manualDraftTables,
    setManualDraftTables,
  };
}

export function useBookingWorkspaceState() {
  const { showToast } = useToast();
  const [searchParams, setSearchParams] = useSearchParams();
  const queryBookingId = parsePositiveInt(searchParams.get("bookingId"));
  const [loading, setLoading] = useState(true);
  const [locked, setLocked] = useState(false);
  const [section, setSectionState] = useState<SectionTab>(
    queryBookingId ? "agenda" : normalizeSection(searchParams.get("section")),
  );
  const {
    statusFilter,
    setStatusFilter,
    formFilter,
    setFormFilter,
    dayFilter,
    setDayFilter,
    listItems,
    setListItems,
    periodDays,
    dayTotal,
    dayPage,
    setDayPage,
    selectedCalendarDate,
    setSelectedCalendarDate,
    loadBookings,
    cancelDayRequest,
  } = useBookingAgenda(locked, queryBookingId, searchParams.get("date"));
  const [agendaMonth, setAgendaMonth] = useState(firstDayOfMonthIso(todayIso()));
  const [forms, setForms] = useState<AssociationFormSummary[]>([]);
  const [rooms, setRooms] = useState<AssociationRoom[]>([]);
  const [selectedRoomId, setSelectedRoomId] = useState<number | null>(null);
  const {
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
  } = useBookingRoomMap(locked, section, selectedRoomId);
  const [roomDraft, setRoomDraft] = useState(emptyRoomDraft());
  const [eventSeries, setEventSeries] = useState<OrgAdminBookingEventSeries[]>([]);
  const [eventSeriesDraft, setEventSeriesDraft] = useState(emptyEventSeriesDraft());
  const [ready, setReady] = useState(false);
  const dailySummary = useMemo(() => new Map(periodDays.map((day) => [day.date, day])), [periodDays]);
  const bookingSelection = useBookingSelection(queryBookingId);
  const bookingDecisionState = useBookingDecisionState();
  const tableAssignment = useTableAssignment();
  const [saving, setSaving] = useState("");
  const mutationLock = useRef(false);
  const [deleteTarget, setDeleteTarget] = useState<null | { type: "room" | "table"; id: number; name: string }>(
    null,
  );
  const [managementOverlay, setManagementOverlay] = useState<BookingManagementOverlay>(null);

  const manualBookingDraft = useManualBookingDraft();
  return {
    showToast,
    searchParams,
    setSearchParams,
    queryBookingId,
    loading,
    ...bookingDecisionState,
    setLoading,
    locked,
    setLocked,
    section,
    setSectionState,
    statusFilter,
    setStatusFilter,
    formFilter,
    setFormFilter,
    dayFilter,
    setDayFilter,
    listItems,
    setListItems,
    periodDays,
    dayTotal,
    dayPage,
    setDayPage,
    selectedCalendarDate,
    setSelectedCalendarDate,
    loadBookings,
    cancelDayRequest,
    agendaMonth,
    setAgendaMonth,
    forms,
    setForms,
    rooms,
    setRooms,
    selectedRoomId,
    setSelectedRoomId,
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
    roomDraft,
    setRoomDraft,
    eventSeries,
    setEventSeries,
    eventSeriesDraft,
    setEventSeriesDraft,
    ready,
    setReady,
    dailySummary,
    ...bookingSelection,
    ...tableAssignment,
    saving,
    setSaving,
    mutationLock,
    deleteTarget,
    setDeleteTarget,
    managementOverlay,
    setManagementOverlay,
    ...manualBookingDraft,
  };
}
