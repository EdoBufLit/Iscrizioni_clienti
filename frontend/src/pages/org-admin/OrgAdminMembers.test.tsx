import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { Link, MemoryRouter, Route, Routes, useNavigate } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type { OrgAdminMember, OrgAdminMembersResponse } from "../../lib/api";
import OrgAdminMembers from "./OrgAdminMembers";
import OrgAdminDashboard from "./OrgAdminDashboard";
import { membersCacheKey } from "../../lib/dashboardCacheKeys";
import { invalidateSwrCache, withSwrCache } from "../../lib/swrCache";

const mocks = vi.hoisted(() => ({
  fetchMembers: vi.fn(),
  fetchMetrics: vi.fn(),
  fetchSettings: vi.fn(),
  fetchReferrals: vi.fn(),
  showToast: vi.fn(),
  admin: { organization: { name: "Club Futura", slug: "club-futura" } },
}));

vi.mock("../../lib/api", () => ({
  AuthError: class AuthError extends Error {},
  fetchOrgAdminMembers: (...args: unknown[]) => mocks.fetchMembers(...args),
  fetchOrgAdminMetrics: () => mocks.fetchMetrics(),
  fetchOrgAdminMembershipSettings: () => mocks.fetchSettings(),
  fetchOrgAdminReferralSummary: () => mocks.fetchReferrals(),
}));

vi.mock("./OrgAdminLayout", () => ({
  useOrgAdmin: () => ({ admin: mocks.admin, loading: false }),
}));

vi.mock("../../components/ui/ToastProvider", () => ({ useToast: () => ({ showToast: mocks.showToast }) }));

vi.mock("./components/CreateMemberModal", () => ({ default: () => null }));
vi.mock("./components/MemberImportModal", () => ({ default: () => null }));

function member(id: number, name: string, match: "exact" | "similar"): OrgAdminMember {
  return {
    id,
    name,
    email: `${name.toLowerCase().replace(/ /g, ".")}@example.com`,
    search_match: match,
    status: "ACTIVE",
    is_active: true,
    deleted_at: null,
    card_no: id,
    card_number: id,
    joined_at: "2026-09-01T10:00:00Z",
    docs_count: 0,
  };
}

function response(...items: OrgAdminMember[]): OrgAdminMembersResponse {
  return { items, total: items.length };
}

function deferredResponse() {
  let resolve!: (value: OrgAdminMembersResponse) => void;
  let reject!: (reason: Error) => void;
  const promise = new Promise<OrgAdminMembersResponse>((resolvePromise, rejectPromise) => {
    resolve = resolvePromise;
    reject = rejectPromise;
  });
  return { promise, resolve, reject };
}

async function renderMembers() {
  render(
    <MemoryRouter initialEntries={["/org-admin/soci"]}>
      <OrgAdminMembers />
    </MemoryRouter>,
  );
  await screen.findByText("Nessun risultato");
}

async function searchFor(value: string) {
  fireEvent.change(screen.getByRole("searchbox", { name: "Cerca soci" }), { target: { value } });
  await waitFor(() => expect(mocks.fetchMembers).toHaveBeenCalledWith(expect.objectContaining({ q: value })));
}

async function filterExpired() {
  fireEvent.click(screen.getByRole("button", { name: /Filtri/ }));
  const sheet = await screen.findByRole("dialog", { name: "Filtri e ordinamento" });
  fireEvent.click(within(sheet).getByRole("button", { name: "Scaduti" }));
  fireEvent.keyDown(window, { key: "Escape" });
}

function RequestNavigation() {
  const navigate = useNavigate();
  return <>
    <Link to="/org-admin/soci?status=pending">Apri richieste iscrizione</Link>
    <button type="button" onClick={() => navigate(-1)}>Pagina precedente</button>
  </>;
}

