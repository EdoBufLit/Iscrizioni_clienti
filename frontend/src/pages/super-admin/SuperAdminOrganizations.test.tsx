import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, it, vi } from "vitest";
import * as api from "../../lib/api";
import SuperAdminOrganizations from "./SuperAdminOrganizations";

const context = vi.hoisted(() => ({ profile: { id: 1, role: "super_admin" } }));

vi.mock("react-router-dom", async (original) => ({
  ...await original<typeof import("react-router-dom")>(),
  useOutletContext: () => context,
}));
vi.mock("../../components/ui/ToastProvider", () => ({ useToast: () => ({ showToast: vi.fn() }) }));
vi.mock("../../lib/api", async (original) => ({
  ...await original<typeof import("../../lib/api")>(),
  fetchSuperAdminOrganizations: vi.fn(),
  patchSuperAdminOrganization: vi.fn(),
}));

const club: api.SuperAdminOrganization = {
  id: 1, name: "Circolo di prova", slug: "circolo-di-prova", is_active: true,
  description: null, city: null, province: null, created_at: null, card_min: null, card_max: null,
};
const awaitingPayment: api.SuperAdminOrganization = {
  ...club, id: 2, name: "Circolo in attesa", slug: "circolo-in-attesa", is_active: false,
  affiliation_application_id: 43, affiliation_status: "approved", affiliation_activation_pending: true,
};
const archived: api.SuperAdminOrganization = {
  ...club, id: 3, name: "Circolo archiviato", slug: "circolo-archiviato", is_active: false, is_archived: true,
};

beforeEach(() => {
  vi.resetAllMocks();
  let orgs = [club, awaitingPayment, archived];
  vi.mocked(api.fetchSuperAdminOrganizations).mockImplementation(async ({ status, q } = {}) => {
    const active = orgs.filter((org) => org.is_active).length;
    const suspended = orgs.length - active - 1;
    const items = orgs.filter((org) => (
      (status !== "suspended" || (!org.is_active && !org.is_archived)) &&
      (!q || org.name.toLowerCase().includes(q.toLowerCase()))
    ));
    return {
      items, page: 1, page_size: 20, total: items.length, total_pages: 1,
      summary: { total: orgs.length, active, suspended, archived: 1, pending: 1, shared: 3, dedicated: 0,
        numbering_configured: 0, numbering_missing: 3, auto: 0 },
    };
  });
  vi.mocked(api.patchSuperAdminOrganization).mockImplementation(async (id, patch) => {
    const changed = { ...orgs.find((org) => org.id === id)!, ...patch };
    orgs = orgs.map((org) => org.id === id ? changed : org);
    return changed;
  });
});

function mount() {
  return render(<MemoryRouter><SuperAdminOrganizations /></MemoryRouter>);
}

it("sospende e riattiva su conferma e aggiorna il filtro Sospese", async () => {
  mount();
  const table = within(await screen.findByRole("table"));
  fireEvent.click(table.getByRole("button", { name: `Sospendi ${club.name}` }));
  let dialog = within(screen.getByRole("dialog", { name: "Sospendi associazione" }));
  expect(api.patchSuperAdminOrganization).not.toHaveBeenCalled();
  fireEvent.click(dialog.getByRole("button", { name: "Conferma sospensione" }));
  await table.findByRole("button", { name: `Riattiva ${club.name}` });
  expect(api.patchSuperAdminOrganization).toHaveBeenLastCalledWith(club.id, { is_active: false });

  fireEvent.click(screen.getByRole("button", { name: "Sospese 2" }));
  await waitFor(() => expect(api.fetchSuperAdminOrganizations).toHaveBeenLastCalledWith(
    expect.objectContaining({ status: "suspended", page: 1 }),
  ));
  fireEvent.click(table.getByRole("button", { name: `Riattiva ${club.name}` }));
  dialog = within(screen.getByRole("dialog", { name: "Riattiva associazione" }));
  fireEvent.click(dialog.getByRole("button", { name: "Conferma riattivazione" }));
  await waitFor(() => expect(table.queryByText(club.name)).not.toBeInTheDocument());
  expect(api.patchSuperAdminOrganization).toHaveBeenLastCalledWith(club.id, { is_active: true });
  expect(screen.getByRole("button", { name: "Sospese 1" })).toHaveAttribute("aria-pressed", "true");
});

it("mantiene la ricerca nel filtro Sospese e apre la pratica in attesa dal desktop e da mobile", async () => {
  mount();
  const table = within(await screen.findByRole("table"));
  fireEvent.change(screen.getByLabelText("Stato"), { target: { value: "suspended" } });
  const search = screen.getByRole("searchbox");
  fireEvent.change(search, { target: { value: "in attesa" } });
  fireEvent.keyDown(search, { key: "Enter" });
  await waitFor(() => expect(api.fetchSuperAdminOrganizations).toHaveBeenLastCalledWith(
    expect.objectContaining({ status: "suspended", q: "in attesa" }),
  ));
  const link = table.getByRole("link", { name: "Pagamento e accesso" });
  expect(link).toHaveAttribute("href", "/super-admin/affiliazioni?applicationId=43");
  expect(within(screen.getByRole("article", { name: awaitingPayment.name })).getByRole("link", { name: "Pagamento e accesso" }))
    .toHaveAttribute("href", link.getAttribute("href"));
  expect(table.queryByRole("button", { name: /Riattiva/ })).not.toBeInTheDocument();
  expect(table.queryByText(archived.name)).not.toBeInTheDocument();
});
