import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../../../lib/api";
import OrganizationManageModal from "./OrganizationManageModal";

vi.mock("../../../lib/api", async original => ({
  ...await original<typeof import("../../../lib/api")>(),
  fetchOrgBatches: vi.fn(), patchOrgCardLot: vi.fn(), deleteOrgCardLot: vi.fn(),
  fetchOrganizationNumberingConfig: vi.fn().mockResolvedValue({}),
  fetchSuperAdminMembershipPaymentSettings: vi.fn().mockResolvedValue({}),
  fetchSuperAdminWhatsAppProviderSettings: vi.fn().mockResolvedValue({}),
  patchSuperAdminOrganization: vi.fn(),
}));

vi.mock("../../../components/EnrollmentQrPanel", () => ({
  default: ({ endpoint }: { endpoint: string }) => <div data-testid="enrollment-qr-panel">{endpoint}</div>,
}));

const closed: api.OrgBatch = {
  id: 10, start_no: 100, end_no: 199, next_no: 100, year: 2026,
  is_enabled: true, is_active: false, closed_by_year: true, status_label: "Chiuso per annualità",
  notes: "Acquisto conservato del 2026", total: 100, assigned: 0, remaining: 100, linked_members: 0,
  // Even a stale capability must not expose mutation controls for a closed year.
  range_editable: true, deletable: true,
};
const current: api.OrgBatch = { ...closed, id: 11, start_no: 200, end_no: 299, next_no: 200, year: 2027,
  is_active: true, closed_by_year: false, status_label: "Attivo", notes: null };

function show() {
  render(<OrganizationManageModal open modalType="view-batches" selectedOrg={{ id: 1, name: "Club collaudo" } as api.SuperAdminOrganization}
    onClose={vi.fn()} onSaved={vi.fn()} onSwitchToAddBatch={vi.fn()} />);
}

describe("Lotti annuali dell'associazione", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(api.fetchOrgBatches).mockResolvedValue({ current_year: 2027, next_reset_at: "2028-01-01T00:00:00+01:00",
      batches: [closed, current], summary: { total: 200, assigned: 0, remaining: 100 } });
  });

  it("mostra i vecchi residui in sola lettura senza modifica, riattivazione o eliminazione", async () => {
    show();
    const row = (await screen.findByText("Acquisto conservato del 2026")).closest("tr")!;
    expect(within(row).getByText("2026")).toBeVisible();
    expect(within(row).getByText("Chiuso per annualità")).toBeVisible();
    expect(within(row).getByText("Storico, non utilizzabile")).toBeVisible();
    expect(within(row).getByText("Sola lettura")).toBeVisible();
    expect(within(row).queryByRole("button")).not.toBeInTheDocument();
    expect(screen.getByText(/Per il nuovo anno occorre un nuovo acquisto/)).toBeVisible();
    expect(api.patchOrgCardLot).not.toHaveBeenCalled();
    expect(api.deleteOrgCardLot).not.toHaveBeenCalled();
  });

  it("mantiene le azioni per il lotto corrente separato dallo storico", async () => {
    show();
    const row = (await screen.findByText("200 - 299")).closest("tr")!;
    expect(within(row).getByRole("button", { name: "Elimina" })).toBeEnabled();
    fireEvent.click(within(row).getByRole("button", { name: "Modifica" }));
    expect(screen.getByRole("heading", { name: /Modifica lotto/ })).toBeVisible();
    expect(screen.getByRole("option", { name: "Attivo" })).toBeInTheDocument();
    expect(screen.getByDisplayValue("2027")).toBeDisabled();
    expect(api.patchOrgCardLot).not.toHaveBeenCalled();
  });

  it("distingue annualità di acquisto ed emissione anticipata delle sole residue", async () => {
    vi.mocked(api.fetchOrgBatches).mockResolvedValue({ current_year: 2026, next_reset_at: "2027-01-01T00:00:00+01:00",
      batches: [{ ...current, year: 2026, issuance_year: 2027, effective_issuance_year: 2027 }],
      summary: { total: 100, assigned: 0, remaining: 100 } });
    show();
    const note = await screen.findByText("Tessere residue 2027 · scadenza 01/01/2028");
    expect(note).toBeVisible();
    expect(within(note.closest("tr")!).getByText("2026")).toBeVisible();
  });

  it("non invia modifiche all'anno neanche per un lotto corrente mai utilizzato", async () => {
    vi.mocked(api.patchOrgCardLot).mockResolvedValue({ ok: true, item: { ...current, is_enabled: false } });
    show();
    const row = (await screen.findByText("200 - 299")).closest("tr")!;
    fireEvent.click(within(row).getByRole("button", { name: "Modifica" }));
    const year = screen.getByTitle("L'annualità di un lotto già creato non è modificabile");
    expect(year).toBeDisabled();
    expect(year).toHaveValue(2027);
    const status = screen.getByRole("option", { name: "Disattivo" }).closest("select")!;
    fireEvent.change(status, { target: { value: "inactive" } });
    fireEvent.click(screen.getByRole("button", { name: "Salva modifiche" }));
    await waitFor(() => expect(api.patchOrgCardLot).toHaveBeenCalledExactlyOnceWith(1, 11, { status: "inactive" }));
  });
});

describe("QR iscrizione nel Setup associazione", () => {
  it("genera il QR solo su richiesta per l'associazione selezionata senza salvare impostazioni", async () => {
    vi.clearAllMocks();
    const scroll = vi.fn();
    Object.defineProperty(HTMLElement.prototype, "scrollIntoView", { configurable: true, value: scroll });
    const props = {
      open: true,
      modalType: "branding" as const,
      onClose: vi.fn(), onSaved: vi.fn(), onSwitchToAddBatch: vi.fn(),
    };
    const { rerender } = render(<OrganizationManageModal {...props}
      selectedOrg={{ id: 41, name: "Jappa Club", slug: "jappa-club" } as api.SuperAdminOrganization} />);
    expect(screen.queryByTestId("enrollment-qr-panel")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "QR iscrizione" }));
    expect(screen.getByTestId("enrollment-qr-panel")).toHaveTextContent("/api/super-admin/organizations/41/enrollment-qr");
    expect(scroll).toHaveBeenCalled();
    expect(api.patchSuperAdminOrganization).not.toHaveBeenCalled();
    rerender(<OrganizationManageModal {...props}
      selectedOrg={{ id: 42, name: "Altro Club", slug: "altro-club" } as api.SuperAdminOrganization} />);
    await waitFor(() => expect(screen.queryByTestId("enrollment-qr-panel")).not.toBeInTheDocument());
    fireEvent.click(screen.getByRole("button", { name: "Crea QR iscrizione" }));
    expect(screen.getByTestId("enrollment-qr-panel")).toHaveTextContent("/api/super-admin/organizations/42/enrollment-qr");
    expect(api.patchSuperAdminOrganization).not.toHaveBeenCalled();
  });
});
