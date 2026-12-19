import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { Link, MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { ManualPaymentResult, OrgAdminMemberDetail as MemberDetail } from "../../lib/api";

import { ToastProvider } from "../../components/ui/ToastProvider";
import OrgAdminMemberDetail from "./OrgAdminMemberDetail";

const apiMocks = vi.hoisted(() => ({
  fetchMember: vi.fn(),
  fetchMembershipSettings: vi.fn(),
  createManualPayment: vi.fn(),
  fetchAccounting: vi.fn(),
  updateProfile: vi.fn(),
  sendOnboarding: vi.fn(),
  resendCorrection: vi.fn(),
  correctType: vi.fn(),
  fetchAttendance: vi.fn(),
}));

vi.mock("../../lib/api", async original => ({
  apiFetch: (await original<typeof import("../../lib/api")>()).apiFetch,
  AuthError: class AuthError extends Error {},
  createManualPayment: (...args: unknown[]) => apiMocks.createManualPayment(...args),
  fetchOrgAdminMemberDetail: (...args: unknown[]) => apiMocks.fetchMember(...args),
  fetchOrgAdminMemberAttendance: (id: number, signal?: AbortSignal) => apiMocks.fetchAttendance(id, signal),
  fetchOrgAdminMembershipSettings: (...args: unknown[]) =>
    apiMocks.fetchMembershipSettings(...args),
  sendOrgAdminMemberCardEmail: vi.fn(),
  sendOrgAdminMemberOnboarding: (...args: unknown[]) => apiMocks.sendOnboarding(...args),
  resendOrgAdminDocumentCorrection: (...args: unknown[]) => apiMocks.resendCorrection(...args),
  updateOrgAdminMemberProfile: (...args: unknown[]) => apiMocks.updateProfile(...args),
  correctOrgAdminMemberMembershipType: (...args: unknown[]) => apiMocks.correctType(...args),
}));

vi.mock("../../lib/accounting", () => ({
  fetchMemberAccounting: (...args: unknown[]) => apiMocks.fetchAccounting(...args),
}));
vi.mock("./components/TemporaryPurchasesPanel", () => ({ default: () => null }));

vi.mock("./OrgAdminLayout", () => ({
  useOrgAdmin: () => ({
    admin: {
      organization: {
        name: "Club Futura",
        slug: "club-futura",
      },
    },
    loading: false,
  }),
}));

function renderDetail(path = "/org-admin/soci/42", allowMemberSwitch = false) {
  return render(
    <ToastProvider>
      <MemoryRouter initialEntries={[path]}>
        {allowMemberSwitch && <Link to="/org-admin/soci/43?tab=documents">Apri altro socio</Link>}
        <Routes>
          <Route path="/org-admin/soci/:id" element={<OrgAdminMemberDetail />} />
          <Route path="/org-admin/soci" element={<p>Elenco soci</p>} />
        </Routes>
      </MemoryRouter>
    </ToastProvider>,
  );
}

function makeMember(overrides: Partial<MemberDetail> = {}): MemberDetail {
  return {
    id: 42, first_name: "tizia", last_name: "caia", email: "tizia@example.com", phone: "+39 333 1234567",
    fiscal_code: null, status: "ACTIVE", workflow_status: "active", is_active: true,
    card_no: 1234, card_number: 1234, card_year: 2026, joined_at: "2026-07-25T10:00:00Z",
    document_status: "pending", payment_required: true, payment_status: "pending",
    documents: [{ id: 77, type: "identity", filename: "documento.pdf", mime_type: "application/pdf", size_bytes: 512, uploaded_at: "2026-07-25T10:00:00Z", status: "pending" }],
    payments: [], membership_payments: [], activities: [], ...overrides,
  };
}

function paymentResult(): ManualPaymentResult {
  return { ok: true, payment: { id: 900, amount_cents: 3000, amount: 30, method: "contanti", paid_at: "2026-10-28" }, member_status: "ACTIVE", card_assigned: false, membership_payment: { id: 901, status: "manual_completed", source: "manual", amount: 30, currency: "EUR", confirmed_at: "2026-10-28T10:00:00Z" } };
}

describe("OrgAdminMemberDetail", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    apiMocks.createManualPayment.mockResolvedValue(paymentResult());
    apiMocks.fetchAccounting.mockResolvedValue({
      balance: { expected_cents: 3000, paid_cents: 0, outstanding_cents: 3000, currency: "EUR" }, receipts: [], events: [],
    });
    apiMocks.fetchMembershipSettings.mockResolvedValue({
      custom_membership_types_enabled: false,
      membership_fee_amount: null,
      temporary_membership_fee_amount: null,
      membership_fee_currency: "EUR",
      temporary_membership_duration_value: 1,
      temporary_membership_duration_unit: "days",
      cash_only_signup_payment: false,
      online_payment_required: false,
      card_style: {},
    });
    apiMocks.fetchMember.mockResolvedValue(makeMember());
    apiMocks.fetchAttendance.mockReset().mockResolvedValue({ enabled: false, total: 0, months: [] });
  });
  afterEach(() => { vi.useRealTimers(); vi.restoreAllMocks(); vi.unstubAllGlobals(); });

  it("espone le presenze nella scheda Profilo raggiunta toccando il socio su mobile", async () => {
    apiMocks.fetchAttendance.mockResolvedValue({
      enabled: true, total: 8, months: [{ month: "2026-11", total: 8 }],
    });
    renderDetail();
    const summary = await screen.findByRole("region", { name: "Presenze" });
    expect(within(summary).getByRole("combobox", { name: "Mese delle presenze" })).toHaveValue("2026-11");
    expect(within(summary).getByText("totali")).toBeVisible();
    expect(apiMocks.fetchAttendance).toHaveBeenCalledWith(42, expect.any(AbortSignal));
  });

  it("preserva anno2027 e scadenza01/01/2028 nell'anteprima del socio emesso in anticipo", async () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-11-15T12:00:00Z"));
    apiMocks.fetchMember.mockResolvedValue(makeMember({ card_year: 2027, membership_type: "annual", membership_type_label: "Annuale", valid_until: "2028-01-01T22:59:59" }));
    const { container } = renderDetail();
    await screen.findByRole("heading", { name: /Tizia Caia/ });
    expect(container.querySelector(".member-card-face-front")).toHaveTextContent("2027");
    expect(container.querySelector(".member-card-face-front")).toHaveTextContent("01/01/2028");
    expect(container.querySelector(".member-card-face-front")).not.toHaveTextContent("2026");
    fireEvent.click(screen.getByRole("button", { name: "Mostra il retro e il codice QR della tessera" }));
    expect(container.querySelector(".member-card-face-back")).toHaveTextContent("2027");
    expect(container.querySelector(".member-card-face-back")).toHaveTextContent("01/01/2028");
  });

  it("mostra Connessioni dal design assegnato alla tessera del socio", async () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-12-31T23:00:00Z"));
    apiMocks.fetchMember.mockResolvedValue(makeMember({
      card_year: 2027,
      card_design_variant: "connessioni-2027",
      card_verification_url: "/api/cards/verify/signed-token",
    }));
    const { container } = renderDetail();
    await screen.findByRole("heading", { name: /Tizia Caia/ });
    const front = container.querySelector('[data-card-design-variant="connessioni-2027"]');
    expect(front).toHaveTextContent("tizia caia");
    expect(front).toHaveTextContent("Club Futura");
    fireEvent.click(screen.getByRole("button", { name: "Mostra il retro e il codice QR della tessera" }));
    expect(container.querySelector(".member-card-face-back img"))
      .toHaveAttribute("src", "/api/cards/signed-token/qr.png");
  });

  it("corregge una temporanea scaduta dal dettaglio anche quando i tipi personalizzati sono disattivati", async () => {
    apiMocks.fetchMember.mockResolvedValue(makeMember({ membership_type: "temporary", can_correct_membership_type: true, status: "EXPIRED", is_active: false }));
    apiMocks.correctType.mockResolvedValue(makeMember({ membership_type: "annual", can_correct_membership_type: false }));
    renderDetail();
    fireEvent.click(await screen.findByRole("button", { name: "Correggi tipo tessera" }));
    expect(apiMocks.correctType).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Conferma annuale" }));
    await waitFor(() => expect(apiMocks.correctType).toHaveBeenCalledWith(42));
    await waitFor(() => expect(screen.queryByRole("region", { name: "Correzione tipo tessera" })).not.toBeInTheDocument());
    expect(apiMocks.updateProfile).not.toHaveBeenCalled();
    expect(apiMocks.createManualPayment).not.toHaveBeenCalled();
  });

  it("offre il rinnovo annuale dello stesso socio scaduto senza riaprire l'attivazione", async () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2027-01-02T00:30:00+01:00"));
    apiMocks.fetchMember.mockResolvedValue(makeMember({ status: "EXPIRED", workflow_status: "active", is_active: false, membership_type: "annual" }));
    renderDetail();
    const panel = await screen.findByRole("region", { name: "Rinnovo tessera annuale" });
    expect(within(panel).getByRole("link", { name: "Rinnova tessera 2027" })).toHaveAttribute("href", "/org-admin/quote?year=2027&member_id=42");
    expect(screen.queryByRole("button", { name: "Attiva socio" })).not.toBeInTheDocument();
    expect(apiMocks.createManualPayment).not.toHaveBeenCalled();
  });

  it.each([
    { membership_type: "temporary" as const, workflow_status: "active" },
    { membership_type: "annual" as const, workflow_status: "rejected" },
  ])("non propone rinnovi annuali per $membership_type con workflow $workflow_status", async fields => {
    apiMocks.fetchMember.mockResolvedValue(makeMember({ status: "EXPIRED", is_active: false, ...fields }));
    renderDetail();
    await screen.findByRole("heading", { level: 1, name: "Tizia Caia" });
    expect(screen.queryByRole("region", { name: "Rinnovo tessera annuale" })).not.toBeInTheDocument();
  });

  it("lascia approvazione e rigetto disponibili anche per un socio già attivo", async () => {
    renderDetail();
    fireEvent.click(await screen.findByRole("tab", { name: "Documenti e note" }));
    expect(screen.getByRole("button", { name: "Approva" })).toBeEnabled();
    expect(screen.getByRole("button", { name: "Rigetta" })).toBeEnabled();
    expect(screen.getByText("Iscrizione approvata")).toBeInTheDocument();
    expect(screen.queryByRole("textbox")).not.toBeInTheDocument();
  });

  it.each(["approved", "rejected"])("un documento %s mostra l'esito senza azioni di revisione", async status => {
    const member = makeMember();
    apiMocks.fetchMember.mockResolvedValue(makeMember({ documents: member.documents.map(doc => ({ ...doc, status, rejection_note: status === "rejected" ? "Il retro è illeggibile" : null })) }));
    renderDetail("/org-admin/soci/42?tab=documents");
    expect(await screen.findByRole("heading", { name: "Documenti caricati" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Genera documento" })).toHaveAttribute("href", "/org-admin/modulistica?tab=genera&member_id=42");
    expect(screen.getByRole("link", { name: "Documenti generati" })).toHaveAttribute("href", "/org-admin/modulistica?tab=archivio&member_id=42");
    expect(screen.getByRole("link", { name: "Ricevute e incassi" })).toHaveAttribute("href", "/org-admin/incassi?member_id=42");
    expect(screen.queryByRole("button", { name: "Approva" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Rigetta" })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Scarica documento.pdf" })).toBeEnabled();
    if (status === "rejected") {
      expect(screen.getByText(/Il retro è illeggibile/)).toBeVisible();
      expect(screen.getByRole("button", { name: "Reinvia richiesta al socio" })).toBeEnabled();
    }
  });

  it("reinvio email della richiesta non cambia la decisione", async () => {
    const member = makeMember();
    apiMocks.fetchMember.mockResolvedValue(makeMember({ documents: member.documents.map(doc => ({ ...doc, status: "rejected", rejection_note: "Foto sfocata" })) }));
    apiMocks.resendCorrection.mockResolvedValue({ ok: true, email_status: "queued" });
    renderDetail("/org-admin/soci/42?tab=documents");
    fireEvent.click(await screen.findByRole("button", { name: "Reinvia richiesta al socio" }));
    await waitFor(() => expect(apiMocks.resendCorrection).toHaveBeenCalledExactlyOnceWith(77));
    expect(await screen.findByText(/Richiesta di correzione accodata/)).toBeVisible();
    expect(screen.queryByRole("button", { name: "Rigetta" })).not.toBeInTheDocument();
  });

  it("un'approvazione conclusa dopo il cambio socio non sovrascrive il nuovo profilo", async () => {
    const other = makeMember({ id: 43, first_name: "anna", last_name: "verdi", email: "anna@example.com",
      documents: [{ ...makeMember().documents[0], id: 88, filename: "anna-documento.pdf" }] });
    apiMocks.fetchMember.mockImplementation(async (id: number) => id === 43 ? other : makeMember());
    let finishApproval!: (response: Response) => void;
    const request = vi.fn(() => new Promise<Response>(resolve => { finishApproval = resolve; }));
    vi.stubGlobal("fetch", request);
    renderDetail("/org-admin/soci/42?tab=documents", true);
    fireEvent.click(await screen.findByRole("button", { name: "Approva" }));
    expect(request).toHaveBeenCalledExactlyOnceWith("/api/org-admin/documents/77/approve", { method: "POST" });

    fireEvent.click(screen.getByRole("link", { name: "Apri altro socio" }));
    expect(await screen.findByRole("heading", { level: 1, name: "Anna Verdi" })).toBeVisible();
    expect(screen.getByRole("button", { name: "Scarica anna-documento.pdf" })).toBeVisible();
    await act(async () => { finishApproval({ ok: true, json: async () => ({ ok: true }) } as Response); });

    expect(screen.getByRole("heading", { level: 1, name: "Anna Verdi" })).toBeVisible();
    expect(screen.queryByRole("heading", { level: 1, name: "Tizia Caia" })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Scarica anna-documento.pdf" })).toBeVisible();
    expect(screen.queryByRole("button", { name: "Scarica documento.pdf" })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Approva" })).toBeEnabled();
  });

  it("cambiando socio chiude il rigetto precedente e non riutilizza le sue note", async () => {
    const other = makeMember({ id: 43, first_name: "anna", last_name: "verdi",
      documents: [{ ...makeMember().documents[0], id: 88, filename: "anna-documento.pdf" }] });
    apiMocks.fetchMember.mockImplementation(async (id: number) => id === 43 ? other : makeMember());
    const request = vi.fn();
    vi.stubGlobal("fetch", request);
    renderDetail("/org-admin/soci/42?tab=documents", true);
    fireEvent.click(await screen.findByRole("button", { name: "Rigetta" }));
    const oldDialog = screen.getByRole("dialog", { name: "Rigetta documento" });
    fireEvent.change(within(oldDialog).getByLabelText("Motivazione / Note *"), { target: { value: "Note riservate al documento di Tizia" } });

    fireEvent.click(screen.getByRole("link", { name: "Apri altro socio" }));
    expect(await screen.findByRole("heading", { level: 1, name: "Anna Verdi" })).toBeVisible();
    expect(oldDialog).not.toBeInTheDocument();
    expect(screen.queryByRole("dialog", { name: "Rigetta documento" })).not.toBeInTheDocument();
    expect(request).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: "Rigetta" }));
    const newDialog = screen.getByRole("dialog", { name: "Rigetta documento" });
    expect(within(newDialog).getByLabelText("Motivazione / Note *")).toHaveValue("");
    await waitFor(() => expect(within(newDialog).getByRole("button", { name: "Chiudi finestra" })).toHaveFocus());
    expect(request).not.toHaveBeenCalled();
  });

  it("apre il Profilo senza form e formatta il nome soltanto per la visualizzazione", async () => {
    renderDetail();
    expect(await screen.findByRole("heading", { level: 1, name: "Tizia Caia" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Profilo" })).toHaveAttribute("aria-selected", "true");
    expect(screen.queryByRole("textbox")).not.toBeInTheDocument();
    expect(screen.queryByLabelText("Importo (EUR)")).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Chiama" })).toHaveAttribute("href", "tel:+393331234567");
    fireEvent.click(screen.getByRole("button", { name: "Modifica" }));
    expect(screen.getByRole("dialog", { name: "Modifica profilo" })).toBeInTheDocument();
    expect(screen.getByLabelText("Nome")).toHaveValue("tizia");
    expect(screen.getByLabelText("Cognome")).toHaveValue("caia");
    expect(apiMocks.updateProfile).not.toHaveBeenCalled();
  });

  it("consente la navigazione tra schede anche con la tastiera", async () => {
    renderDetail();
    const profile = await screen.findByRole("tab", { name: "Profilo" });
    profile.focus();
    fireEvent.keyDown(profile, { key: "End" });
    expect(screen.getByRole("tab", { name: "Attività" })).toHaveAttribute("aria-selected", "true");
    expect(screen.getByRole("tabpanel", { name: "Attività" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Attività" })).toHaveFocus();
    fireEvent.keyDown(screen.getByRole("tab", { name: "Attività" }), { key: "Home" });
    expect(profile).toHaveAttribute("aria-selected", "true");
  });

  it("mantiene il pannello pagamento aperto dopo errore e lo chiude soltanto dopo salvataggio", async () => {
    let resolvePayment!: (result: ManualPaymentResult) => void;
    apiMocks.createManualPayment.mockRejectedValueOnce(new Error("Servizio temporaneamente non disponibile"))
      .mockImplementationOnce(() => new Promise<ManualPaymentResult>((resolve) => { resolvePayment = resolve; }));
    renderDetail();
    fireEvent.click(await screen.findByRole("tab", { name: "Pagamenti" }));
    fireEvent.click(await screen.findByRole("button", { name: "+ Registra pagamento" }));
    const dialog = screen.getByRole("dialog", { name: "Registra pagamento" });
    fireEvent.change(within(dialog).getByLabelText("Importo (EUR)"), { target: { value: "30" } });
    fireEvent.click(within(dialog).getByRole("button", { name: "Registra pagamento" }));
    expect(await within(dialog).findByRole("alert")).toHaveTextContent("Servizio temporaneamente non disponibile");
    expect(dialog).toBeInTheDocument();
    expect(within(dialog).getByLabelText("Importo (EUR)")).toHaveValue(30);

    fireEvent.click(within(dialog).getByRole("button", { name: "Registra pagamento" }));
    fireEvent.keyDown(window, { key: "Escape" });
    fireEvent.click(dialog);
    expect(dialog).toBeInTheDocument();
    expect(within(dialog).getByRole("button", { name: "Chiudi finestra" })).toBeDisabled();
    await act(async () => resolvePayment(paymentResult()));
    await waitFor(() => expect(screen.queryByRole("dialog", { name: "Registra pagamento" })).not.toBeInTheDocument());
    expect(screen.getByRole("tab", { name: "Pagamenti" })).toHaveAttribute("aria-selected", "true");
    await waitFor(() => expect(screen.getByRole("tab", { name: "Pagamenti" })).toHaveFocus());
    expect(apiMocks.createManualPayment).toHaveBeenCalledTimes(2);
    expect(apiMocks.createManualPayment.mock.calls[1][0]).toBe(42);
  });

  it("non propone una nuova registrazione manuale per una quota già parzialmente riconciliata", async () => {
    apiMocks.fetchMember.mockResolvedValue(makeMember({ payment_status: "manual_partial" }));
    apiMocks.fetchAccounting.mockResolvedValue({ balance: { expected_cents: 3000, paid_cents: 1000, outstanding_cents: 2000, currency: "EUR" }, receipts: [], events: [] });
    renderDetail();
    fireEvent.click(await screen.findByRole("tab", { name: "Pagamenti" }));
    expect(await screen.findByRole("link", { name: "Completa saldo in Incassi" })).toHaveAttribute("href", "/org-admin/incassi?member_id=42&year=2026");
    expect(screen.queryByRole("button", { name: "+ Registra pagamento" })).not.toBeInTheDocument();
  });

  it("distingue il pagamento salvato da un errore successivo di aggiornamento", async () => {
    apiMocks.fetchMember.mockResolvedValueOnce(makeMember()).mockRejectedValueOnce(new Error("Connessione interrotta"));
    renderDetail();
    fireEvent.click(await screen.findByRole("tab", { name: "Pagamenti" }));
    fireEvent.click(await screen.findByRole("button", { name: "+ Registra pagamento" }));
    const dialog = screen.getByRole("dialog", { name: "Registra pagamento" });
    fireEvent.change(within(dialog).getByLabelText("Importo (EUR)"), { target: { value: "30" } });
    fireEvent.click(within(dialog).getByRole("button", { name: "Registra pagamento" }));
    expect(await screen.findByText(/Operazione salvata; non è stato possibile aggiornare i dati/)).toBeInTheDocument();
    expect(screen.queryByRole("dialog", { name: "Registra pagamento" })).not.toBeInTheDocument();
    expect(within(screen.getByRole("tabpanel", { name: "Pagamenti" })).getByText("Pagata")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "+ Registra pagamento" })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Riprova aggiornamento" }));
    await waitFor(() => expect(screen.queryByRole("button", { name: "Riprova aggiornamento" })).not.toBeInTheDocument());
    expect(apiMocks.createManualPayment).toHaveBeenCalledOnce();
  });

  it("apre la stampa PDF mantenendo il riferimento alla finestra e isolando opener", async () => {
    const printWindow = { opener: window, location: { href: "" }, focus: vi.fn(), print: vi.fn(), close: vi.fn() };
    const openWindow = vi.spyOn(window, "open").mockReturnValue(printWindow as unknown as Window);
    const request = vi.fn().mockResolvedValue({ ok: true, blob: async () => new Blob(["%PDF-1.7"], { type: "application/pdf" }) });
    vi.stubGlobal("fetch", request);
    vi.stubGlobal("URL", class extends URL {
      static createObjectURL = vi.fn(() => "blob:synthetic-card");
      static revokeObjectURL = vi.fn();
    });
    renderDetail();
    const printButton = await screen.findByRole("button", { name: "Stampa" });
    vi.useFakeTimers();
    fireEvent.click(printButton);
    expect(openWindow).toHaveBeenCalledExactlyOnceWith("", "_blank");
    expect(printWindow.opener).toBeNull();
    await act(async () => {});
    expect(request).toHaveBeenCalledExactlyOnceWith("/api/org-admin/members/42/card.pdf?disposition=inline", undefined);
    expect(printWindow.location.href).toBe("blob:synthetic-card");
    act(() => vi.advanceTimersByTime(700));
    expect(printWindow.print).toHaveBeenCalledOnce();
    expect(printWindow.close).not.toHaveBeenCalled();
  });

  it("raccoglie la decisione pendente nel pannello e chiede conferma prima di salvarla", async () => {
    apiMocks.fetchMember.mockResolvedValueOnce(makeMember({ status: "PENDING", workflow_status: "pending_docs", is_active: false }));
    const request = vi.fn().mockResolvedValue({ ok: true, json: async () => ({}) });
    vi.stubGlobal("fetch", request);
    renderDetail();
    fireEvent.click(await screen.findByRole("tab", { name: "Documenti e note" }));
    expect(screen.queryByLabelText("Note decisione (opzionale)")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Valuta iscrizione" }));
    const sheet = screen.getByRole("dialog", { name: "Valuta iscrizione" });
    fireEvent.change(within(sheet).getByLabelText("Note decisione (opzionale)"), { target: { value: "Iscrizione verificata" } });
    fireEvent.click(within(sheet).getByRole("button", { name: "Approva Iscrizione" }));
    const confirmation = screen.getByRole("dialog", { name: "Approva iscrizione" });
    expect(request).not.toHaveBeenCalled();
    fireEvent.click(within(confirmation).getByRole("button", { name: "Conferma approvazione" }));
    expect(request).toHaveBeenCalledWith("/api/org-admin/members/42/decision", expect.objectContaining({ method: "POST", body: JSON.stringify({ decision: "approve", notes: "Iscrizione verificata" }) }));
    expect(await screen.findByText("Iscrizione approvata")).toBeInTheDocument();
  });

  it("richiede la conferma esplicita prima dell'eliminazione", async () => {
    const request = vi.fn().mockResolvedValue({ ok: true });
    vi.stubGlobal("fetch", request);
    renderDetail();
    fireEvent.click(await screen.findByRole("button", { name: "Elimina socio" }));
    const dialog = screen.getByRole("dialog", { name: "Elimina socio" });
    const confirm = within(dialog).getByRole("button", { name: "Elimina socio" });
    expect(confirm).toBeDisabled();
    expect(request).not.toHaveBeenCalled();
    fireEvent.click(within(dialog).getByRole("checkbox", { name: "Confermo di voler eliminare questo socio" }));
    fireEvent.click(confirm);
    expect(request).toHaveBeenCalledExactlyOnceWith("/api/org-admin/members/42", { method: "DELETE" });
    expect(await screen.findByText("Elenco soci")).toBeInTheDocument();
  });

  it("permette al socio manuale pendente di ricevere l'invito prima dell'attivazione", async () => {
    apiMocks.fetchMember.mockResolvedValue(makeMember({ status: "PENDING", workflow_status: "pending_docs", is_active: false, is_manual: true, signup_source: "admin", has_access: false, card_no: null, card_number: null }));
    apiMocks.sendOnboarding.mockResolvedValue({ ok: true, email_status: "queued" });
    renderDetail();
    const action = await screen.findByRole("button", { name: "Invia invito al socio" });
    expect(screen.getByRole("button", { name: "Attiva socio" })).toBeEnabled();
    expect(screen.getByRole("button", { name: "Invia accesso" })).toBeDisabled();
    fireEvent.click(action);
    await waitFor(() => expect(apiMocks.sendOnboarding).toHaveBeenCalledExactlyOnceWith(42));
    expect((await screen.findAllByText(/Invito accodato:/)).length).toBeGreaterThan(0);
    expect(screen.queryByText(/Email consegnata/)).not.toBeInTheDocument();
  });

  it("mostra l'esito reale dell'approvazione quando manca la quota e consente di completarla", async () => {
    const pending = makeMember({ status: "PENDING", workflow_status: "pending_docs", is_active: false, is_manual: true, signup_source: "admin", has_access: false });
    apiMocks.fetchMember.mockResolvedValueOnce(pending).mockResolvedValue({ ...pending, workflow_status: "pending_cards", decision_at: "2026-10-29T10:00:00Z" });
    const request = vi.fn().mockResolvedValue({ ok: true, json: async () => ({ ok: true, status: "pending_cards", activation_status: "payment_pending" }) });
    vi.stubGlobal("fetch", request);
    renderDetail();
    fireEvent.click(await screen.findByRole("button", { name: "Attiva socio" }));
    const confirmation = screen.getByRole("dialog", { name: "Approva iscrizione" });
    expect(request).not.toHaveBeenCalled();
    fireEvent.click(within(confirmation).getByRole("button", { name: "Conferma approvazione" }));
    expect(await screen.findByText(/Registra la quota nella scheda Pagamenti/)).toBeInTheDocument();
    expect(await screen.findByRole("button", { name: "Completa attivazione" })).toBeEnabled();
    expect(screen.queryByText("Socio attivato. La tessera è disponibile.")).not.toBeInTheDocument();
  });

  it("rende recuperabile un'approvazione ferma per mancanza tessere", async () => {
    apiMocks.fetchMember.mockResolvedValue(makeMember({ status: "PENDING", workflow_status: "pending_cards", decision_at: "2026-10-29T10:00:00Z", is_active: false, is_manual: true, has_access: false }));
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, json: async () => ({ status: "pending_cards", activation_status: "card_stock_exhausted" }) }));
    renderDetail();
    fireEvent.click(await screen.findByRole("button", { name: "Completa attivazione" }));
    fireEvent.click(within(screen.getByRole("dialog", { name: "Approva iscrizione" })).getByRole("button", { name: "Conferma approvazione" }));
    expect(await screen.findByText(/Servono tessere disponibili/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Completa attivazione" })).toBeEnabled();
  });
});
