import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Outlet, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../../lib/api";
import type { DashboardContext } from "./DashboardLayout";
import DashboardHome from "./DashboardHome";

vi.mock("../../lib/api", async (original) => ({
  ...await original<typeof import("../../lib/api")>(),
  fetchMemberMembership: vi.fn(), fetchMemberNotifications: vi.fn(),
}));
vi.mock("./TemporaryMembershipPanel", () => ({ default: () => null }));

const profile: api.MemberProfile = {
  id: 41, first_name: "Giulia", last_name: "Collaudo", email: "giulia@example.test",
  phone: null, fiscal_code: null, status: "active", card_no: 31101,
  card_status: "attiva", card_year: 2027, membership_type: "annual", membership_type_label: "Annuale",
  joined_at: "2026-11-15T10:00:00Z", valid_until: "2028-01-01T22:59:59Z",
  card_verification_url: "https://assonam.it/v/fixture",
  organization: { id: 2, name: "Golden Age Club", slug: "golden-age-club" },
};

beforeEach(() => {
  vi.resetAllMocks();
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date("2026-11-15T12:00:00Z"));
  vi.mocked(api.fetchMemberMembership).mockResolvedValue({ current: null, renewal: null, can_renew: false } as api.MemberMembershipResponse);
  vi.mocked(api.fetchMemberNotifications).mockResolvedValue({ items: [], unread_count: 0 });
});
afterEach(() => vi.useRealTimers());

describe("Annualità effettiva della tessera nel riepilogo socio", () => {
  it("mostra l’anniversario individuale anche con un anno di numerazione precedente", async () => {
    const user: api.MemberProfile = {
      ...profile,
      card_year: 2026,
      valid_until: "2027-06-15T23:59:59+02:00",
      organization: { id: 2, name: "Circolo associato", slug: "circolo-associato" },
    };
    const context: DashboardContext = { user, loading: false, profileError: null, reloadProfile: vi.fn(), offline: false };
    const { container } = render(<MemoryRouter><Routes><Route element={<Outlet context={context} />}>
      <Route path="*" element={<DashboardHome />} />
    </Route></Routes></MemoryRouter>);
    await waitFor(() => expect(api.fetchMemberMembership).toHaveBeenCalledOnce());
    expect(container.querySelector(".member-card-face-front")).toHaveTextContent("2026");
    expect(screen.getByText("Scadenza 15/06/2027")).toBeVisible();
    expect(screen.getByText(/intestata a Giulia Collaudo/)).toHaveTextContent("anno 2026, scadenza 15/06/2027");
  });

  it.each([
    ["golden-age-club", false], ["golden-age-club", true],
    ["another-club", false], ["another-club", true],
  ] as const)("mostra 2027 e 01/01/2028 per %s, dati nested=%s", async (slug, nested) => {
    const user: api.MemberProfile = {
      ...profile, organization: { ...profile.organization!, slug },
      ...(nested ? {
        card_year: 2026, valid_until: null,
        card: { number: 31101, status: "attiva", year: 2027,
          verification_url: profile.card_verification_url!, valid_until: "2028-01-01T22:59:59" },
      } : {}),
    };
    const context: DashboardContext = { user, loading: false, profileError: null, reloadProfile: vi.fn(), offline: false };
    const { container } = render(<MemoryRouter><Routes><Route element={<Outlet context={context} />}>
      <Route path="*" element={<DashboardHome />} />
    </Route></Routes></MemoryRouter>);
    await waitFor(() => expect(api.fetchMemberMembership).toHaveBeenCalledOnce());
    expect(container.querySelector(".member-card-face-front")).toHaveTextContent("2027");
    expect(container.querySelector(".member-card-face-front")).not.toHaveTextContent("2026");
    expect(screen.getByText("Scadenza 01/01/2028")).toBeVisible();
    fireEvent.click(screen.getByRole("button", { name: "Mostra QR" }));
    expect(container.querySelector(".member-card-face-back")).toHaveTextContent("2027");
    expect(container.querySelector(".member-card-face-back")).toHaveTextContent("01/01/2028");
    expect(screen.getByText(/intestata a Giulia Collaudo/)).toHaveTextContent("anno 2027, scadenza 01/01/2028");
  });
});
