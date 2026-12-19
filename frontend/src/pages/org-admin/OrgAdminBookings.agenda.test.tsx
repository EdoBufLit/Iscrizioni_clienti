import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, it, vi } from "vitest";
import * as api from "../../lib/api";
import OrgAdminBookings from "./OrgAdminBookings";

vi.mock("../../components/ui/ToastProvider", () => ({ useToast: () => ({ showToast: vi.fn() }) }));
vi.mock("../../components/bookings/RoomFloorMap", () => ({ RoomFloorMap: () => null }));
vi.mock("../../lib/api", async (original) => ({
  ...await original<typeof import("../../lib/api")>(),
  fetchOrgAdminFormSummaries: vi.fn(),
  fetchOrgAdminRooms: vi.fn(),
  fetchOrgAdminBookingEventSeries: vi.fn(),
  fetchOrgAdminBooking: vi.fn(),
  fetchOrgAdminBookingsAgendaDay: vi.fn(),
  fetchOrgAdminBookingSummary: vi.fn(),
  fetchOrgAdminRoomTables: vi.fn(),
  fetchOrgAdminRoomMap: vi.fn(),
}));

const booking = {
  id: 1,
  customer_name: "Socio Agenda",
  customer_email: "agenda@example.test",
  status: "pending",
  booking_date: "2026-12-14",
  booking_time: "20:00",
  party_size: 2,
  room_id: 1,
  table_id: null,
  room: null,
  table: null,
  form_id: null,
  submission_id: null,
  source_form: null,
  request_status: null,
  notes: null,
} as unknown as api.AssociationBooking;
const room = { id: 1, name: "Sala test", is_active: true, tables_count: 0 } as unknown as api.AssociationRoom;

beforeEach(() => {
  vi.resetAllMocks();
  Object.defineProperty(window, "matchMedia", {
    configurable: true,
    value: vi.fn(() => ({ matches: false, addEventListener: vi.fn(), removeEventListener: vi.fn() })),
  });
  vi.mocked(api.fetchOrgAdminFormSummaries).mockResolvedValue({ items: [], total: 0, field_types: [], visibility_options: [] });
  vi.mocked(api.fetchOrgAdminRooms).mockResolvedValue({ items: [room], total: 1 });
  vi.mocked(api.fetchOrgAdminBookingEventSeries).mockResolvedValue({ items: [], total: 0 });
  vi.mocked(api.fetchOrgAdminBooking).mockResolvedValue({ booking });
  vi.mocked(api.fetchOrgAdminBookingsAgendaDay).mockResolvedValue({ items: [booking], total: 201, date: booking.booking_date ?? "2026-12-14" });
  vi.mocked(api.fetchOrgAdminBookingSummary).mockResolvedValue({
    days: [{ date: booking.booking_date!, total: 201, pending: 201, confirmed: 0, completed: 0, party_size: 402, request_pending: 201 }],
  });
  vi.mocked(api.fetchOrgAdminRoomTables).mockResolvedValue({ items: [], total: 0 });
  vi.mocked(api.fetchOrgAdminRoomMap).mockResolvedValue({ room, tables: [], totals: { tables: 0, free: 0, semi_free: 0, occupied: 0, out_of_service: 0 } } as unknown as api.AssociationRoomMap);
});

it("avvia cinque richieste indipendenti e non carica tavoli o mappa nella sola agenda", async () => {
  render(<MemoryRouter initialEntries={["/org-admin/prenotazioni?date=2026-12-14"]}><OrgAdminBookings /></MemoryRouter>);
  expect(await screen.findByText("Socio Agenda")).toBeVisible();
  await waitFor(() => expect(api.fetchOrgAdminBookingSummary).toHaveBeenCalledOnce());
  expect(api.fetchOrgAdminFormSummaries).toHaveBeenCalledOnce();
  expect(api.fetchOrgAdminRooms).toHaveBeenCalledOnce();
  expect(api.fetchOrgAdminBookingEventSeries).toHaveBeenCalledOnce();
  expect(api.fetchOrgAdminBookingsAgendaDay).toHaveBeenCalledOnce();
  expect(api.fetchOrgAdminRoomTables).not.toHaveBeenCalled();
  expect(api.fetchOrgAdminRoomMap).not.toHaveBeenCalled();
});

