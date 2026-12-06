import { communicationDate, type CommunicationDraftListItem, type CommunicationDraftPage } from "../../../lib/centralCommunications";
import { SuperAdminActionButton, SuperAdminIcon } from "./SuperAdminPrimitives";

type Props = {
  page: number;
  data: CommunicationDraftPage | null;
  loading: boolean;
  error: string;
  busy: boolean;
  onPageChange: (page: number) => void;
  onRetry: () => void;
  onOpen: (item: CommunicationDraftListItem) => void;
  onDelete: (item: CommunicationDraftListItem) => void;
};

export default function CommunicationDraftsPanel({ page, data, loading, error, busy, onPageChange, onRetry, onOpen, onDelete }: Props) {
  return (
    <section className="central-comms__panel" aria-labelledby="communication-drafts-title">
      <div className="central-comms__section">
        <h2 className="central-comms__heading" id="communication-drafts-title">Bozze</h2>
        {data && <p className="central-comms__muted mt-1">{data.total} {data.total === 1 ? "bozza salvata" : "bozze salvate"}</p>}
      </div>
      {error && <div role="alert" className="central-comms__alert central-comms__alert--error m-5">
        {error} <button type="button" className="underline font-semibold" disabled={loading || busy} onClick={onRetry}>Ricarica bozze</button>
      </div>}
      {loading || (!data && !error) ? <p className="central-comms__empty" role="status">Caricamento bozze…</p>
        : data && data.items.length > 0 ? <div className="central-comms__list">
          {data.items.map((item) => {
            const title = item.subject || "Senza oggetto";
            return (
              <article key={item.id} className="central-comms__row" aria-label={title}>
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <h3 className="central-comms__row-title">{title}</h3>
                    {item.excerpt && <p className="central-comms__row-preview">{item.excerpt}</p>}
                    <p className="central-comms__row-meta">Aggiornata {communicationDate(item.updated_at)}</p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <SuperAdminActionButton icon="edit" disabled={busy} aria-label={`Modifica ${title}`} onClick={() => onOpen(item)}>Modifica</SuperAdminActionButton>
                    <SuperAdminActionButton icon="trash" tone="danger" disabled={busy} aria-label={`Elimina ${title}`} onClick={() => onDelete(item)}>Elimina</SuperAdminActionButton>
                  </div>
                </div>
              </article>
            );
          })}
        </div> : !error && <div className="central-comms__empty">
          <SuperAdminIcon name="documents" />
          <h3 className="font-semibold">Nessuna bozza salvata</h3>
        </div>}
      {data && data.total_pages > 1 && <div className="central-comms__section flex items-center justify-between gap-3">
        <SuperAdminActionButton disabled={page <= 1 || loading || busy} onClick={() => onPageChange(page - 1)}>Precedente</SuperAdminActionButton>
        <span className="central-comms__muted">{page} / {data.total_pages}</span>
        <SuperAdminActionButton disabled={page >= data.total_pages || loading || busy} onClick={() => onPageChange(page + 1)}>Successiva</SuperAdminActionButton>
      </div>}
    </section>
  );
}
