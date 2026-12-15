import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, it, vi } from "vitest";
import { fetchOrgAdminAttendanceLeaderboard, fetchOrgAdminMembershipTrend, fetchOrgAdminMetrics } from "../../../lib/api";
import { AttendanceLeaderboard, MembershipSnapshot, MembershipTrend } from "./OrgAdminAnalytics";
import { invalidateSwrCache, withSwrCache } from "../../../lib/swrCache";

vi.mock("../../../lib/api", async (importOriginal) => ({
  ...await importOriginal<typeof import("../../../lib/api")>(),
  fetchOrgAdminAttendanceLeaderboard: vi.fn(),
  fetchOrgAdminMembershipTrend: vi.fn(),
  fetchOrgAdminMetrics: vi.fn(),
}));

const trend = vi.mocked(fetchOrgAdminMembershipTrend);
const attendance = vi.mocked(fetchOrgAdminAttendanceLeaderboard);

beforeEach(() => {
  vi.resetAllMocks();
  invalidateSwrCache();
});

it("replaces a stale snapshot when the real SWR refresh publishes", async () => {
  const metrics = (count: number) => ({
    members_count: count, active_members_count: count, cards_total: 12, cards_used: 0, cards_remaining: 12,
    pending_requests_count: 0, documents_pending_review: 0, documents_rejected: 0,
  });
  const original = await vi.importActual<typeof import("../../../lib/api")>("../../../lib/api");
  await withSwrCache("org-admin:metrics", 0, async () => metrics(11));
  let respond!: (response: Response) => void;
  const fetchMetrics = vi.fn(() => new Promise<Response>((resolve) => { respond = resolve; }));
  vi.stubGlobal("fetch", fetchMetrics);
  vi.mocked(fetchOrgAdminMetrics).mockImplementation(original.fetchOrgAdminMetrics);
  try {
    render(<MemoryRouter><MembershipSnapshot /></MemoryRouter>);
    const snapshot = screen.getByRole("region", { name: "Situazione attuale del tesseramento" });
    expect(snapshot).toHaveTextContent("Soci attivi11");
    await waitFor(() => expect(fetchMetrics).toHaveBeenCalledOnce());
    respond(new Response(JSON.stringify(metrics(22))));
    await waitFor(() => expect(snapshot).toHaveTextContent("Soci attivi22"));
  } finally {
    vi.unstubAllGlobals();
  }
});

it("shows only the two operational counts and distinguishes zero stock from unavailable data", async () => {
  vi.mocked(fetchOrgAdminMetrics).mockImplementation(() => withSwrCache("org-admin:metrics", 30_000, async () => ({
    members_count: 21, active_members_count: null, cards_total: 12, cards_used: 12, cards_remaining: 0,
    pending_requests_count: 9, documents_pending_review: 5, documents_rejected: 3,
  })));
  render(<MemoryRouter><MembershipSnapshot /></MemoryRouter>);
  const snapshot = screen.getByRole("region", { name: "Situazione attuale del tesseramento" });
  await waitFor(() => expect(snapshot).toHaveAttribute("aria-busy", "false"));
  expect(snapshot).toHaveTextContent("Soci attiviN/D");
  expect(snapshot).toHaveTextContent("Tessere rimanenti0");
  expect(snapshot.querySelectorAll(".org-kpi-card")).toHaveLength(2);
});

it("switches between previous periods and keeps exact values in an optional table", async () => {
  trend.mockResolvedValue({
    periods: {
      month: { start: "2026-11-01", end: "2026-11-30", points: [{ label: "01/11", count: 8 }] },
      week: { start: "2026-11-30", end: "2026-12-06", points: [{ label: "01/12", count: 3 }] },
      day: { start: "2026-12-07", end: "2026-12-07", points: [{ label: "08:00–12:00", count: 0 }] },
    },
  });
  render(<MemoryRouter><MembershipTrend /></MemoryRouter>);
  const chart = screen.getByRole("region", { name: "Andamento tesseramento" });
  const month = within(chart).getByRole("button", { name: "Mese scorso" });
  expect(month).toHaveAttribute("aria-pressed", "true");
  await waitFor(() => expect(chart).toHaveTextContent("8 tessere emesse"));
  const week = within(chart).getByRole("button", { name: "Settimana scorsa" });
  fireEvent.click(week);
  expect(week).toHaveAttribute("aria-pressed", "true");
  expect(chart).toHaveTextContent("3 tessere emesse");
  expect(within(chart).getByText("Dati del grafico").parentElement).not.toHaveAttribute("open");
  fireEvent.click(within(chart).getByRole("button", { name: "Ieri" }));
  expect(chart).toHaveTextContent("Nessuna emissione nel periodo.");
  expect(within(chart).getByRole("rowheader", { name: "08:00–12:00", hidden: true })).toBeInTheDocument();
  expect(trend).toHaveBeenCalledOnce();
});

it("filters the attendance standings by month and links to the correct member", async () => {
  attendance
    .mockResolvedValueOnce({ enabled: true, available_months: ["2026-11"], entries: [{ member_id: 1, name: "Sara Mori", total: 14 }] })
    .mockResolvedValueOnce({ enabled: true, available_months: ["2026-11"], entries: [{ member_id: 2, name: "Marta Riva", total: 7 }] });
  render(<MemoryRouter><AttendanceLeaderboard /></MemoryRouter>);
  const total = await screen.findByRole("link", { name: "Sara Mori" });
  expect(total).toHaveAttribute("href", "/org-admin/soci/1");
  const filter = screen.getByRole("combobox", { name: "Periodo della classifica" });
  fireEvent.change(filter, { target: { value: "2026-11" } });
  const monthly = await screen.findByRole("link", { name: "Marta Riva" });
  expect(monthly).toHaveAttribute("href", "/org-admin/soci/2");
  expect(monthly.closest("li")).toHaveTextContent("7 presenze");
  expect(screen.queryByRole("link", { name: "Sara Mori" })).not.toBeInTheDocument();
  expect(attendance).toHaveBeenLastCalledWith("2026-11", expect.any(AbortSignal));
});

it("omits the attendance panel for associations without attendance activity", async () => {
  attendance.mockResolvedValue({ enabled: false, available_months: [], entries: [] });
  const { container } = render(<MemoryRouter><AttendanceLeaderboard /></MemoryRouter>);
  await waitFor(() => expect(attendance).toHaveBeenCalledOnce());
  expect(container).toBeEmptyDOMElement();
});
