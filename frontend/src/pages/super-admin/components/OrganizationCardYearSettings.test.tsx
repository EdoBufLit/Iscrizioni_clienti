import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../../../lib/api";
import OrganizationManageModal from "./OrganizationManageModal";

vi.mock("../../../lib/api", async (original) => ({
  ...await original<typeof import("../../../lib/api")>(),
  fetchOrganizationNumberingConfig: vi.fn(),
  fetchSuperAdminMembershipPaymentSettings: vi.fn(),
  fetchSuperAdminWhatsAppProviderSettings: vi.fn(),
  patchSuperAdminOrganization: vi.fn(),
  patchSuperAdminMembershipPaymentSettings: vi.fn(),
  fetchOrganizationCardYearSettings: vi.fn(),
  patchOrganizationCardYearSettings: vi.fn(),
}));

const paymentSettings = {
  payment_provider: "none", payment_required_before_card: false,
  membership_payment_label: null, membership_fee_amount: null, membership_fee_currency: "EUR",
  payment_button_label: "Paga con carta", sumup_enabled: false,
  sumup_api_key_configured: false, sumup_api_key_last4: null, sumup_api_key_configured_at: null,
} as api.SuperAdminMembershipPaymentSettings;

const batch: api.OrganizationCardYearBatch = {
  id: 31, year: 2026, issuance_year: null, effective_issuance_year: 2026,
  next_year_enabled: false, start_no: 31001, end_no: 31300,
  start_label: "31.001", end_label: "31.300", total: 300,
  assigned: 19, reserved: 2, remaining: 279, created_at: "2026-11-14T18:30:00Z",
  recharge_request_id: 42, editable: true,
};

const initialSettings = (): api.OrganizationCardYearSettings => ({
  organization_id: 41, current_year: 2026, next_year: 2027,
  next_year_expires_on: "2028-01-01", future_requests_next_year: false,
  future_requests_source_year: null, batches: [batch, { ...batch, id: 30, start_label: "30.701", end_label: "31.000" }],
});

const org = { id: 41, name: "Golden Age Club", slug: "golden-age-club" } as api.SuperAdminOrganization;

function show() {
  const onSaved = vi.fn();
  const onClose = vi.fn();
  const props = {
    open: true, modalType: "branding" as const, selectedOrg: org,
    onSaved, onClose, onSwitchToAddBatch: vi.fn(),
  };
  const result = render(<OrganizationManageModal {...props} />);
  return { ...result, props, onSaved, onClose };
}

async function openAnnuality() {
  fireEvent.click(screen.getByRole("button", { name: "Annualità tessere" }));
  return {
    batchFlag: await screen.findByRole("checkbox", { name: "Anticipa al 2027 le tessere residue del lotto selezionato" }),
    futureFlag: screen.getByRole("checkbox", { name: "Anticipa al 2027 i nuovi lotti richiesti nel 2026" }),
  };
}

