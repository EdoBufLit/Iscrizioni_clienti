import { act, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, expect, it, vi } from "vitest";
import { AuthError, fetchSuperAdminMe, fetchVersion } from "../../lib/api";
import SuperAdminLayout from "./SuperAdminLayout";

vi.mock("../../lib/api", async (original) => ({
  ...await original<typeof import("../../lib/api")>(),
  fetchSuperAdminMe: vi.fn(),
  fetchVersion: vi.fn(),
  superAdminLogout: vi.fn().mockResolvedValue(undefined),
}));
vi.mock("../../hooks/useStatePlatformCapabilities", () => ({ useStatePlatformCapabilities: () => ({ capabilities: null }) }));
vi.mock("../../components/theme/ThemeToggle", () => ({ default: () => null }));
vi.mock("../../components/ui/MobileDashboardNav", () => ({ default: () => null }));
vi.mock("./components/AffiliationNotificationBell", () => ({ default: () => null }));

function show(initialPath = "/super-admin/soci") {
  render(
    <MemoryRouter initialEntries={[initialPath]}>
      <Routes>
        <Route path="/super-admin" element={<SuperAdminLayout />}>
          <Route path="soci" element={<p>Elenco riservato</p>} />
          <Route path="associazioni" element={<p>Associazioni riservate</p>} />
        </Route>
        <Route path="/super-admin/login" element={<p>Login super admin</p>} />
      </Routes>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(fetchVersion).mockResolvedValue({ version: "2.0", git_sha: null, build_time: null });
  vi.mocked(fetchSuperAdminMe).mockResolvedValue({ id: 1, email: "admin@example.test", role: "super_admin" });
});

it("mostra subito la struttura, protegge i contenuti fino alla verifica e non ricarica cambiando pagina", async () => {
  let finish!: (profile: Awaited<ReturnType<typeof fetchSuperAdminMe>>) => void;
  vi.mocked(fetchSuperAdminMe).mockReturnValue(new Promise((resolve) => { finish = resolve; }));
  show();
  expect(screen.getByRole("navigation", { name: "Navigazione super admin" })).toBeVisible();
  expect(screen.queryByText("Caricamento...")).not.toBeInTheDocument();
  expect(screen.queryByText("Elenco riservato")).not.toBeInTheDocument();
  await act(async () => finish({ id: 1, email: "admin@example.test", role: "super_admin" }));
  expect(await screen.findByText("Elenco riservato")).toBeVisible();
  fireEvent.click(screen.getByRole("link", { name: "Associazioni" }));
  expect(await screen.findByText("Associazioni riservate")).toBeVisible();
  expect(fetchSuperAdminMe).toHaveBeenCalledTimes(1);
  expect(fetchVersion).toHaveBeenCalledTimes(1);
});

it("reindirizza al login quando la sessione non è autorizzata", async () => {
  vi.mocked(fetchSuperAdminMe).mockRejectedValue(new AuthError("Not authenticated"));
  show();
  expect(await screen.findByText("Login super admin")).toBeVisible();
  expect(screen.queryByText("Elenco riservato")).not.toBeInTheDocument();
});