describe("OrgAdminMembers search", () => {
  beforeEach(() => {
    invalidateSwrCache();
    vi.clearAllMocks();
    mocks.fetchMembers.mockReset().mockResolvedValue(response());
    mocks.fetchMetrics.mockResolvedValue(null);
    mocks.fetchSettings.mockResolvedValue(null);
    mocks.fetchReferrals.mockResolvedValue(null);
  });

  it("refreshes an existing name search when its status changes without retyping", async () => {
    const expired = { ...member(72, "Cristian Collaudo", "exact"), status: "EXPIRED", is_active: false };
    mocks.fetchMembers.mockImplementation(async ({ q, status }) => q === "cristian col" && status === "expired" ? response(expired) : response());
    render(<MemoryRouter initialEntries={["/org-admin/soci?status=all"]}><OrgAdminMembers /></MemoryRouter>);
    await screen.findByText("Nessun risultato");
    await searchFor("cristian col");
    await filterExpired();
    expect(await screen.findByRole("row", { name: /Cristian Collaudo/ })).toBeInTheDocument();
    expect(mocks.fetchMembers).toHaveBeenLastCalledWith(expect.objectContaining({ q: "cristian col", status: "expired", offset: 0 }));
    expect(screen.getByRole("searchbox", { name: "Cerca soci" })).toHaveValue("cristian col");
  });

  it("keeps the new status when the pending name debounce completes", async () => {
    const expired = { ...member(72, "Cristian Collaudo", "exact"), status: "EXPIRED", is_active: false };
    mocks.fetchMembers.mockImplementation(async ({ q, status }) => q === "cristian col" && status === "expired" ? response(expired) : response());
    render(<MemoryRouter initialEntries={["/org-admin/soci?status=all"]}><OrgAdminMembers /></MemoryRouter>);
    await screen.findByText("Nessun risultato");
    vi.useFakeTimers();
    try {
      fireEvent.change(screen.getByRole("searchbox", { name: "Cerca soci" }), { target: { value: "cristian col" } });
      fireEvent.click(screen.getByRole("button", { name: /Filtri/ }));
      const sheet = screen.getByRole("dialog", { name: "Filtri e ordinamento" });
      fireEvent.click(within(sheet).getByRole("button", { name: "Scaduti" }));
      fireEvent.keyDown(window, { key: "Escape" });
      await act(async () => vi.advanceTimersByTimeAsync(320));
    } finally {
      vi.useRealTimers();
    }
    expect(await screen.findByRole("row", { name: /Cristian Collaudo/ })).toBeInTheDocument();
    expect(mocks.fetchMembers).toHaveBeenLastCalledWith(expect.objectContaining({ q: "cristian col", status: "expired" }));
    expect(mocks.fetchMembers.mock.calls.some(([params]) => params.q === "cristian col" && params.status === "all")).toBe(false);
  });

  it("updates a warm empty result after refresh and ignores the older status refresh", async () => {
    const query = "cristian col";
    const params = { q: query, order: "joined_at_desc", limit: 25, offset: 0 };
    for (const status of ["all", "expired"]) {
      await withSwrCache(membersCacheKey({ ...params, status }), -1, async () => response());
    }
    const older = deferredResponse();
    const current = deferredResponse();
    mocks.fetchMembers.mockImplementation(async input => withSwrCache(membersCacheKey(input), 30_000, () => input.status === "expired" ? current.promise : older.promise));
    render(<MemoryRouter initialEntries={[`/org-admin/soci?status=all&q=${query}`]}><OrgAdminMembers /></MemoryRouter>);
    await screen.findByText("Nessun risultato");
    await filterExpired();
    await waitFor(() => expect(mocks.fetchMembers).toHaveBeenLastCalledWith(expect.objectContaining({ status: "expired", q: query })));
    await act(async () => current.resolve(response({ ...member(72, "Cristian Collaudo", "exact"), status: "EXPIRED", is_active: false })));
    expect(await screen.findByRole("row", { name: /Cristian Collaudo/ })).toBeInTheDocument();
    await act(async () => older.resolve(response()));
    expect(screen.getByRole("row", { name: /Cristian Collaudo/ })).toBeInTheDocument();
    expect(screen.getByRole("searchbox", { name: "Cerca soci" })).toHaveValue(query);
  });

  it("opens pending requests from a new URL while the member list is already mounted", async () => {
    const pending = { ...member(42, "Cristian Collaudo", "exact"), status: "PENDING", workflow_status: "pending_verification", is_active: false, card_no: null, card_number: null };
    mocks.fetchMembers.mockImplementation(async ({ status }) => status === "pending" ? response(pending) : response());
    render(<MemoryRouter initialEntries={["/org-admin/soci?status=review&docs=pending&access=with&q=Anna&page=2"]}>
      <RequestNavigation />
      <OrgAdminMembers />
    </MemoryRouter>);
    await waitFor(() => expect(mocks.fetchMembers).toHaveBeenCalledWith(expect.objectContaining({ status: "review", docs: "pending", access: "with", q: "Anna", offset: 25 })));
    fireEvent.click(screen.getByRole("link", { name: "Apri richieste iscrizione" }));
    await waitFor(() => expect(mocks.fetchMembers).toHaveBeenLastCalledWith(expect.objectContaining({ status: "pending", docs: undefined, access: undefined, q: undefined, offset: 0 })));
    expect(await screen.findByRole("row", { name: /Cristian Collaudo/ })).toBeInTheDocument();
    expect(screen.getByRole("searchbox", { name: "Cerca soci" })).toHaveValue("");
    fireEvent.click(screen.getByRole("button", { name: "Pagina precedente" }));
    await waitFor(() => expect(mocks.fetchMembers).toHaveBeenLastCalledWith(expect.objectContaining({ status: "review", docs: "pending", access: "with", q: "Anna", offset: 25 })));
    expect(screen.getByRole("searchbox", { name: "Cerca soci" })).toHaveValue("Anna");
    expect(screen.queryByRole("row", { name: /Cristian Collaudo/ })).not.toBeInTheDocument();
  });

  it("opens all requests counted on the dashboard, including a member without documents or a card", async () => {
    const pendingMembers = ["pending_verification", "pending_docs", "pending_cards"].map((workflow, index) => ({
      ...member(42 + index, index === 0 ? "Cristian Collaudo" : `Richiesta Numero ${index}`, "exact"),
      status: "PENDING", workflow_status: workflow, is_active: false, card_no: null, card_number: null,
    }));
    mocks.fetchMetrics.mockResolvedValue({
      members_count: 3, active_members_count: 0, pending_requests_count: 3,
      cards_remaining: 0, cards_used: 3, cards_total: 3,
    });
    mocks.fetchMembers.mockImplementation(async ({ status }) => response(...pendingMembers.filter(item => status === "pending" || item.workflow_status === status)));
    render(<MemoryRouter initialEntries={["/org-admin"]}><Routes>
      <Route path="/org-admin" element={<OrgAdminDashboard />} />
      <Route path="/org-admin/soci" element={<OrgAdminMembers />} />
    </Routes></MemoryRouter>);
    const requests = await screen.findByRole("link", { name: /Richieste in verifica/ });
    expect(within(requests).getByText("3")).toBeInTheDocument();
    const indicators = within(screen.getByRole("group", { name: "Indicatori operativi" }));
    expect(indicators.getByText("Nessuna tessera disponibile.")).toBeInTheDocument();
    expect(indicators.getByText("3 usate / 3 totali")).toBeInTheDocument();
    expect(indicators.queryByRole("link", { name: /Soci attivi/ })).not.toBeInTheDocument();
    expect(indicators.getByRole("link", { name: /Documenti da rivedere/ })).toHaveAttribute(
      "href", "/org-admin/soci?status=review&docs=pending&review=documents",
    );
    const check = screen.getByRole("checkbox", { name: "Configurazione associazione" });
    expect(check).toHaveAccessibleDescription(/statuto/);
    fireEvent.click(check);
    expect(check).toBeChecked();
    expect(screen.getByText("1 di 4 completati")).toBeInTheDocument();
    fireEvent.click(requests);
    expect(await screen.findByRole("row", { name: /Cristian Collaudo/ })).toBeInTheDocument();
    expect(screen.getByRole("row", { name: /Richiesta Numero 1/ })).toBeInTheDocument();
    expect(screen.getByRole("row", { name: /Richiesta Numero 2/ })).toBeInTheDocument();
    expect(mocks.fetchMembers).toHaveBeenLastCalledWith(expect.objectContaining({ status: "pending", docs: undefined, offset: 0 }));
  });

  it("uses global renewal metrics and does not display invented growth", async () => {
    mocks.fetchMetrics.mockResolvedValue({ active_members_count: 120, expiring_members_count: 88,
      pending_requests_count: 3, documents_pending_review: 2 });
    await renderMembers();
    expect(screen.getAllByText("88")).toHaveLength(2);
    expect(screen.queryByText("+3% questo mese")).not.toBeInTheDocument();
    expect(screen.getByText("Documenti da verificare")).toBeInTheDocument();
  });

  it("indica i risultati simili su desktop e mobile mantenendo visibile l'email registrata", async () => {
    await renderMembers();
    mocks.fetchMembers.mockResolvedValue(
      response(member(1, "Mario Rossi", "exact"), member(2, "Mariu Rossi", "similar")),
    );

    await searchFor("mario.rossi");

    const exactRow = await screen.findByRole("row", { name: /Mario Rossi/ });
    const similarRow = screen.getByRole("row", { name: /Mariu Rossi/ });
    expect(within(exactRow).queryByText("Corrispondenza simile")).not.toBeInTheDocument();
    expect(within(similarRow).getByText("Corrispondenza simile")).toBeInTheDocument();
    expect(within(similarRow).getByText("mariu.rossi@example.com")).toBeInTheDocument();
    const mobileCard = screen.getByRole("heading", { name: "Mariu Rossi" }).closest("article")!;
    expect(within(mobileCard).getByText("Corrispondenza simile")).toBeInTheDocument();
    expect(screen.getByRole("searchbox")).toHaveAccessibleDescription(/piccoli errori di scrittura/);

    fireEvent.click(similarRow);
    expect(screen.getAllByText("Corrispondenza simile")).toHaveLength(3);
  });

  it.each(["success", "error"])("ignora una risposta obsoleta (%s) arrivata dopo quella aggiornata", async (outcome) => {
    await renderMembers();
    const older = deferredResponse();
    const current = deferredResponse();
    mocks.fetchMembers.mockReturnValueOnce(older.promise).mockReturnValueOnce(current.promise);

    await searchFor("mario");
    await searchFor("lucia");
    await act(async () => current.resolve(response(member(2, "Lucia Bianchi", "exact"))));
    expect(screen.getByRole("row", { name: /Lucia Bianchi/ })).toBeInTheDocument();

    await act(async () => {
      if (outcome === "success") older.resolve(response(member(1, "Mario Rossi", "similar")));
      else older.reject(new Error("Richiesta precedente fallita"));
    });

    expect(screen.getByRole("row", { name: /Lucia Bianchi/ })).toBeInTheDocument();
    expect(screen.queryByRole("row", { name: /Mario Rossi/ })).not.toBeInTheDocument();
    expect(screen.queryByText("Impossibile caricare l'elenco dei soci")).not.toBeInTheDocument();
  });

  it("non termina il caricamento della ricerca nuova quando termina una richiesta precedente", async () => {
    await renderMembers();
    const older = deferredResponse();
    const current = deferredResponse();
    mocks.fetchMembers.mockReturnValueOnce(older.promise).mockReturnValueOnce(current.promise);

    await searchFor("mario");
    await searchFor("lucia");
    await act(async () => older.resolve(response(member(1, "Mario Rossi", "similar"))));

    expect(screen.queryByRole("row", { name: /Mario Rossi/ })).not.toBeInTheDocument();
    expect(screen.queryByText(/Nessuna corrispondenza/)).not.toBeInTheDocument();

    await act(async () => current.resolve(response(member(2, "Lucia Bianchi", "exact"))));
    expect(screen.getByRole("row", { name: /Lucia Bianchi/ })).toBeInTheDocument();
  });

  it("filtra la lista con i Quick Chips mobile e mostra le pill dei filtri avanzati dal Bottom Sheet", async () => {
    mocks.fetchMetrics.mockResolvedValue({
      active_members_count: 3,
      expiring_members_count: 0,
      pending_requests_count: 0,
      documents_pending_review: 2,
      members_to_review_count: 2,
    });
    mocks.fetchMembers.mockResolvedValue(
      response(
        { ...member(1, "Mario Rossi", "exact"), docs_count: 1, document_status: "approved", is_paid: true },
        { ...member(2, "Laura Bianchi", "exact"), docs_count: 1, document_status: "pending", is_paid: false, membership_fee_snapshot: 25 },
      ),
    );

    render(
      <MemoryRouter initialEntries={["/org-admin/soci"]}>
        <OrgAdminMembers />
      </MemoryRouter>,
    );

    const activeRow = await screen.findByTestId("member-mobile-row-1");
    expect(within(activeRow).queryByText("Attivo")).not.toBeInTheDocument();

    const mobileRow = await screen.findByTestId("member-mobile-row-2");
    expect(within(mobileRow).getByText("#2")).toBeInTheDocument();
    expect(within(mobileRow).getByText("Doc in verifica")).toBeInTheDocument();
    expect(within(mobileRow).queryByText("Quota da verificare")).not.toBeInTheDocument();

    const quickGroup = screen.getByRole("group", { name: "Filtri rapidi stato soci" });
    fireEvent.click(within(quickGroup).getByRole("button", { name: /Da verificare/ }));
    await waitFor(() =>
      expect(mocks.fetchMembers).toHaveBeenCalledWith(expect.objectContaining({ status: "review", docs: undefined })),
    );

    fireEvent.click(screen.getByRole("button", { name: /Filtri/ }));
    const sheet = await screen.findByRole("dialog", { name: "Filtri e ordinamento" });
    fireEvent.click(within(sheet).getByRole("button", { name: "Con accesso" }));
    fireEvent.click(within(sheet).getByRole("button", { name: "Cognome A-Z" }));

    await waitFor(() =>
      expect(mocks.fetchMembers).toHaveBeenCalledWith(
        expect.objectContaining({ access: "with", order: "last_name_asc" }),
      ),
    );

    fireEvent.click(within(sheet).getByRole("button", { name: /Mostra 2 soci/ }));
    expect(screen.queryByRole("dialog", { name: "Filtri e ordinamento" })).not.toBeInTheDocument();

    const removeAccessPill = screen.getByRole("button", { name: "Rimuovi filtro Accesso: Con accesso" });
    fireEvent.click(removeAccessPill);
    await waitFor(() =>
      expect(mocks.fetchMembers).toHaveBeenCalledWith(expect.objectContaining({ access: undefined })),
    );

    fireEvent.click(screen.getByRole("button", { name: "Azioni secondarie" }));
    const actionsSheet = await screen.findByRole("dialog", { name: "Azioni secondarie soci" });
    expect(within(actionsSheet).getByRole("button", { name: "Importa CSV" })).toBeInTheDocument();
    expect(within(actionsSheet).getByRole("link", { name: "Esporta soci filtrati" })).toHaveAttribute(
      "href",
      "/api/org-admin/members.xlsx?status=review&q=&access=&source=&docs=&order=last_name_asc",
    );
  });

  it("uses the real expiring filter and does not invent missing documents or debt badges", async () => {
    mocks.fetchMetrics.mockResolvedValue({ active_members_count: 2, expiring_members_count: 1, members_to_review_count: 0 });
    mocks.fetchMembers.mockResolvedValue(response({ ...member(1, "Anna Gratis", "exact"), is_paid: false, membership_fee_snapshot: 0 }));
    render(<MemoryRouter><OrgAdminMembers /></MemoryRouter>);
    const row = await screen.findByTestId("member-mobile-row-1");
    expect(within(row).queryByText(/Doc mancanti|Non pagato|Quota da verificare/)).not.toBeInTheDocument();
    const quickGroup = screen.getByRole("group", { name: "Filtri rapidi stato soci" });
    fireEvent.click(within(quickGroup).getByRole("button", { name: /In scadenza/ }));
    await waitFor(() => expect(mocks.fetchMembers).toHaveBeenLastCalledWith(expect.objectContaining({ status: "expiring" })));
  });

  it("locks the background while the filter sheet is open and closes it with Escape", async () => {
    await renderMembers();
    const trigger = screen.getByRole("button", { name: /Filtri/ });
    trigger.focus();
    fireEvent.click(trigger);
    const sheet = await screen.findByRole("dialog", { name: "Filtri e ordinamento" });
    expect(document.body.style.overflow).toBe("hidden");
    fireEvent.keyDown(window, { key: "Escape" });
    await waitFor(() => expect(sheet).not.toBeInTheDocument());
    expect(document.body.style.overflow).not.toBe("hidden");
    expect(trigger).toHaveFocus();
  });
});
