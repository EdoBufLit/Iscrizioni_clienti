import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, Outlet, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, expect, it, vi } from "vitest";

import { ToastProvider } from "../../components/ui/ToastProvider";
import * as api from "../../lib/api";
import SuperAdminAffiliations from "./SuperAdminAffiliations";

vi.mock("../../lib/api", async (original) => ({
  ...await original<typeof import("../../lib/api")>(),
  activateSuperAdminAffiliation: vi.fn(),
  fetchSuperAdminAffiliationDetail: vi.fn(),
  fetchSuperAdminAffiliations: vi.fn(),
  stepUpSuperAdmin: vi.fn(),
  verifySuperAdminAffiliationPayment: vi.fn(),
}));

const makeApplication = (overrides: Partial<api.SuperAdminAffiliationDetail> = {}): api.SuperAdminAffiliationDetail => {
  return {
    id: 43,
    organization_name: "Associazione di prova",
    organization_legal_name: null,
    organization_slug_candidate: null,
    tax_code: null,
    vat_number: null,
    address_line1: null,
    address_line2: null,
    city: null,
    province: null,
    postal_code: null,
    country: null,
    applicant_full_name: null,
    applicant_email: null,
    applicant_phone: null,
    notes: null,
    status: "approved",
    docs_status: "ok",
    payment_method: "bank_transfer",
    payment_status: "verified",
    payment_amount_cents: 30000,
    payment_config: {
      stripe_enabled: false,
      fee_amount: 300,
      fee_amount_cents: 30000,
      fee_currency: "EUR",
      payment_enabled: true,
      bank_iban: "",
      bank_causale_prefix: "AFFILIAZIONE ASSONAM",
      cash_location: "",
      reference_code: "AFF-000043",
    },
    manual_preferred_date: null,
    manual_preferred_time: null,
    manual_contact: null,
    submitted_at: null,
    reviewed_at: null,
    review_notes: null,
    approved_at: null,
    rejected_at: null,
    approved_org_id: 1,
    activation_pending: true,
    can_approve: false,
    created_at: null,
    updated_at: null,
    required_document_types: [],
    public_token: null,
    resume_url: null,
    latest_video_job: null,
    welcome_video_url: null,
    welcome_video_ready: false,
    welcome_video_error: null,
    referral: null,
    people: [],
    documents: [],
    events: [],
    video_jobs: [],
    ...overrides,
  };
};

const mockAffiliationList = (items: api.SuperAdminAffiliationListItem[]) => {
  vi.mocked(api.fetchSuperAdminAffiliations).mockImplementation(async () => ({
    items,
    page: 1,
    page_size: 20,
    total: items.length,
    total_pages: 1,
    summary: { total: 1, in_review: 0, approved: 1, rejected: 0, payment_pending: 0 },
  }));
};

const renderAffiliations = (entry = "/") => render(
  <MemoryRouter initialEntries={[entry]}>
    <ToastProvider>
      <Routes>
        <Route element={<Outlet context={{ profile: { id: 1 } }} />}>
          <Route index element={<SuperAdminAffiliations />} />
        </Route>
      </Routes>
    </ToastProvider>
  </MemoryRouter>,
);

const mockViewport = (compact: boolean) => {
  vi.stubGlobal("matchMedia", vi.fn().mockImplementation((query: string) => ({
    matches: compact && query === "(max-width: 1179px)",
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
  })));
};

beforeEach(() => { vi.resetAllMocks(); mockViewport(false); });
afterEach(() => vi.unstubAllGlobals());

it("can reopen a confirmed transfer and requires an explicit activation after reconfirming", async () => {
  const application = makeApplication();
  mockAffiliationList([application]);
  vi.mocked(api.fetchSuperAdminAffiliationDetail).mockImplementation(async () => ({ ...application }));
  vi.mocked(api.stepUpSuperAdmin).mockResolvedValue();
  vi.mocked(api.verifySuperAdminAffiliationPayment)
    .mockRejectedValueOnce(new Error("Recent MFA verification required"))
    .mockImplementation(async (_id, { verified }) => {
      application.payment_status = verified ? "verified" : "payment_under_review";
      return { ok: true, payment_status: application.payment_status, can_approve: false, activation_pending: true };
    });
  vi.mocked(api.activateSuperAdminAffiliation).mockImplementation(async () => {
    application.activation_pending = false;
    return { ok: true, activation_pending: false };
  });

  renderAffiliations();

  fireEvent.click(await screen.findByRole("button", { name: "Rimetti il pagamento in sospeso" }));
  const reopenDialog = screen.getByRole("dialog", { name: "Rimetti il pagamento in sospeso" });
  expect(api.verifySuperAdminAffiliationPayment).not.toHaveBeenCalled();
  fireEvent.click(within(reopenDialog).getByRole("button", { name: "Rimetti in sospeso" }));
  const verificationDialog = await screen.findByRole("dialog", { name: "Verifica di sicurezza" });
  fireEvent.change(within(verificationDialog).getByLabelText("Codice MFA o di recupero"), { target: { value: "123456" } });
  fireEvent.click(within(verificationDialog).getByRole("button", { name: "Verifica codice" }));
  await waitFor(() => expect(api.stepUpSuperAdmin).toHaveBeenCalledExactlyOnceWith("123456"));
  await waitFor(() => expect(api.verifySuperAdminAffiliationPayment).toHaveBeenCalledTimes(2));
  expect(api.verifySuperAdminAffiliationPayment).toHaveBeenLastCalledWith(43, { verified: false });
  await waitFor(() => expect(verificationDialog).not.toBeInTheDocument(), { timeout: 2500 });
  expect(screen.queryByRole("button", { name: "Abilita accesso" })).not.toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: "Conferma pagamento" }));
  const confirmDialog = screen.getByRole("dialog", { name: "Conferma l’incasso" });
  fireEvent.click(within(confirmDialog).getByRole("button", { name: "Conferma incasso" }));
  await waitFor(() => expect(confirmDialog).not.toBeInTheDocument(), { timeout: 2500 });
  expect(api.activateSuperAdminAffiliation).not.toHaveBeenCalled();

  fireEvent.click(screen.getByRole("button", { name: "Abilita accesso" }));
  const activationDialog = screen.getByRole("dialog", { name: "Abilita accesso" });
  fireEvent.click(within(activationDialog).getByRole("button", { name: "Abilita accesso" }));
  await waitFor(() => expect(api.activateSuperAdminAffiliation).toHaveBeenCalledExactlyOnceWith(43));
});

