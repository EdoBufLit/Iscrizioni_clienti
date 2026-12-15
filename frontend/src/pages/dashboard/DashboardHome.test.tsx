import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Outlet, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../../lib/api";
import type { DashboardContext } from "./DashboardLayout";
import DashboardHome from "./DashboardHome";

vi.mock("../../lib/api", async original => ({ ...await original<typeof import("../../lib/api")>(), fetchMemberMembership: vi.fn(), fetchMemberNotifications: vi.fn(), markMemberNotificationRead: vi.fn(), requestMemberRenewal: vi.fn(), createMemberRenewalCheckout: vi.fn() }));
vi.mock("./TemporaryMembershipPanel", () => ({ default: () => <section aria-label="Richiesta temporanea">Temporanea disponibile</section> }));
vi.mock("../../components/cards/MemberCardPreview", () => ({ isMemberCardPreviewData: () => true, MemberCardPreview: ({ flipped }: { flipped: boolean }) => <div data-testid="digital-card">{flipped ? "QR tessera" : "Fronte tessera"}</div> }));
const member: api.MemberProfile = { id: 1, first_name: "Anna", last_name: "Collaudo", email: "anna@example.test", phone: null, fiscal_code: null, status: "active", card_no: 123, card_status: "attiva", card_year: 2026, membership_type: "annual", joined_at: "2026-07-01", valid_until: "2027-01-01T00:00:00Z", card_verification_url: "https://assonam.it/v/fixture", organization: { id: 2, name: "Club Collaudo", slug: "club" } };
function mount(user = member, reloadProfile = vi.fn(), offline = false) { const context: DashboardContext = { user, loading: false, profileError: null, reloadProfile, offline }; return render(<MemoryRouter><Routes><Route element={<Outlet context={context} />}><Route path="*" element={<DashboardHome />} /></Route></Routes></MemoryRouter>); }
const term2027: api.AnnualMembershipTerm = { id: 9, membership_year: 2027, starts_on: "2027-01-01", valid_through: "2028-01-01", status: "due", fee_amount: 30, currency: "EUR", card_no: null, card_year: null, issued_at: null, payment: null };
afterEach(() => vi.useRealTimers());
beforeEach(() => {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date("2026-12-31T23:00:00Z"));
  vi.resetAllMocks();
  vi.mocked(api.fetchMemberMembership).mockResolvedValue({ current: null, renewal: null, can_renew: false } as api.MemberMembershipResponse);
  vi.mocked(api.fetchMemberNotifications).mockResolvedValue({ items: [], unread_count: 0 });
});