it("ricarica solo la giornata al cambio pagina e non ripete il riepilogo", async () => {
  render(<MemoryRouter initialEntries={["/org-admin/prenotazioni?date=2026-12-14"]}><OrgAdminBookings /></MemoryRouter>);
  expect(await screen.findByText("Socio Agenda")).toBeVisible();
  await waitFor(() => expect(api.fetchOrgAdminBookingSummary).toHaveBeenCalledOnce());
  fireEvent.click(screen.getByRole("button", { name: "Successiva" }));
  await waitFor(() => expect(api.fetchOrgAdminBookingsAgendaDay).toHaveBeenLastCalledWith(expect.objectContaining({ offset: 100 })));
  expect(api.fetchOrgAdminBookingsAgendaDay).toHaveBeenCalledTimes(2);
  expect(api.fetchOrgAdminBookingSummary).toHaveBeenCalledTimes(1);
});

it("ignora una risposta giornaliera arrivata fuori ordine", async () => {
  let resolveFirst!: (value: Awaited<ReturnType<typeof api.fetchOrgAdminBookingsAgendaDay>>) => void;
  let resolveSecond!: (value: Awaited<ReturnType<typeof api.fetchOrgAdminBookingsAgendaDay>>) => void;
  vi.mocked(api.fetchOrgAdminBookingsAgendaDay)
    .mockReturnValueOnce(new Promise((resolve) => { resolveFirst = resolve; }))
    .mockReturnValueOnce(new Promise((resolve) => { resolveSecond = resolve; }));
  render(<MemoryRouter initialEntries={["/org-admin/prenotazioni?date=2026-12-14"]}><OrgAdminBookings /></MemoryRouter>);
  await waitFor(() => expect(api.fetchOrgAdminBookingsAgendaDay).toHaveBeenCalledTimes(1));
  fireEvent.click(await screen.findByRole("tab", { name: /Tutte/ }));
  await waitFor(() => expect(api.fetchOrgAdminBookingsAgendaDay).toHaveBeenCalledTimes(2));
  const newer = { ...booking, id: 2, customer_name: "Risposta nuova" };
  const older = { ...booking, id: 3, customer_name: "Risposta vecchia" };
  resolveSecond({ items: [newer], total: 1, date: booking.booking_date! } as Awaited<ReturnType<typeof api.fetchOrgAdminBookingsAgendaDay>>);
  expect(await screen.findByText("Risposta nuova")).toBeVisible();
  resolveFirst({ items: [older], total: 1, date: booking.booking_date! } as Awaited<ReturnType<typeof api.fetchOrgAdminBookingsAgendaDay>>);
  await Promise.resolve();
  expect(screen.queryByText("Risposta vecchia")).not.toBeInTheDocument();
});

it("carica mappa e tavoli solo entrando nella sezione dedicata", async () => {
  render(<MemoryRouter initialEntries={["/org-admin/prenotazioni?date=2026-12-14"]}><OrgAdminBookings /></MemoryRouter>);
  expect(await screen.findByText("Socio Agenda")).toBeVisible();
  expect(api.fetchOrgAdminRoomMap).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button", { name: "Mappa sala" }));
  await waitFor(() => expect(api.fetchOrgAdminRoomMap).toHaveBeenCalledOnce());
  expect(api.fetchOrgAdminRoomTables).toHaveBeenCalledOnce();
});

it("opens the selected room's table editor without loading the floor map", async () => {
  render(<MemoryRouter><OrgAdminBookings /></MemoryRouter>);
  fireEvent.click(await screen.findByRole("button", { name: /Sale.*Tavoli/ }));
  expect(await screen.findByRole("button", { name: "Sala test" })).toHaveAttribute("aria-pressed", "true");
  fireEvent.click(screen.getByRole("button", { name: "+ Tavolo" }));
  expect(await screen.findByText("Nuovo tavolo")).toBeVisible();
  expect(api.fetchOrgAdminRoomMap).not.toHaveBeenCalled();
});