it("opens the linked approved practice and offers confirmation in its payment panel", async () => {
  const application = makeApplication({ payment_status: "payment_under_review", payment_amount_cents: 9000 });
  const draft = makeApplication({ id: 42, status: "draft", activation_pending: false });
  mockAffiliationList([draft]);
  vi.mocked(api.fetchSuperAdminAffiliationDetail).mockImplementation(async (id) => (
    id === application.id ? { ...application } : { ...draft }
  ));
  vi.mocked(api.verifySuperAdminAffiliationPayment).mockImplementation(async () => {
    application.payment_status = "verified";
    return { ok: true, payment_status: "verified", can_approve: false, activation_pending: true };
  });

  renderAffiliations("/?applicationId=43");

  const payment = await screen.findByRole("region", { name: "Pagamento" });
  expect(api.fetchSuperAdminAffiliationDetail).toHaveBeenCalledWith(43);
  expect(api.fetchSuperAdminAffiliationDetail).not.toHaveBeenCalledWith(42);
  expect(within(payment).getByText(/Bonifico · 90,00/)).toBeInTheDocument();
  expect(within(payment).queryByRole("button", { name: "Abilita accesso" })).not.toBeInTheDocument();
  fireEvent.click(within(payment).getByRole("button", { name: "Conferma pagamento" }));
  const dialog = screen.getByRole("dialog", { name: "Conferma l’incasso" });
  fireEvent.click(within(dialog).getByRole("button", { name: "Conferma incasso" }));
  await waitFor(() => expect(api.verifySuperAdminAffiliationPayment).toHaveBeenCalledExactlyOnceWith(43, { verified: true }));

  const updatedPayment = await screen.findByRole("region", { name: "Pagamento" });
  expect(await within(updatedPayment).findByRole("button", { name: "Abilita accesso" })).toBeVisible();
  expect(api.activateSuperAdminAffiliation).not.toHaveBeenCalled();
});

it("apre richiesta e documento dall’app senza navigazione esterna e mantiene la sessione", async () => {
  mockViewport(true);
  const document = {
    id: 8, doc_type: "statuto", filename: "statuto.pdf", mime_type: "application/pdf", size_bytes: 4096,
    status: "approved", review_notes: null, rejection_note: null, uploaded_at: null, reviewed_at: null,
    download_url: "/api/super-admin/affiliations/43/documents/8",
  };
  const application = makeApplication({ documents: [document] });
  mockAffiliationList([application]);
  vi.mocked(api.fetchSuperAdminAffiliationDetail).mockResolvedValue(application);
  const fetchDocument = vi.fn().mockResolvedValueOnce(new Response('{"detail":"Not authorized"}', { status: 401 }))
    .mockResolvedValueOnce(new Response("proof", { headers: { "Content-Type": "text/plain" } }));
  vi.stubGlobal("fetch", fetchDocument);
  renderAffiliations();

  const open = await screen.findByRole("button", { name: "Apri pratica Associazione di prova" });
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  expect(api.fetchSuperAdminAffiliationDetail).not.toHaveBeenCalled();
  open.focus();
  fireEvent.click(open);
  const request = await screen.findByRole("dialog", { name: "Associazione di prova" });
  const view = within(request).getByRole("button", { name: "Vedi Statuto firmato" });
  fireEvent.click(view);
  const viewer = await screen.findByRole("dialog", { name: "Statuto firmato" });
  expect(screen.getAllByRole("dialog")).toHaveLength(1);
  expect(await within(viewer).findByRole("alert")).toHaveTextContent("Sessione scaduta");
  expect(fetchDocument).toHaveBeenLastCalledWith(document.download_url, expect.objectContaining({ credentials: "same-origin", cache: "no-store" }));
  fireEvent.click(within(viewer).getByRole("button", { name: "Riprova" }));
  expect(await within(viewer).findByRole("button", { name: "Scarica file" })).toBeVisible();
  fireEvent.keyDown(window, { key: "Escape" });
  const restored = await screen.findByRole("dialog", { name: "Associazione di prova" });
  await waitFor(() => expect(within(restored).getByRole("button", { name: "Vedi Statuto firmato" })).toHaveFocus());
  fireEvent.keyDown(window, { key: "Escape" });
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  await waitFor(() => expect(open).toHaveFocus());
});
