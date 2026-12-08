import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";
import { beforeEach, expect, it, vi } from "vitest";
import { fetchOrgAdminMe, fetchVersion } from "../../lib/api";
import OrgAdminLayout from "./OrgAdminLayout";

vi.mock("../../lib/api", async (original) => ({
  ...await original<typeof import("../../lib/api")>(),
  fetchOrgAdminMe: vi.fn(),
  fetchVersion: vi.fn(),
}));
vi.mock("../../hooks/useStatePlatformCapabilities", () => ({ useStatePlatformCapabilities: () => ({ capabilities: null }) }));
vi.mock("../../components/onboarding", () => ({ OnboardingTour: () => null, ReviewGuideButton: () => null }));
vi.mock("../../components/theme/ThemeToggle", () => ({ default: () => null }));
vi.mock("./components/OrgAdminNotificationBell", () => ({ default: () => null }));

function Location() {
  return <output aria-label="Percorso corrente">{useLocation().pathname}</output>;
}

function show(communicationsEnabled: boolean, path = "/org-admin") {
  vi.mocked(fetchOrgAdminMe).mockResolvedValue({
    id: 2, org_id: 1, email: "direzione@example.test", role: "org_admin",
    organization: { id: 1, name: "Circolo di prova", slug: "circolo", accounting_enabled: false, communications_enabled: communicationsEnabled },
  });
  render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/org-admin" element={<OrgAdminLayout />}>
          <Route index element={<p>Home associazione</p>} />
          <Route path="comunicazioni" element={<p>Gestione comunicazioni</p>} />
          <Route path="comunicazioni-assonam" element={<p>Posta ASSONAM</p>} />
          <Route path="prenotazioni" element={<p>Gestione prenotazioni</p>} />
        </Route>
      </Routes>
      <Location />
    </MemoryRouter>,
  );
}

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(fetchVersion).mockRejectedValue(new Error("Versione non disponibile"));
});

it("nasconde le sottosezioni disattivate e apre un avviso chiudibile restando nella pagina", async () => {
  show(false);
  const sidebar = within(screen.getByRole("navigation", { name: "Navigazione area riservata" }));
  const communications = await sidebar.findByRole("button", { name: "Comunicazioni, modulo non attivo" });
  expect(sidebar.getByRole("button", { name: "Prenotazioni, modulo non attivo" })).toBeVisible();
  expect(sidebar.queryByRole("link", { name: "Campagne" })).not.toBeInTheDocument();
  expect(sidebar.queryByRole("link", { name: "Agenda" })).not.toBeInTheDocument();
  expect(sidebar.getByRole("link", { name: "Comunicazioni ASSONAM" })).toBeVisible();

  communications.focus();
  fireEvent.click(communications);
  const notice = screen.getByRole("complementary", { name: "Comunicazioni" });
  expect(notice).toHaveTextContent("Modulo aggiuntivo");
  expect(within(notice).getByRole("link", { name: /Contatta ASSONAM/ })).toHaveAttribute("href", "/contatti");
  expect(screen.getByLabelText("Percorso corrente")).toHaveTextContent("/org-admin");
  const heading = within(notice).getByRole("heading", { name: "Comunicazioni" });
  await waitFor(() => expect(heading).toHaveFocus());
  fireEvent.keyDown(heading, { key: "Escape" });
  expect(notice).not.toBeInTheDocument();
  expect(communications).toHaveFocus();
});

it("offre lo stesso avviso a fondo pagina e dentro Altro, senza aprire il modulo", async () => {
  show(false);
  const mobile = within(await screen.findByRole("navigation", { name: "Navigazione dashboard mobile" }));
  fireEvent.click(mobile.getByRole("button", { name: "Prenotazioni, modulo non attivo" }));
  const booking = screen.getByRole("complementary", { name: "Prenotazioni" });
  fireEvent.click(within(booking).getByRole("button", { name: "Chiudi avviso" }));
  fireEvent.click(mobile.getByRole("button", { name: "Altro" }));
  const sheet = screen.getByRole("dialog", { name: "Altro" });
  fireEvent.click(within(sheet).getByRole("button", { name: "Comunicazioni, modulo non attivo" }));
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  expect(screen.getByRole("complementary", { name: "Comunicazioni" })).toBeVisible();
  expect(screen.getByText("Home associazione")).toBeVisible();
});

it("mostra l’avviso su un collegamento diretto disattivato", async () => {
  show(false, "/org-admin/prenotazioni?section=agenda");
  expect(screen.queryByText("Gestione prenotazioni")).not.toBeInTheDocument();
  expect(await screen.findByRole("complementary", { name: "Prenotazioni" })).toBeVisible();
  expect(screen.queryByText("Gestione prenotazioni")).not.toBeInTheDocument();
});

it("mostra le sottosezioni e apre la pagina quando il modulo è attivo", async () => {
  show(true, "/org-admin/prenotazioni");
  expect(await screen.findByText("Gestione prenotazioni")).toBeVisible();
  const sidebar = within(screen.getByRole("navigation", { name: "Navigazione area riservata" }));
  expect(sidebar.getByRole("link", { name: "Campagne" })).toBeVisible();
  expect(sidebar.getByRole("link", { name: "Agenda" })).toBeVisible();
  expect(sidebar.queryByRole("button", { name: "Prenotazioni, modulo non attivo" })).not.toBeInTheDocument();
});
