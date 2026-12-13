import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { AuditEvent, AuditEventPage } from "../../lib/api";
import AuditRegistry from "./AuditRegistry";

const mocks = vi.hoisted(() => ({ events: vi.fn(), exportCsv: vi.fn() }));

vi.mock("../../lib/api", () => ({
  AuthError: class AuthError extends Error {},
  fetchAuditEvents: mocks.events,
  downloadAuditEventsCsv: mocks.exportCsv,
}));

const sample: AuditEvent = {
  id: 937,
  created_at: "2026-12-10T09:30:00",
  category: "affiliation",
  action: "affiliation.approved",
  outcome: "success",
  actor: { role: "super_admin", admin_id: 3, member_id: null, is_self: true },
  organization: { id: 28, name: "Circolo del Levante" },
  entity: { type: "affiliation_application", id: 325 },
  request_id: "trace-collaudo",
  metadata: { membership_year: 2027, note: "Note contenenti un dato da non visualizzare" },
};

const results = (items: AuditEvent[], next_cursor: number | null = null): AuditEventPage => ({
  items, next_cursor, has_more: next_cursor !== null,
});

describe("Registro delle attività", () => {
  beforeEach(() => {
    mocks.events.mockReset().mockResolvedValue(results([sample]));
    mocks.exportCsv.mockReset().mockResolvedValue(undefined);
  });

  it("descrive l’evento in italiano e mostra solo i dati ammessi", async () => {
    render(<AuditRegistry scope="super-admin" showOrganization />);
    const operation = await screen.findByRole("heading", { name: "Richiesta di affiliazione approvata" });
    const entry = within(operation.closest("article")!);
    expect(entry.getByText("Riuscita")).toBeInTheDocument();
    expect(entry.getByText("Tu")).toBeVisible();
    expect(entry.getByText("Circolo del Levante")).toBeInTheDocument();
    expect(entry.getByText("#325")).not.toBeVisible();
    fireEvent.click(entry.getByText("Riferimenti tecnici"));
    expect(entry.getByText("#325")).toBeVisible();
    expect(entry.getByText("Anno associativo")).toBeInTheDocument();
    expect(entry.getByText("2027")).toBeInTheDocument();
    expect(entry.getByText(/10:30/)).toBeInTheDocument();
    expect(entry.queryByText(/dato da non visualizzare/)).not.toBeInTheDocument();
  });

  it("mostra i nomi per l’Org Admin e lascia gli identificativi nei riferimenti tecnici", async () => {
    mocks.events.mockResolvedValue(results([{
      ...sample,
      action: "member.card_email.manual",
      category: "member",
      actor: { role: "org_admin", admin_id: 2, member_id: null, is_self: true },
      member: { id: 6374, name: "Anna Verdi" },
      entity: { type: "member", id: 6374, name: "Anna Verdi" },
      metadata: null,
    }]));
    render(<AuditRegistry scope="org-admin" />);
    const operation = await screen.findByRole("heading", { name: "Invio della tessera via email richiesto" });
    const entry = within(operation.closest("article")!);
    expect(entry.getByText("Anna Verdi")).toBeVisible();
    expect(entry.getByText("Tu")).toBeVisible();
    expect(entry.getByText("6374")).not.toBeVisible();
    expect(entry.queryByText("Circolo del Levante")).not.toBeInTheDocument();
    fireEvent.click(entry.getByText("Riferimenti tecnici"));
    expect(entry.getByText("6374")).toBeVisible();
  });

  it("descrive i blocchi storici di Pienissimo senza mostrare un esito di successo", async () => {
    mocks.events.mockResolvedValue(results([{
      ...sample,
      action: "integration_ingest_member",
      category: "integration_ingest_member",
      actor: { role: null, admin_id: null, member_id: null },
      entity: { type: "member", id: null },
      metadata: { outcome: "card_range_exhausted" },
    }]));
    render(<AuditRegistry scope="super-admin" showOrganization />);
    const operation = await screen.findByRole("heading", { name: "Tessere esaurite per un’iscrizione da Pienissimo" });
    const entry = within(operation.closest("article")!);
    expect(entry.getByText("Pienissimo")).toBeVisible();
    expect(entry.getByText("Circolo del Levante")).toBeVisible();
    expect(entry.queryByText("Riuscita")).not.toBeInTheDocument();
    expect(entry.queryByText("Tu")).not.toBeInTheDocument();
  });

  it("trasmette la ricerca italiana come codice esatto e mantiene i filtri nell’esportazione", async () => {
    render(<AuditRegistry scope="super-admin" showOrganization />);
    await screen.findByRole("heading", { name: "Richiesta di affiliazione approvata" });
    fireEvent.change(screen.getByLabelText("Categoria"), { target: { value: "authentication" } });
    fireEvent.change(screen.getByLabelText("Cerca un’operazione"), { target: { value: "Verifica a due fattori richiesta" } });
    fireEvent.click(screen.getByRole("button", { name: "Cerca" }));
    await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Esporta CSV" })); });
    const expected = expect.objectContaining({ category: "authentication", action: "org_admin.mfa_challenge_issued" });
    expect(mocks.events).toHaveBeenLastCalledWith("super-admin", expected);
    expect(mocks.exportCsv).toHaveBeenCalledWith("super-admin", expected);
  });

  it("scarta una risposta della paginazione se nel frattempo cambiano i filtri", async () => {
    let finishPage!: (response: AuditEventPage) => void;
    const oldPage = new Promise<AuditEventPage>((resolve) => { finishPage = resolve; });
    const blocked = { ...sample, id: 88, action: "member.signup.blocked_duplicate", category: "member", outcome: "blocked" as const };
    mocks.events.mockResolvedValueOnce(results([sample], 937)).mockReturnValueOnce(oldPage).mockResolvedValueOnce(results([blocked]));
    render(<AuditRegistry scope="super-admin" showOrganization />);
    fireEvent.click(await screen.findByRole("button", { name: "Carica altre attività" }));
    fireEvent.change(screen.getByLabelText("Esito"), { target: { value: "blocked" } });
    await screen.findByRole("heading", { name: "Iscrizione duplicata bloccata" });
    await act(async () => { finishPage(results([sample])); });
    expect(screen.queryByRole("heading", { name: "Richiesta di affiliazione approvata" })).not.toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Iscrizione duplicata bloccata" })).toBeInTheDocument();
  });
});