describe("Riepilogo socio", () => {
  it("mantiene QR e tessera offline senza richieste ausiliarie o azioni che richiedono rete", async () => {
    vi.mocked(api.fetchMemberMembership).mockRejectedValue(new TypeError("Failed to fetch"));
    vi.mocked(api.fetchMemberNotifications).mockRejectedValue(new TypeError("Failed to fetch"));
    mount({ ...member, apple_wallet_available: true }, vi.fn(), true);
    fireEvent.click(screen.getByRole("button", { name: "Mostra QR" }));
    expect(screen.getByText("QR tessera")).toBeVisible();
    expect(screen.queryByRole("button", { name: "Aggiungi a Google Wallet" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Aggiungi a Apple Wallet" })).not.toBeInTheDocument();
    await waitFor(() => expect(screen.queryByRole("alert")).not.toBeInTheDocument());
    expect(api.fetchMemberMembership).not.toHaveBeenCalled();
    expect(api.fetchMemberNotifications).not.toHaveBeenCalled();
  });
  it("conserva gli errori effettivi e il Wallet quando il profilo è online", async () => {
    vi.mocked(api.fetchMemberMembership).mockRejectedValue(new Error("Servizio rinnovi non disponibile"));
    mount();
    expect(await screen.findByRole("alert")).toHaveTextContent("Servizio rinnovi non disponibile");
    expect(screen.getByRole("button", { name: "Aggiungi a Google Wallet" })).toBeVisible();
    expect(api.fetchMemberMembership).toHaveBeenCalledOnce();
  });
  it("affianca Apple Wallet a Google Wallet quando il profilo lo autorizza", async () => {
    mount({ ...member, apple_wallet_available: true });
    await waitFor(() => expect(api.fetchMemberMembership).toHaveBeenCalledOnce());
    expect(screen.getByRole("link", { name: "Aggiungi a Apple Wallet" }))
      .toHaveAttribute("href", "/api/me/wallet/apple/pass");
    expect(screen.getByRole("img", { name: "Aggiungi a Apple Wallet" }))
      .toHaveAttribute("src", "/apple-wallet-badge-it.svg");
    expect(screen.getByRole("button", { name: "Aggiungi a Google Wallet" })).toBeVisible();
  });
  it("presenta per prima la tessera e nasconde temporanea e riepiloghi ripetuti se valida", async () => {
    mount(); await waitFor(() => expect(api.fetchMemberMembership).toHaveBeenCalled());
    expect(document.querySelector('[data-tour="member-dashboard-home"] section')?.getAttribute("aria-labelledby")).toBe("member-digital-card-title");
    expect(screen.getByTestId("digital-card")).toBeVisible();
    expect(screen.queryByLabelText("Richiesta temporanea")).not.toBeInTheDocument();
    expect(screen.queryByText("Stato iscrizione")).not.toBeInTheDocument();
    expect(screen.queryByText("Annualità associativa")).not.toBeInTheDocument();
    expect(screen.getByText("Scadenza 01/01/2027")).toBeVisible();
  });
  it("permette di mostrare subito il QR senza navigare altrove", () => {
    mount(); fireEvent.click(screen.getByRole("button", { name: "Mostra QR" }));
    expect(screen.getByText("QR tessera")).toBeVisible();
    expect(screen.getByRole("button", { name: "Mostra fronte" })).toHaveAttribute("aria-pressed", "true");
  });
  it("conserva il percorso temporanea quando la tessera è scaduta", () => {
    mount({ ...member, status: "expired", card_status: "scaduta" });
    expect(screen.getByLabelText("Richiesta temporanea")).toBeVisible();
    expect(screen.queryByRole("button", { name: "Aggiungi a Google Wallet" })).not.toBeInTheDocument();
  });
  it("rinnovo e notifiche restano successivi alla tessera", async () => {
    vi.mocked(api.fetchMemberMembership).mockResolvedValue({ current: { valid_through: "2027-01-01" }, renewal: null, can_renew: true } as api.MemberMembershipResponse);
    vi.mocked(api.fetchMemberNotifications).mockResolvedValue({ unread_count: 1, items: [{ id: 3, type: "document_rejected", title: "Documento da correggere", body: "Foto sfocata", href: "/dashboard/documenti?document_id=4", is_read: false, created_at: "2026-10-29" }] });
    mount(); await screen.findByRole("heading", { name: "Rinnova la tessera" });
    const card = screen.getByTestId("digital-card");
    expect(card.compareDocumentPosition(screen.getByRole("heading", { name: "Rinnova la tessera" })) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(card.compareDocumentPosition(screen.getByRole("heading", { name: "Comunicazioni" })) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(screen.getByRole("link", { name: "Correggi e reinvia documento" })).toHaveAttribute("href", "/dashboard/documenti?document_id=4");
  });
  it("workflow active non nasconde la temporanea quando l'API segnala card non_attiva", () => {
    mount({ ...member, status: "active", card_status: "non_attiva", valid_until: "2020-01-01", card: { number: 123, status: "non_attiva", year: 2026, verification_url: "https://assonam.it/v/fixture" } });
    expect(screen.getByLabelText("Richiesta temporanea")).toBeVisible();
    expect(screen.getByText("Da rinnovare")).toBeVisible();
    expect(screen.queryByRole("button", { name: "Aggiungi a Google Wallet" })).not.toBeInTheDocument();
  });
  it("mostra l'annualità proposta dal server e aggiorna il profilo dopo il rinnovo immediato", async () => {
    vi.mocked(api.fetchMemberMembership).mockResolvedValueOnce({ current: { ...term2027, membership_year: 2025 }, renewal: null, can_renew: true, renewal_year: 2027, renewal_checkout_available: false, renewal_opens_on: null, is_account_only: true });
    vi.mocked(api.fetchMemberMembership).mockResolvedValue({ current: { ...term2027, status: "active", card_no: 456, card_year: 2027 }, renewal: null, can_renew: false, renewal_year: 2028, renewal_checkout_available: false, renewal_opens_on: null, is_account_only: false });
    vi.mocked(api.requestMemberRenewal).mockResolvedValue({ ok: true, action: "renewed", checkout_required: false, term: { ...term2027, status: "active", card_no: 456, card_year: 2027 } });
    const refresh = vi.fn().mockResolvedValue(undefined);
    mount({ ...member, status: "expired", card_year: 2025 }, refresh);
    fireEvent.click(await screen.findByRole("button", { name: "Rinnova tessera 2027" }));
    expect(await screen.findByText("Rinnovo registrato: la nuova tessera è stata predisposta.")).toBeVisible();
    await waitFor(() => expect(refresh).toHaveBeenCalledOnce());
    expect(api.requestMemberRenewal).toHaveBeenCalledOnce();
    await waitFor(() => expect(screen.queryByRole("button", { name: "Rinnova tessera 2027" })).not.toBeInTheDocument());
  });
  it("condivide il feed notifiche da 20 elementi e mostra solo le prime 5 in Riepilogo", async () => {
    const items = Array.from({ length: 20 }, (_, index) => ({
      id: index + 1,
      type: "info",
      title: `Notifica ${index + 1}`,
      body: "Dettaglio",
      href: "/dashboard",
      is_read: false,
      created_at: "2026-10-29",
    }));
    vi.mocked(api.fetchMemberNotifications).mockResolvedValue({ items, unread_count: 20 });
    mount();
    expect(api.fetchMemberNotifications).toHaveBeenCalledWith({ limit: 20 });
    expect(await screen.findByText("Notifica 1")).toBeVisible();
    expect(screen.getByText("Notifica 5")).toBeVisible();
    expect(screen.queryByText("Notifica 6")).not.toBeInTheDocument();
  });
  it("mantiene visibile la richiesta offline senza proporre invii ripetuti", async () => {
    vi.mocked(api.fetchMemberMembership).mockResolvedValue({ current: null, renewal: { ...term2027, status: "payment_pending" }, can_renew: true, renewal_year: 2027, renewal_checkout_available: false, renewal_opens_on: null, is_account_only: true });
    mount({ ...member, status: "expired" });
    expect(await screen.findByText("Richiesta ricevuta. Concorda il pagamento della quota con l'associazione.")).toBeVisible();
    expect(screen.queryByRole("button", { name: /Rinnova tessera|Completa rinnovo/ })).not.toBeInTheDocument();
    expect(api.requestMemberRenewal).not.toHaveBeenCalled();
  });
  it("conserva il successo se il rinnovo è salvato ma il profilo non si aggiorna", async () => {
    vi.mocked(api.fetchMemberMembership).mockResolvedValueOnce({ current: null, renewal: null, can_renew: true, renewal_year: 2027, renewal_checkout_available: false, renewal_opens_on: null, is_account_only: true });
    vi.mocked(api.requestMemberRenewal).mockResolvedValue({ ok: true, action: "renewed", checkout_required: false, term: { ...term2027, status: "active", card_no: 456, card_year: 2027 } });
    mount({ ...member, status: "expired" }, vi.fn().mockRejectedValue(new Error("Profilo non disponibile")));
    fireEvent.click(await screen.findByRole("button", { name: "Rinnova tessera 2027" }));
    expect(await screen.findByText("Rinnovo registrato: la nuova tessera è stata predisposta.")).toBeVisible();
    expect(await screen.findByRole("alert")).toHaveTextContent("Rinnovo registrato. Non è stato possibile aggiornare tutti i dati: ricarica la pagina per vedere la tessera aggiornata.");
    expect(api.requestMemberRenewal).toHaveBeenCalledOnce();
  });
  it("permette di riprendere il pagamento online di un rinnovo già richiesto", async () => {
    vi.mocked(api.fetchMemberMembership).mockResolvedValue({ current: null, renewal: { ...term2027, status: "payment_pending" }, can_renew: true, renewal_year: 2027, renewal_checkout_available: true, renewal_opens_on: null, is_account_only: true });
    vi.mocked(api.requestMemberRenewal).mockResolvedValue({ ok: true, action: "online_payment", checkout_required: true, term: { ...term2027, status: "payment_pending" } });
    vi.mocked(api.createMemberRenewalCheckout).mockRejectedValue(new Error("Pagamento temporaneamente non disponibile"));
    mount({ ...member, status: "expired" });
    fireEvent.click(await screen.findByRole("button", { name: "Completa rinnovo 2027" }));
    expect(await screen.findByText("Pagamento temporaneamente non disponibile")).toBeVisible();
    expect(api.createMemberRenewalCheckout).toHaveBeenCalledExactlyOnceWith(9);
    expect(screen.getByRole("button", { name: "Completa rinnovo 2027" })).toBeEnabled();
  });
  it("prima del lancio non consente nuovi rinnovi e conserva leggibili le pratiche già aperte", async () => {
    vi.setSystemTime(new Date("2026-12-31T22:59:59Z"));
    vi.mocked(api.fetchMemberMembership).mockResolvedValue({ current: null, renewal: { ...term2027, status: "payment_pending" }, can_renew: true, renewal_year: 2027, renewal_checkout_available: true, renewal_opens_on: "2027-01-01", is_account_only: true });
    mount({ ...member, status: "expired" });
    await screen.findByRole("heading", { name: "Stato del rinnovo" });
    expect(screen.queryByRole("button", { name: /Rinnova tessera|Completa rinnovo/ })).not.toBeInTheDocument();
    expect(api.requestMemberRenewal).not.toHaveBeenCalled();
    expect(api.createMemberRenewalCheckout).not.toHaveBeenCalled();
  });
  it("comunica l'apertura ai soci scaduti senza proporre l'avvio anticipato", async () => {
    vi.setSystemTime(new Date("2026-11-05T12:00:00Z"));
    vi.mocked(api.fetchMemberMembership).mockResolvedValue({ current: null, renewal: null, can_renew: false, renewal_year: 2027, renewal_opens_on: "2027-01-01", is_account_only: true });
    mount({ ...member, status: "expired" });
    expect(await screen.findByText("I rinnovi saranno disponibili dal 1 gennaio 2027.")).toBeVisible();
    expect(screen.queryByRole("button", { name: /Rinnova tessera|Completa rinnovo/ })).not.toBeInTheDocument();
  });

});
