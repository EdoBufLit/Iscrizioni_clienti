import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import * as api from "../../lib/centralCommunications";
import SuperAdminCommunications from "./SuperAdminCommunications";

vi.mock("../../lib/centralCommunications", async (original) => ({
  ...await original<typeof import("../../lib/centralCommunications")>(),
  fetchCommunicationRecipients: vi.fn(), previewCommunication: vi.fn(), sendCommunication: vi.fn(),
  fetchSentCommunications: vi.fn(), fetchSentCommunication: vi.fn(),
  fetchCommunicationDrafts: vi.fn(), fetchCommunicationDraft: vi.fn(),
  saveCommunicationDraft: vi.fn(), deleteCommunicationDraft: vi.fn(),
}));

const recipients: api.CommunicationRecipient[] = [
  { id: 2, name: "Club Aurora", slug: "aurora", admin_count: 1, email_count: 1 },
  { id: 5, name: "Circolo Lago", slug: "lago", admin_count: 0, email_count: 0 },
];
const sentItem: api.CentralCommunication = {
  id: 12, subject: "Nuova stagione", body: "Gentili associazioni,\n\nEcco gli aggiornamenti.",
  excerpt: "Gentili associazioni, Ecco gli aggiornamenti.", audience: "selected", created_at: "2026-09-11T10:00:00Z",
  recipient_count: 1, email_count: 1, notification_count: 1, created_by_email: "centrale@example.test",
};
const savedDraft: api.SavedCommunicationDraft = {
  id: "9759be67-b8bd-43a8-9194-39a754bf605e", revision: 3, updated_at: "2026-12-06T10:00:00Z",
  subject: "Stagione associativa 2027", body: "Le novità del 2027", audience: "selected", organization_ids: [2],
  document: { version: 1, style: "news", blocks: [{ type: "paragraph", spans: [{ text: "Le novità del 2027", bold: true }] }] },
};
const storedDrafts = new Map<string, api.SavedCommunicationDraft>();

function showPage() { return render(<MemoryRouter><SuperAdminCommunications /></MemoryRouter>); }
async function fillDraft() {
  fireEvent.click(await screen.findByRole("checkbox", { name: "Club Aurora" }));
  fireEvent.change(screen.getByLabelText("Oggetto"), { target: { value: `  ${sentItem.subject}  ` } });
  fireEvent.input(screen.getByLabelText("Messaggio"), { target: { innerHTML: "<p>Gentili associazioni,</p><p>Ecco gli aggiornamenti.</p>" } });
}
async function reviewDraft() {
  await fillDraft();
  fireEvent.click(screen.getByRole("button", { name: "Rivedi e invia" }));
  await screen.findByRole("heading", { name: "Rivedi la comunicazione" });
}