describe("Eccezioni annualità nel setup associazione", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    Object.defineProperty(HTMLElement.prototype, "scrollIntoView", { configurable: true, value: vi.fn() });
    vi.mocked(api.fetchOrganizationNumberingConfig).mockResolvedValue({ numbering_mode: "shared_assonam" } as api.OrganizationNumberingConfig);
    vi.mocked(api.fetchSuperAdminMembershipPaymentSettings).mockResolvedValue(paymentSettings);
    vi.mocked(api.patchSuperAdminMembershipPaymentSettings).mockResolvedValue(paymentSettings);
    vi.mocked(api.fetchSuperAdminWhatsAppProviderSettings).mockResolvedValue({ provider: "green_api" } as api.SuperAdminWhatsAppProviderSettings);
    vi.mocked(api.fetchOrganizationCardYearSettings).mockResolvedValue(initialSettings());
    vi.mocked(api.patchOrganizationCardYearSettings).mockImplementation(async (_id, payload) => {
      const settings = initialSettings();
      return {
        ...settings,
        future_requests_next_year: payload.future_requests_next_year ?? false,
        batches: settings.batches.map((item) => item.id === payload.batch_id
          ? { ...item, next_year_enabled: payload.batch_next_year ?? false } : item),
      };
    });
  });

  it("carica le opzioni su richiesta e mostra residui, prenotazioni e scadenza senza salvare", async () => {
    show();
    expect(api.fetchOrganizationCardYearSettings).not.toHaveBeenCalled();
    const { batchFlag, futureFlag } = await openAnnuality();
    expect(api.fetchOrganizationCardYearSettings).toHaveBeenCalledExactlyOnceWith(41);
    expect(batchFlag).not.toBeChecked();
    expect(futureFlag).not.toBeChecked();
    expect(screen.queryByRole("checkbox", { name: "Validità di 12 mesi dall’emissione" })).not.toBeInTheDocument();
    expect(screen.getByText("279")).toBeVisible();
    expect(screen.getByText("19")).toBeVisible();
    expect(screen.getByText("2")).toBeVisible();
    expect(screen.getByText(/già assegnate e le prenotazioni in corso mantengono/)).toBeVisible();
    fireEvent.click(batchFlag);
    expect(screen.getByText(/saranno emesse per il 2027, con scadenza 01\/01\/2028/)).toBeVisible();
    expect(futureFlag).not.toBeChecked();
    expect(api.patchOrganizationCardYearSettings).not.toHaveBeenCalled();
  });

  it("salva la validità di 12 mesi per la numerazione dedicata", async () => {
    vi.mocked(api.fetchOrganizationCardYearSettings).mockResolvedValue({
      ...initialSettings(),
      rolling_validity_eligible: true,
      annual_card_rolling_validity: false,
    });
    const { onSaved } = show();
    await openAnnuality();
    const rolling = screen.getByRole("checkbox", { name: "Validità di 12 mesi dall’emissione" });
    expect(rolling).not.toBeChecked();
    fireEvent.click(rolling);
    fireEvent.click(screen.getByRole("button", { name: "Salva modifiche" }));
    await waitFor(() => expect(api.patchOrganizationCardYearSettings).toHaveBeenCalledExactlyOnceWith(
      41, { annual_card_rolling_validity: true },
    ));
    expect(onSaved).toHaveBeenCalledOnce();
  });

  it.each(["lotto", "future"] as const)("salva il flag %s senza modificare l'altro", async (choice) => {
    const { onSaved, onClose } = show();
    const { batchFlag, futureFlag } = await openAnnuality();
    fireEvent.click(choice === "lotto" ? batchFlag : futureFlag);
    fireEvent.click(screen.getByRole("button", { name: "Salva modifiche" }));
    await waitFor(() => expect(api.patchOrganizationCardYearSettings).toHaveBeenCalledExactlyOnceWith(41,
      choice === "lotto" ? { batch_id: 31, batch_next_year: true } : { future_requests_next_year: true },
    ));
    expect(onSaved).toHaveBeenCalledOnce();
    expect(onClose).toHaveBeenCalledOnce();
  });

  it("mantiene le scelte cambiando lotto e sezione e salva entrambi i flag insieme", async () => {
    show();
    const { batchFlag, futureFlag } = await openAnnuality();
    fireEvent.click(batchFlag);
    fireEvent.change(screen.getByLabelText("Lotto richiesto"), { target: { value: "30" } });
    expect(batchFlag).not.toBeChecked();
    fireEvent.change(screen.getByLabelText("Lotto richiesto"), { target: { value: "31" } });
    expect(batchFlag).toBeChecked();
    fireEvent.click(futureFlag);
    fireEvent.click(screen.getByRole("button", { name: "Generale" }));
    fireEvent.click(screen.getByRole("button", { name: "Annualità tessere" }));
    expect(batchFlag).toBeChecked();
    expect(futureFlag).toBeChecked();
    expect(api.fetchOrganizationCardYearSettings).toHaveBeenCalledOnce();
    fireEvent.click(screen.getByRole("button", { name: "Salva modifiche" }));
    await waitFor(() => expect(api.patchOrganizationCardYearSettings).toHaveBeenCalledExactlyOnceWith(41, {
      batch_id: 31, batch_next_year: true, future_requests_next_year: true,
    }));
  });

  it("lascia aperto il setup in caso di errore salvataggio e permette di riprovare", async () => {
    vi.mocked(api.patchOrganizationCardYearSettings).mockRejectedValueOnce(new Error("Lotto non più disponibile"));
    const { onClose, onSaved } = show();
    const { batchFlag } = await openAnnuality();
    fireEvent.click(batchFlag);
    fireEvent.click(screen.getByRole("button", { name: "Salva modifiche" }));
    expect(await screen.findByText("Lotto non più disponibile")).toBeVisible();
    expect(onClose).not.toHaveBeenCalled();
    expect(onSaved).not.toHaveBeenCalled();
    expect(batchFlag).toBeChecked();
    fireEvent.click(screen.getByRole("button", { name: "Salva modifiche" }));
    await waitFor(() => expect(onClose).toHaveBeenCalledOnce());
    expect(api.patchOrganizationCardYearSettings).toHaveBeenCalledTimes(2);
  });

  it("recupera un errore di caricamento e ricarica i flag quando il setup viene riaperto", async () => {
    vi.mocked(api.fetchOrganizationCardYearSettings).mockRejectedValueOnce(new Error("Servizio momentaneamente occupato"));
    const { rerender, props } = show();
    fireEvent.click(screen.getByRole("button", { name: "Annualità tessere" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Servizio momentaneamente occupato");
    fireEvent.click(screen.getByRole("button", { name: "Riprova" }));
    const batchFlag = await screen.findByRole("checkbox", { name: /le tessere residue/ });
    fireEvent.click(batchFlag);
    rerender(<OrganizationManageModal {...props} open={false} />);
    rerender(<OrganizationManageModal {...props} />);
    const reopened = await openAnnuality();
    expect(reopened.batchFlag).not.toBeChecked();
    expect(api.fetchOrganizationCardYearSettings).toHaveBeenCalledTimes(3);
    expect(api.patchOrganizationCardYearSettings).not.toHaveBeenCalled();
  });

  it("mostra la propria annualità per un vecchio lotto anticipato ora in sola lettura", async () => {
    vi.mocked(api.fetchOrganizationCardYearSettings).mockResolvedValue({
      ...initialSettings(), current_year: 2027, next_year: 2028, next_year_expires_on: "2029-01-01",
      batches: [{ ...batch, issuance_year: 2027, effective_issuance_year: 2027, next_year_enabled: true, editable: false }],
    });
    show();
    fireEvent.click(screen.getByRole("button", { name: "Annualità tessere" }));
    const batchFlag = await screen.findByRole("checkbox", { name: /Anticipa al 2027 le tessere residue/ });
    expect(batchFlag).toBeChecked();
    expect(batchFlag).toBeDisabled();
    expect(screen.getByText(/saranno emesse per il 2027, con scadenza 01\/01\/2028/)).toBeVisible();
    expect(screen.getByRole("checkbox", { name: /Anticipa al 2028 i nuovi lotti richiesti nel 2027/ })).not.toBeChecked();
  });

  it("permette di salvare altre sezioni lasciando il caricamento annualità ancora in corso", async () => {
    vi.mocked(api.fetchOrganizationCardYearSettings).mockReturnValue(new Promise(() => {}));
    show();
    fireEvent.click(screen.getByRole("button", { name: "Annualità tessere" }));
    expect(await screen.findByRole("status")).toHaveTextContent("Caricamento annualità");
    expect(screen.getByRole("button", { name: "Salva modifiche" })).toBeDisabled();
    fireEvent.click(screen.getByRole("button", { name: "Generale" }));
    expect(screen.getByRole("button", { name: "Salva modifiche" })).toBeEnabled();
    expect(api.patchOrganizationCardYearSettings).not.toHaveBeenCalled();
  });

  it("non riscrive l'eccezione se nessun flag è stato modificato", async () => {
    const { onClose } = show();
    await openAnnuality();
    fireEvent.click(screen.getByRole("button", { name: "Salva modifiche" }));
    await waitFor(() => expect(onClose).toHaveBeenCalledOnce());
    expect(api.patchOrganizationCardYearSettings).not.toHaveBeenCalled();
  });
});