describe("Comunicazioni del super admin", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    storedDrafts.clear();
    vi.mocked(api.fetchCommunicationRecipients).mockResolvedValue({ items: recipients, total: 2 });
    vi.mocked(api.previewCommunication).mockImplementation(async (draft) => {
      const selected = draft.audience === "all" ? recipients : recipients.filter((org) => draft.organization_ids.includes(org.id));
      return { recipients: selected, organization_count: selected.length, admin_count: 1, email_count: 1,
        without_admin_count: selected.filter((org) => !org.admin_count).length };
    });
    vi.mocked(api.sendCommunication).mockResolvedValue({ item: sentItem, replayed: false });
    vi.mocked(api.fetchSentCommunications).mockResolvedValue({ items: [sentItem], total: 1, total_pages: 1, page: 1, page_size: 10 });
    vi.mocked(api.fetchSentCommunication).mockResolvedValue({ item: sentItem });
    vi.mocked(api.fetchCommunicationDrafts).mockImplementation(async (page = 1) => ({
      items: [...storedDrafts.values()].map(({ id, subject, body, updated_at, revision }) => ({
        id, subject, excerpt: body, updated_at, revision,
      })),
      total: storedDrafts.size, page, page_size: 10, total_pages: 1,
    }));
    vi.mocked(api.fetchCommunicationDraft).mockImplementation(async (id) => {
      const item = storedDrafts.get(id);
      if (!item) throw new Error("Bozza non trovata");
      return { item };
    });
    vi.mocked(api.saveCommunicationDraft).mockImplementation(async (id, { revision = 0, ...draft }) => {
      const item = { ...draft, id, revision: revision + 1, updated_at: savedDraft.updated_at };
      storedDrafts.set(id, item);
      return { item };
    });
    vi.mocked(api.deleteCommunicationDraft).mockImplementation(async (id) => {
      storedDrafts.delete(id);
      return { ok: true };
    });
  });

  it("salva un messaggio incompleto senza inviarlo e lo ritrova dopo la riapertura della pagina", async () => {
    const currentPage = showPage();
    await screen.findByRole("checkbox", { name: "Club Aurora" });
    fireEvent.input(screen.getByLabelText("Messaggio"), { target: { innerHTML: "<p><strong>Prima bozza</strong></p>" } });
    expect(screen.getByRole("button", { name: "Rivedi e invia" })).toBeDisabled();
    await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Salva bozza" })); });
    expect(api.saveCommunicationDraft).toHaveBeenCalledExactlyOnceWith(expect.any(String), expect.objectContaining({
      subject: "", body: "Prima bozza", audience: "selected", organization_ids: [],
      document: { version: 1, style: "standard", blocks: [{ type: "paragraph", spans: [{ text: "Prima bozza", bold: true }] }] },
    }));
    expect(api.previewCommunication).not.toHaveBeenCalled();
    expect(api.sendCommunication).not.toHaveBeenCalled();
    currentPage.unmount();

    showPage();
    fireEvent.click(screen.getByRole("tab", { name: "Bozze" }));
    expect(await screen.findByText("Prima bozza")).toBeVisible();
    fireEvent.click(screen.getByRole("button", { name: /^Modifica/ }));
    const editor = await screen.findByLabelText("Messaggio");
    expect(editor.querySelector("strong")).toHaveTextContent("Prima bozza");
  });

  it("riapre la bozza con stile e destinatari e salva le modifiche sullo stesso elemento", async () => {
    storedDrafts.set(savedDraft.id, savedDraft);
    showPage();
    fireEvent.click(screen.getByRole("tab", { name: "Bozze" }));
    fireEvent.click(await screen.findByRole("button", { name: /^Modifica/ }));

    const subject = await screen.findByLabelText("Oggetto");
    expect(subject).toHaveValue(savedDraft.subject);
    expect(screen.getByLabelText("Stile del messaggio")).toHaveValue("news");
    expect(screen.getByLabelText("Messaggio").querySelector("strong")).toHaveTextContent(savedDraft.body);
    expect(await screen.findByRole("checkbox", { name: "Club Aurora" })).toBeChecked();
    fireEvent.change(subject, { target: { value: "Stagione associativa aggiornata" } });
    await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Salva bozza" })); });
    expect(api.saveCommunicationDraft).toHaveBeenCalledExactlyOnceWith(savedDraft.id, expect.objectContaining({
      revision: 3, subject: "Stagione associativa aggiornata", organization_ids: [2], document: savedDraft.document,
    }));
    expect(api.sendCommunication).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("tab", { name: "Bozze" }));
    expect(await screen.findByText("Stagione associativa aggiornata")).toBeVisible();
    expect(screen.getAllByRole("button", { name: /^Modifica/ })).toHaveLength(1);
  });

  it("elimina la bozza soltanto dopo la conferma", async () => {
    storedDrafts.set(savedDraft.id, savedDraft);
    showPage();
    fireEvent.click(screen.getByRole("tab", { name: "Bozze" }));
    fireEvent.click(await screen.findByRole("button", { name: /^Elimina/ }));
    let confirmation = within(screen.getByRole("dialog", { name: "Elimina bozza" }));
    expect(api.deleteCommunicationDraft).not.toHaveBeenCalled();
    fireEvent.click(confirmation.getByRole("button", { name: "Annulla" }));
    expect(screen.getByText(savedDraft.subject)).toBeVisible();

    fireEvent.click(screen.getByRole("button", { name: /^Elimina/ }));
    confirmation = within(screen.getByRole("dialog", { name: "Elimina bozza" }));
    fireEvent.click(confirmation.getByRole("button", { name: "Conferma eliminazione" }));
    await waitFor(() => expect(api.deleteCommunicationDraft).toHaveBeenCalledExactlyOnceWith(savedDraft.id, 3));
    await waitFor(() => expect(screen.queryByText(savedDraft.subject)).not.toBeInTheDocument());
    expect(api.sendCommunication).not.toHaveBeenCalled();
  });

  it("invia la bozza con la sua revisione solo dopo la conferma di pubblicazione", async () => {
    storedDrafts.set(savedDraft.id, savedDraft);
    showPage();
    fireEvent.click(screen.getByRole("tab", { name: "Bozze" }));
    fireEvent.click(await screen.findByRole("button", { name: /^Modifica/ }));
    await waitFor(() => expect(screen.getByRole("button", { name: "Rivedi e invia" })).toBeEnabled());
    fireEvent.click(screen.getByRole("button", { name: "Rivedi e invia" }));
    await screen.findByRole("heading", { name: "Rivedi la comunicazione" });
    expect(api.sendCommunication).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Invia a 1 associazione" }));
    await screen.findByText("Comunicazione pubblicata.");
    expect(api.sendCommunication).toHaveBeenCalledExactlyOnceWith(expect.objectContaining({
      draft_id: savedDraft.id, draft_revision: 3, subject: savedDraft.subject, expected_organization_ids: [2],
    }));
  });

  it("richiede destinatari e testo, mantiene la selezione nella ricerca e invia solo dopo revisione", async () => {
    showPage();
    expect(screen.getByRole("button", { name: "Rivedi e invia" })).toBeDisabled();
    await fillDraft();
    fireEvent.change(screen.getByLabelText("Cerca associazione"), { target: { value: "lago" } });
    fireEvent.click(screen.getByRole("checkbox", { name: "Circolo Lago" }));
    fireEvent.click(screen.getByRole("button", { name: "Rivedi e invia" }));
    await screen.findByRole("heading", { name: "Rivedi la comunicazione" });
    expect(api.previewCommunication).toHaveBeenCalledWith(expect.objectContaining({ subject: sentItem.subject, body: sentItem.body, audience: "selected", organization_ids: [2, 5], document: expect.objectContaining({ version: 1 }) }));
    expect(api.sendCommunication).not.toHaveBeenCalled();
    expect(screen.getByText(/associazioni senza amministratori attivi/)).toBeInTheDocument();
    expect(within(screen.getByRole("list", { name: "Destinatari confermati" })).getAllByRole("listitem")).toHaveLength(2);
    fireEvent.click(screen.getByRole("button", { name: "Invia a 2 associazioni" }));
    await waitFor(() => expect(api.sendCommunication).toHaveBeenCalledWith(expect.objectContaining({
      subject: sentItem.subject, organization_ids: [2, 5], expected_organization_ids: [2, 5], idempotency_key: expect.any(String),
    })));
    expect(await screen.findByText("Comunicazione pubblicata.")).toBeInTheDocument();
  });

  it("l'invio a tutte usa l'audience attiva e invalida l'anteprima dopo una modifica", async () => {
    showPage();
    await reviewDraft();
    fireEvent.click(screen.getByRole("button", { name: "Modifica messaggio o destinatari" }));
    fireEvent.click(screen.getByRole("radio", { name: /Tutte le affiliate attive/ }));
    fireEvent.change(screen.getByLabelText("Oggetto"), { target: { value: "Oggetto aggiornato" } });
    expect(screen.queryByRole("button", { name: /Invia a/ })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Rivedi e invia" }));
    await screen.findByRole("heading", { name: "Rivedi la comunicazione" });
    expect(api.previewCommunication).toHaveBeenLastCalledWith(expect.objectContaining({ audience: "all", organization_ids: [], subject: "Oggetto aggiornato" }));
    expect(api.sendCommunication).not.toHaveBeenCalled();
  });

  it("mostra avvisi WhatsApp ed esclusioni prima della conferma e lo stato in attesa dopo la pubblicazione", async () => {
    vi.mocked(api.previewCommunication).mockResolvedValue({
      recipients, organization_count: 2, admin_count: 1, email_count: 1, without_admin_count: 1,
      whatsapp_configured: true, whatsapp_count: 1, whatsapp_skipped_count: 1,
    });
    vi.mocked(api.sendCommunication).mockResolvedValue({ item: {
      ...sentItem, recipient_count: 2, whatsapp_count: 1, whatsapp_skipped_count: 1,
      whatsapp_status_counts: { queued: 1, skipped: 1 },
    }, replayed: false });
    showPage();
    await fillDraft();
    fireEvent.click(screen.getByRole("checkbox", { name: "Circolo Lago" }));
    fireEvent.click(screen.getByRole("button", { name: "Rivedi e invia" }));
    const summary = await screen.findByLabelText("Avvisi WhatsApp dell'invio");
    expect(summary).toHaveTextContent("1 avviso WhatsApp programmato");
    expect(summary).toHaveTextContent("1 associazione esclusa da WhatsApp");
    expect(summary).toHaveTextContent("Un avviso per associazione");
    expect(api.sendCommunication).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Invia a 2 associazioni" }));
    expect(await screen.findByText("WhatsApp: 1 avviso in attesa · 1 escluso")).toBeInTheDocument();
    expect(screen.queryByText(/consegnat/i)).not.toBeInTheDocument();
  });

  it("distingue WhatsApp non attivo da un invio configurato con zero numeri disponibili", async () => {
    vi.mocked(api.previewCommunication).mockResolvedValueOnce({
      recipients: [recipients[0]], organization_count: 1, admin_count: 1, email_count: 1, without_admin_count: 0,
      whatsapp_configured: false, whatsapp_count: 0, whatsapp_skipped_count: 1,
    }).mockResolvedValueOnce({
      recipients: [recipients[0]], organization_count: 1, admin_count: 1, email_count: 1, without_admin_count: 0,
      whatsapp_configured: true, whatsapp_count: 0, whatsapp_skipped_count: 1,
    });
    showPage();
    await reviewDraft();
    expect(screen.getByText(/WhatsApp non attivo per questo invio/)).toBeInTheDocument();
    expect(screen.queryByLabelText("Avvisi WhatsApp dell'invio")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Modifica messaggio o destinatari" }));
    fireEvent.click(screen.getByRole("button", { name: "Rivedi e invia" }));
    const summary = await screen.findByLabelText("Avvisi WhatsApp dell'invio");
    expect(summary).toHaveTextContent("0 avvisi WhatsApp programmati");
    expect(summary).toHaveTextContent("1 associazione esclusa da WhatsApp");
    expect(screen.queryByText(/WhatsApp non attivo per questo invio/)).not.toBeInTheDocument();
    expect(api.sendCommunication).not.toHaveBeenCalled();
  });

  it("mostra nello storico gli esiti WhatsApp senza confondere presa in carico e consegna", async () => {
    vi.mocked(api.fetchSentCommunication).mockResolvedValueOnce({ item: {
      ...sentItem, whatsapp_count: 1, whatsapp_skipped_count: 0, whatsapp_status_counts: { queued: 1 },
    } }).mockResolvedValue({ item: {
      ...sentItem, whatsapp_count: 9, whatsapp_skipped_count: 2,
      whatsapp_status_counts: { queued: 2, retry: 1, sending: 1, accepted: 3, failed: 1, uncertain: 1, skipped: 2 },
    } });
    showPage();
    fireEvent.click(screen.getByRole("tab", { name: "Inviate" }));
    fireEvent.click(await screen.findByRole("button", { name: /Nuova stagione/ }));
    const summary = await screen.findByRole("region", { name: "Stato avvisi WhatsApp" });
    expect(summary).toHaveTextContent("1 avviso in attesa");
    fireEvent.click(within(summary).getByRole("button", { name: "Aggiorna esiti" }));
    await waitFor(() => expect(summary).toHaveTextContent("3 accettati dal servizio"));
    expect(summary).toHaveTextContent("3 avvisi in attesa · 1 in elaborazione · 3 accettati dal servizio · 1 non inviato · 1 con esito da verificare · 2 esclusi");
    expect(summary).toHaveTextContent("La consegna al destinatario non è ancora confermata.");
    expect(summary).toHaveTextContent("richiedono un controllo prima di un nuovo invio");
    expect(api.sendCommunication).not.toHaveBeenCalled();
  });

  it("blocca modifiche e doppio click mentre prepara l'anteprima", async () => {
    let resolve!: (value: api.CommunicationPreview) => void;
    vi.mocked(api.previewCommunication).mockImplementation(() => new Promise((done) => { resolve = done; }));
    showPage();
    await fillDraft();
    const button = screen.getByRole("button", { name: "Rivedi e invia" });
    fireEvent.click(button);
    fireEvent.click(button);
    expect(api.previewCommunication).toHaveBeenCalledTimes(1);
    expect(screen.getByLabelText("Oggetto")).toBeDisabled();
    fireEvent.click(screen.getByRole("tab", { name: "Inviate" }));
    expect(screen.getByRole("tab", { name: "Nuova comunicazione" })).toHaveAttribute("aria-selected", "true");
    await act(async () => resolve({ recipients: [recipients[0]], organization_count: 1, admin_count: 1, email_count: 1, without_admin_count: 0 }));
    expect(screen.getByRole("heading", { name: "Rivedi la comunicazione" })).toHaveFocus();
  });

  it("riusa l'identico invio dopo una risposta incerta e impedisce i duplicati durante il retry", async () => {
    let resolve!: (value: Awaited<ReturnType<typeof api.sendCommunication>>) => void;
    vi.mocked(api.sendCommunication).mockRejectedValueOnce(new TypeError("Failed to fetch"))
      .mockImplementationOnce(() => new Promise((done) => { resolve = done; }));
    showPage();
    await reviewDraft();
    fireEvent.click(screen.getByRole("button", { name: "Invia a 1 associazione" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("senza duplicare la comunicazione");
    const button = screen.getByRole("button", { name: "Invia a 1 associazione" });
    fireEvent.click(button);
    fireEvent.click(button);
    expect(api.sendCommunication).toHaveBeenCalledTimes(2);
    expect(vi.mocked(api.sendCommunication).mock.calls[0][0]).toEqual(vi.mocked(api.sendCommunication).mock.calls[1][0]);
    expect(screen.getByRole("button", { name: "Modifica messaggio o destinatari" })).toBeDisabled();
    await act(async () => resolve({ item: sentItem, replayed: true }));
    await screen.findByText("Comunicazione pubblicata.");
  });

  it("gestisce errori di caricamento con retry senza presentarli come archivio vuoto", async () => {
    vi.mocked(api.fetchCommunicationRecipients).mockRejectedValueOnce(new Error("Rete non disponibile"));
    vi.mocked(api.fetchSentCommunications).mockRejectedValueOnce(new Error("Archivio non disponibile"));
    showPage();
    await screen.findByRole("alert");
    expect(screen.getByRole("button", { name: "Rivedi e invia" })).toBeDisabled();
    fireEvent.click(screen.getByRole("button", { name: "Riprova" }));
    await screen.findByRole("checkbox", { name: "Club Aurora" });
    fireEvent.click(screen.getByRole("tab", { name: "Inviate" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Archivio non disponibile");
    expect(screen.queryByText("La prima comunicazione parte da qui")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Ricarica storico" }));
    expect(await screen.findByRole("button", { name: /Nuova stagione/ })).toBeInTheDocument();
  });

  it("non consente un invio a tutte se non ci sono affiliate attive", async () => {
    vi.mocked(api.fetchCommunicationRecipients).mockResolvedValue({ items: [], total: 0 });
    showPage();
    await screen.findByText(/Non ci sono associazioni affiliate attive/);
    fireEvent.click(screen.getByRole("radio", { name: /Tutte le affiliate attive/ }));
    fireEvent.change(screen.getByLabelText("Oggetto"), { target: { value: sentItem.subject } });
    fireEvent.input(screen.getByLabelText("Messaggio"), { target: { innerHTML: "<p>Gentili associazioni,</p><p>Ecco gli aggiornamenti.</p>" } });
    expect(screen.getByRole("button", { name: "Rivedi e invia" })).toBeDisabled();
    expect(api.previewCommunication).not.toHaveBeenCalled();
  });

  it("la chiusura del dettaglio annulla una risposta ancora in corso senza perdere i destinatari storici", async () => {
    let resolve!: (value: { item: api.CentralCommunication }) => void;
    vi.mocked(api.fetchSentCommunication).mockResolvedValueOnce({ item: { ...sentItem,
      recipients: [{ id: 1, organization_id: null, organization_name: "Associazione storica", admin_count: 1, email_count: 1 }] } })
      .mockImplementationOnce(() => new Promise((done) => { resolve = done; }));
    showPage();
    fireEvent.click(screen.getByRole("tab", { name: "Inviate" }));
    const row = await screen.findByRole("button", { name: /Nuova stagione/ });
    fireEvent.click(row);
    expect(await screen.findByText("Associazione storica")).toBeInTheDocument();
    fireEvent.click(row);
    fireEvent.click(screen.getByRole("button", { name: "Chiudi dettaglio" }));
    await act(async () => resolve({ item: sentItem }));
    expect(screen.queryByRole("button", { name: "Chiudi dettaglio" })).not.toBeInTheDocument();
  });
});
